"""Safe conversion of non-mutating planner output into persisted proposals."""
from __future__ import annotations

import hashlib
import json
import uuid

from sqlalchemy import select

from app.models.enums import ResolutionAction
from app.models.records import Conflict, Evidence, Memory, MemoryRelationship, ResolutionDecision
from app.schemas.proposal import Change, ExecutableProposal, TemporalExpectation
from app.schemas.resolution import ResolutionProposal
from app.schemas.temporal import BoundaryKind
from app.services.resolution.proposals import ProposalRepository


class ProposalBuilder:
    """Builds proposals only; it never approves or executes them."""

    def __init__(self, session): self.session = session

    @staticmethod
    def _kind(memory, field):
        value = memory.valid_from if field == "valid_from_boundary" else memory.valid_until
        raw = (memory.additional_metadata or {}).get(field)
        try:
            kind = BoundaryKind(raw)
            if (value is not None) == (kind == BoundaryKind.KNOWN): return kind
        except (TypeError, ValueError): pass
        return BoundaryKind.UNKNOWN

    def _incorporated(self, incoming_id):
        relation = self.session.scalar(select(MemoryRelationship).where(MemoryRelationship.source_memory_id == incoming_id, MemoryRelationship.relationship_type.in_(["REFINES", "SUPPORTS"])))
        decision = self.session.scalar(select(ResolutionDecision).where(ResolutionDecision.incoming_memory_id == incoming_id, ResolutionDecision.resolution_action.in_([ResolutionAction.MODIFY, ResolutionAction.MERGE_DUPLICATE])))
        return relation is not None and decision is not None

    def build(self, planning: ResolutionProposal) -> ExecutableProposal | None:
        incoming = self.session.get(Memory, planning.incoming_memory_id)
        if incoming is None or self._incorporated(planning.incoming_memory_id): return None
        targets = []
        for identifier in planning.affected_memory_ids:
            memory = self.session.get(Memory, identifier)
            if memory is None or memory.workspace_id != incoming.workspace_id: return self._defer(incoming, planning, "UNSAFE_TARGET_SCOPE")
            targets.append(memory)
        action = planning.action
        if action in {ResolutionAction.REPLACE, ResolutionAction.MODIFY, ResolutionAction.MERGE_DUPLICATE} and len(targets) != 1:
            return self._defer(incoming, planning, "MISSING_CANONICAL_TARGET")
        evidence_ids = [item.id for item in self.session.scalars(select(Evidence).where(Evidence.memory_id == incoming.id))]
        if action != ResolutionAction.DEFER_FOR_REVIEW and not evidence_ids: return self._defer(incoming, planning, "MISSING_PERSISTED_EVIDENCE")
        effective = None; changes = []
        if action == ResolutionAction.REPLACE:
            effective = planning.proposed_validity_changes.get(incoming.id, {}).get("valid_from") or incoming.valid_from
            if effective is None or incoming.valid_from != effective or self._kind(incoming, "valid_from_boundary") != BoundaryKind.KNOWN: return self._defer(incoming, planning, "MISSING_REPLACEMENT_BOUNDARY")
        if action == ResolutionAction.MODIFY:
            raw = (incoming.additional_metadata or {}).get("refinement_changes")
            if not isinstance(raw, list): return self._defer(incoming, planning, "MISSING_REFINEMENT_DETAILS")
            try: changes = [Change.model_validate(item) for item in raw]
            except Exception: return self._defer(incoming, planning, "INVALID_REFINEMENT_DETAILS")
        if action == ResolutionAction.MERGE_DUPLICATE:
            target = targets[0]
            if incoming.object_value != target.object_value or not incoming.context_json or incoming.context_json != target.context_json or incoming.valid_from != target.valid_from or incoming.valid_until != target.valid_until: return self._defer(incoming, planning, "EQUIVALENCE_NOT_ESTABLISHED")
        involved = [incoming, *targets]
        temporal = {item.id: TemporalExpectation(valid_from=item.valid_from, valid_until=item.valid_until, valid_from_boundary=self._kind(item, "valid_from_boundary"), valid_until_boundary=self._kind(item, "valid_until_boundary")) for item in involved}
        conflicts = list(self.session.scalars(select(Conflict).where((Conflict.memory_a_id.in_([item.id for item in involved])) | (Conflict.memory_b_id.in_([item.id for item in involved])))))
        seed = json.dumps({"incoming":incoming.id,"action":action.value,"targets":[item.id for item in targets],"versions":{item.id:item.version for item in involved},"reference":planning.reference_at.isoformat(),"effective":effective.isoformat() if effective else None,"changes":[item.model_dump(mode="json") for item in changes]},sort_keys=True,separators=(",",":"))
        identifier = str(uuid.uuid5(uuid.NAMESPACE_URL, hashlib.sha256(seed.encode()).hexdigest()))
        return ExecutableProposal(proposal_id=identifier, incoming_memory_id=incoming.id, action=action, target_memory_ids=[item.id for item in targets], expected_versions={item.id:item.version for item in involved}, expected_statuses={item.id:item.status.value for item in involved}, expected_temporal=temporal, conflict_ids=[item.id for item in conflicts], expected_conflict_states={item.id:item.conflict_status.value for item in conflicts}, evidence_ids=evidence_ids, policy_version=planning.policy_version, reference_at=planning.reference_at, changes=changes, effective_boundary=effective, required_preconditions=[*planning.preconditions,*planning.reason_codes])

    def _defer(self, incoming, planning, reason):
        seed = f"defer:{incoming.id}:{planning.reference_at.isoformat()}:{reason}"
        return ExecutableProposal(proposal_id=str(uuid.uuid5(uuid.NAMESPACE_URL, seed)), incoming_memory_id=incoming.id, action=ResolutionAction.DEFER_FOR_REVIEW, expected_versions={incoming.id:incoming.version}, expected_statuses={incoming.id:incoming.status.value}, evidence_ids=[item.id for item in self.session.scalars(select(Evidence).where(Evidence.memory_id == incoming.id))], policy_version=planning.policy_version, reference_at=planning.reference_at, required_preconditions=[*planning.preconditions, reason])

    def build_and_persist(self, planning):
        proposal = self.build(planning)
        if proposal is None: return None
        return ProposalRepository(self.session).save(proposal, self.session.get(Memory, proposal.incoming_memory_id).workspace_id)
