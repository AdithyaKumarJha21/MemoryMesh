from __future__ import annotations

import hashlib

from sqlalchemy.exc import OperationalError

from app.models.enums import AuditEventType, MemoryStatus, RelationshipType, ResolutionAction
from app.models.records import AuditEvent, Conflict, DecisionAffectedMemory, Evidence, Memory, MemoryRelationship, MemoryVersion, ResolutionDecision, ResolutionExecution, ResolutionProposal
from app.schemas.execution import ExecutionRequest, ExecutionResult, ExecutionStatus
from app.schemas.temporal import BoundaryKind, EffectiveState, IntervalRelation
from app.services.resolution.authorization import ApprovalProvider
from app.services.contradiction.engine import PropertyRegistry
from app.services.resolution.proposals import ProposalRepository
from app.services.temporal.intervals import effective, relation


class ResolutionExecutor:
    """Execute only integrity-checked, persisted proposals.

    DEFER_FOR_REVIEW is deliberately the sole implemented handler. Every other
    action is authenticated and revalidated before reporting its handler gap.
    """

    def __init__(self, session, trusted_actor="internal-resolution-service"):
        self.session, self.trusted_actor = session, trusted_actor
        self.properties = PropertyRegistry()

    @staticmethod
    def _failure(request, status, code):
        return ExecutionResult(execution_id=request.execution_id, status=status, reason_codes=[code])

    def _load_proposal(self, request):
        row = self.session.get(ResolutionProposal, request.proposal_id)
        if row is None:
            return None, None, "PROPOSAL_NOT_FOUND"
        try:
            proposal = ProposalRepository(self.session).get(request.proposal_id)
        except (TypeError, ValueError):
            return None, None, "PROPOSAL_INTEGRITY_FAILURE"
        if proposal is None or proposal.proposal_id != row.proposal_id:
            return None, None, "PROPOSAL_ID_MISMATCH"
        if request.expected_proposal_fingerprint != row.fingerprint:
            return None, None, "PROPOSAL_FINGERPRINT_MISMATCH"
        if proposal.policy_version != row.policy_version or proposal.action.value != row.action:
            return None, None, "PROPOSAL_METADATA_MISMATCH"
        return row, proposal, None

    def _validate_state(self, row, proposal):
        incoming = self.session.get(Memory, proposal.incoming_memory_id)
        if incoming is None:
            return "INCOMING_NOT_FOUND"
        if incoming.workspace_id != row.workspace_id:
            return "INCOMING_WORKSPACE_MISMATCH"
        involved = {proposal.incoming_memory_id, *proposal.target_memory_ids}
        memories = {incoming.id: incoming}
        for memory_id in proposal.target_memory_ids:
            memory = self.session.get(Memory, memory_id)
            if memory is None:
                return "TARGET_NOT_FOUND"
            if memory.workspace_id != row.workspace_id:
                return "TARGET_WORKSPACE_MISMATCH"
            memories[memory_id] = memory
        if proposal.action == ResolutionAction.REPLACE:
            # A legacy NULL without boundary metadata cannot imply infinity.
            for memory in memories.values():
                metadata = memory.additional_metadata or {}
                if metadata.get("valid_from_boundary") in {None, BoundaryKind.UNKNOWN.value} or metadata.get("valid_until_boundary") in {None, BoundaryKind.UNKNOWN.value}:
                    return "LEGACY_TEMPORAL_BOUNDARY"
        for memory_id, version in proposal.expected_versions.items():
            memory = memories.get(memory_id) or self.session.get(Memory, memory_id)
            if memory is None or memory.workspace_id != row.workspace_id or memory.version != version:
                return "STALE_MEMORY_VERSION"
        for memory_id, status in proposal.expected_statuses.items():
            memory = memories.get(memory_id) or self.session.get(Memory, memory_id)
            if memory is None or memory.workspace_id != row.workspace_id or memory.status.value != status:
                return "STALE_LIFECYCLE_STATUS"
        for memory_id, expected in proposal.expected_temporal.items():
            memory = memories.get(memory_id) or self.session.get(Memory, memory_id)
            metadata = {} if memory is None else memory.additional_metadata or {}
            if (
                memory is None
                or memory.workspace_id != row.workspace_id
                or memory.valid_from != expected.valid_from
                or memory.valid_until != expected.valid_until
                or metadata.get("valid_from_boundary") != expected.valid_from_boundary.value
                or metadata.get("valid_until_boundary") != expected.valid_until_boundary.value
            ):
                return "STALE_TEMPORAL_BOUNDARY"
        for conflict_id in proposal.conflict_ids:
            conflict = self.session.get(Conflict, conflict_id)
            if conflict is None:
                return "CONFLICT_NOT_FOUND"
            expected = proposal.expected_conflict_states.get(conflict_id)
            if expected and conflict.conflict_status.value != expected:
                return "STALE_CONFLICT_STATE"
        for evidence_id in proposal.evidence_ids:
            evidence = self.session.get(Evidence, evidence_id)
            if evidence is None:
                return "EVIDENCE_MISSING"
            if evidence.memory_id not in involved:
                return "EVIDENCE_NOT_APPLICABLE"
        return None

    def _validate_approval(self, request, row, proposal):
        if proposal.action == ResolutionAction.DEFER_FOR_REVIEW:
            return None
        if not request.approval_id:
            return "APPROVAL_REQUIRED"
        provider = ApprovalProvider(self.session)
        approved, code = provider.validate(
            request.approval_id,
            workspace_id=row.workspace_id,
            incoming_memory_id=proposal.incoming_memory_id,
            action=proposal.action,
            target_memory_ids=proposal.target_memory_ids,
            fingerprint=row.fingerprint,
        )
        if not approved:
            return code
        involved = {proposal.incoming_memory_id, *proposal.target_memory_ids}
        approval = provider.get(request.approval_id)
        for evidence_id in approval.evidence_ids:
            evidence = self.session.get(Evidence, evidence_id)
            if evidence is None or evidence.memory_id not in involved:
                return "APPROVAL_EVIDENCE_NOT_APPLICABLE"
        return None

    @staticmethod
    def _boundary_kind(memory, field):
        metadata = memory.additional_metadata or {}
        value = memory.valid_from if field == "valid_from_boundary" else memory.valid_until
        raw = metadata.get(field)
        if raw is None:
            return BoundaryKind.UNKNOWN
        try:
            kind = BoundaryKind(raw)
            if value is not None and kind != BoundaryKind.KNOWN:
                return BoundaryKind.UNKNOWN
            if value is None and kind == BoundaryKind.KNOWN:
                return BoundaryKind.UNKNOWN
            return kind
        except ValueError:
            return BoundaryKind.UNKNOWN

    def _effective_state(self, memory, reference_at):
        try:
            return effective(
                memory.valid_from, memory.valid_until, reference_at,
                self._boundary_kind(memory, "valid_from_boundary"),
                self._boundary_kind(memory, "valid_until_boundary"),
            )
        except ValueError:
            return EffectiveState.UNKNOWN

    def _compatible(self, incoming, existing):
        """Return whether two persisted memories can coexist without inference."""
        if incoming.entity_id != existing.entity_id or self.properties.key(incoming) != self.properties.key(existing):
            return True
        if incoming.object_value == existing.object_value:
            return True
        if self.properties.semantics(incoming.predicate).value == "MULTI_VALUED":
            return True
        left, right = incoming.context_json or {}, existing.context_json or {}
        shared = set(left) & set(right)
        if left and right and any(left[key] != right[key] for key in shared):
            return True
        # Missing context is ambiguity, never evidence of separation.
        try:
            temporal = relation(
                incoming.valid_from, incoming.valid_until, existing.valid_from, existing.valid_until,
                self._boundary_kind(incoming, "valid_from_boundary"),
                self._boundary_kind(incoming, "valid_until_boundary"),
                self._boundary_kind(existing, "valid_from_boundary"),
                self._boundary_kind(existing, "valid_until_boundary"),
            )
        except ValueError:
            return False
        return temporal in {IntervalRelation.DISJOINT_BEFORE, IntervalRelation.DISJOINT_AFTER, IntervalRelation.ADJACENT}

    @staticmethod
    def _snapshot(memory):
        return {
            "raw_statement": memory.raw_statement,
            "predicate": memory.predicate,
            "object_value": memory.object_value,
            "context_json": memory.context_json,
            "status": memory.status.value,
            "valid_from": memory.valid_from.isoformat() if memory.valid_from else None,
            "valid_until": memory.valid_until.isoformat() if memory.valid_until else None,
            "additional_metadata": memory.additional_metadata,
        }

    def _apply_status(self, memory, status, reason):
        previous = self._snapshot(memory)
        memory.status = status
        memory.version += 1
        self.session.add(MemoryVersion(memory_id=memory.id, version=memory.version, status=status, snapshot=self._snapshot(memory), reason=reason))
        return previous

    def _new_decision(self, proposal, approval_id, reason):
        decision = ResolutionDecision(
            incoming_memory_id=proposal.incoming_memory_id,
            resolution_action=proposal.action,
            decision_reason=reason,
            policy_version=proposal.policy_version,
            structured_decision_trace={
                "proposal_id": proposal.proposal_id,
                "proposal_fingerprint": proposal.fingerprint(),
                "approval_id": approval_id,
                "evidence_ids": proposal.evidence_ids,
                "conflict_ids": proposal.conflict_ids,
                "effective_boundary": proposal.effective_boundary.isoformat() if proposal.effective_boundary else None,
            },
            requires_human_review=False,
        )
        self.session.add(decision)
        self.session.flush()
        self.session.add(DecisionAffectedMemory(decision_id=decision.id, memory_id=proposal.incoming_memory_id, role="INCOMING"))
        for target_id in proposal.target_memory_ids:
            self.session.add(DecisionAffectedMemory(decision_id=decision.id, memory_id=target_id, role="AFFECTED"))
        return decision

    def _finish(self, request, payload, proposal, decision, previous, applied):
        self.session.add(ResolutionExecution(execution_id=request.execution_id, payload_hash=payload, decision_id=decision.id, status="APPLIED"))
        self.session.add(AuditEvent(
            event_type=AuditEventType.DECISION_RECORDED,
            entity_type="memory",
            entity_id=proposal.incoming_memory_id,
            action=f"RESOLUTION_{proposal.action.value}",
            correlation_id=request.execution_id,
            previous_state=previous,
            resulting_state=applied,
            metadata_json={"proposal_id": proposal.proposal_id, "approval_id": request.approval_id, "evidence_ids": proposal.evidence_ids},
        ))
        self.session.commit()
        return ExecutionResult(execution_id=request.execution_id, status=ExecutionStatus.APPLIED, decision_id=decision.id, applied_changes=applied)

    def _execute_insert_new(self, request, payload, row, proposal):
        incoming = self.session.get(Memory, proposal.incoming_memory_id)
        if incoming.status != MemoryStatus.PENDING_VERIFICATION:
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "INCOMING_NOT_ELIGIBLE")
        state = self._effective_state(incoming, proposal.reference_at)
        if state == EffectiveState.UNKNOWN:
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "TEMPORAL_AMBIGUITY")
        candidates = self.session.query(Memory).filter(
            Memory.workspace_id == row.workspace_id, Memory.entity_id == incoming.entity_id,
            Memory.status == MemoryStatus.ACTIVE, Memory.id != incoming.id,
        ).all()
        if any(not self._compatible(incoming, candidate) for candidate in candidates):
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "NEW_INCOMPATIBLE_AUTHORITATIVE_FACT")
        status = {EffectiveState.CURRENT: MemoryStatus.ACTIVE, EffectiveState.FUTURE: MemoryStatus.SCHEDULED, EffectiveState.HISTORICAL: MemoryStatus.EXPIRED}[state]
        previous = self._apply_status(incoming, status, "Authorized INSERT_NEW execution")
        decision = self._new_decision(proposal, request.approval_id, "Authorized new-memory lifecycle execution")
        return self._finish(request, payload, proposal, decision, previous, {"memory_id": incoming.id, "status": status.value, "action": proposal.action.value})

    def _execute_coexist(self, request, payload, row, proposal):
        incoming = self.session.get(Memory, proposal.incoming_memory_id)
        if incoming.status != MemoryStatus.PENDING_VERIFICATION or not proposal.target_memory_ids:
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "INCOMING_OR_TARGET_NOT_ELIGIBLE")
        state = self._effective_state(incoming, proposal.reference_at)
        if state == EffectiveState.UNKNOWN:
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "TEMPORAL_AMBIGUITY")
        targets = [self.session.get(Memory, target_id) for target_id in proposal.target_memory_ids]
        if any(target is None or not self._compatible(incoming, target) for target in targets):
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "COEXISTENCE_NOT_ESTABLISHED")
        status = {EffectiveState.CURRENT: MemoryStatus.ACTIVE, EffectiveState.FUTURE: MemoryStatus.SCHEDULED, EffectiveState.HISTORICAL: MemoryStatus.EXPIRED}[state]
        previous = self._apply_status(incoming, status, "Authorized COEXIST execution")
        decision = self._new_decision(proposal, request.approval_id, "Authorized compatible-memory lifecycle execution")
        return self._finish(request, payload, proposal, decision, previous, {"memory_id": incoming.id, "status": status.value, "action": proposal.action.value, "coexisting_with": proposal.target_memory_ids})

    def _execute_reject(self, request, payload, proposal):
        incoming = self.session.get(Memory, proposal.incoming_memory_id)
        approval = ApprovalProvider(self.session).get(request.approval_id)
        if incoming.status != MemoryStatus.PENDING_VERIFICATION:
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "INCOMING_NOT_ELIGIBLE")
        if approval is None or not approval.rationale.strip() or not proposal.evidence_ids:
            return self._failure(request, ExecutionStatus.UNAUTHORIZED, "REJECTION_EVIDENCE_OR_RATIONALE_MISSING")
        previous = self._apply_status(incoming, MemoryStatus.REJECTED, "Authorized REJECT execution")
        decision = self._new_decision(proposal, request.approval_id, approval.rationale)
        return self._finish(request, payload, proposal, decision, previous, {"memory_id": incoming.id, "status": MemoryStatus.REJECTED.value, "action": proposal.action.value})

    def _canonical_pair(self, proposal):
        incoming = self.session.get(Memory, proposal.incoming_memory_id)
        target = self.session.get(Memory, proposal.target_memory_ids[0])
        if incoming.status != MemoryStatus.PENDING_VERIFICATION or target.status != MemoryStatus.ACTIVE:
            return None, None, "CANONICAL_MEMORY_NOT_ELIGIBLE"
        if incoming.entity_id != target.entity_id or self.properties.key(incoming) != self.properties.key(target) or incoming.object_value != target.object_value:
            return None, None, "MODIFICATION_SCOPE_MISMATCH"
        return incoming, target, None

    @staticmethod
    def _context_key(context):
        return ";".join(f"{key}={value}" for key, value in sorted(context.items()))

    def _context_refinement_safe(self, incoming, target, refined_context):
        if not isinstance(refined_context, dict) or not refined_context:
            return False
        if any(refined_context.get(key) != value for key, value in (target.context_json or {}).items()):
            return False
        candidates = self.session.query(Memory).filter(
            Memory.workspace_id == target.workspace_id, Memory.entity_id == target.entity_id,
            Memory.status.in_([MemoryStatus.ACTIVE, MemoryStatus.SCHEDULED]),
            Memory.id.notin_([incoming.id, target.id]),
        ).all()
        for candidate in candidates:
            if self.properties.key(candidate) != self.properties.key(target) or candidate.object_value == target.object_value:
                continue
            other = candidate.context_json or {}
            shared = set(refined_context) & set(other)
            if not (refined_context and other and any(refined_context[key] != other[key] for key in shared)):
                return False
        return True

    def _execute_modify(self, request, payload, proposal):
        incoming, target, error = self._canonical_pair(proposal)
        if error:
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, error)
        allowed_metadata = {"correction_note", "context_note", "operator_note"}
        fields, changes = set(), {}
        for change in proposal.changes:
            if change.field in fields:
                return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "DUPLICATE_MODIFICATION_FIELD")
            fields.add(change.field)
            if change.field == "context_json":
                if change.expected != target.context_json or not self._context_refinement_safe(incoming, target, change.replacement):
                    return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "UNSAFE_CONTEXT_REFINEMENT")
                changes[change.field] = dict(change.replacement)
            elif change.field == "additional_metadata":
                if change.expected != target.additional_metadata or not isinstance(change.replacement, dict) or not change.replacement:
                    return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "INVALID_METADATA_REFINEMENT")
                if not set(change.replacement).issubset(allowed_metadata):
                    return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "PROTECTED_METADATA_FIELD")
                changes[change.field] = dict(change.replacement)
            elif change.field == "object_type":
                supported_types = {"runtime", "runtime_version", "software_version", "version"}
                if (
                    change.expected != target.object_type
                    or not isinstance(change.replacement, str)
                    or not change.replacement.strip()
                    or len(change.replacement.strip()) > 64
                    or any(character.isspace() for character in change.replacement.strip())
                    or change.replacement.strip().casefold() == (target.object_value or "").casefold()
                    or change.replacement.strip().casefold() not in supported_types
                ):
                    return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "INVALID_OBJECT_TYPE_REFINEMENT")
                changes[change.field] = change.replacement.strip()
            else:
                return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "UNAUTHORIZED_MODIFICATION_FIELD")
        previous = self._snapshot(target)
        if "context_json" in changes:
            target.context_json = changes["context_json"]
            target.context_key = self._context_key(target.context_json)
        if "additional_metadata" in changes:
            metadata = dict(target.additional_metadata or {})
            metadata.update(changes["additional_metadata"])
            target.additional_metadata = metadata
        if "object_type" in changes:
            target.object_type = changes["object_type"]
        if "context_json" in changes or "object_type" in changes:
            target.embedding_vector = None
            target.embedding_model = None
            target.embedding_dimension = None
        target.version += 1
        self.session.add(MemoryVersion(memory_id=target.id, version=target.version, status=target.status, snapshot=self._snapshot(target), reason="Authorized MODIFY refinement"))
        relationship = self.session.query(MemoryRelationship).filter_by(source_memory_id=incoming.id, target_memory_id=target.id, relationship_type=RelationshipType.REFINES).one_or_none()
        if relationship is None:
            self.session.add(MemoryRelationship(source_memory_id=incoming.id, target_memory_id=target.id, relationship_type=RelationshipType.REFINES, relationship_origin="RESOLUTION_EXECUTOR", verification_status="APPROVED", metadata_json={"evidence_ids": proposal.evidence_ids}))
        decision = self._new_decision(proposal, request.approval_id, "Authorized canonical refinement")
        return self._finish(request, payload, proposal, decision, {"canonical": previous, "refinement": self._snapshot(incoming)}, {"action": proposal.action.value, "canonical_memory_id": target.id, "modified_fields": sorted(changes), "incoming_memory_id": incoming.id, "incoming_status": incoming.status.value})

    def _equivalent_applicability(self, incoming, target):
        if not incoming.context_json or not target.context_json or incoming.context_json != target.context_json:
            return False
        kinds = [self._boundary_kind(incoming, "valid_from_boundary"), self._boundary_kind(incoming, "valid_until_boundary"), self._boundary_kind(target, "valid_from_boundary"), self._boundary_kind(target, "valid_until_boundary")]
        if BoundaryKind.UNKNOWN in kinds:
            return False
        return incoming.valid_from == target.valid_from and incoming.valid_until == target.valid_until and kinds[0] == kinds[2] and kinds[1] == kinds[3]

    def _execute_merge_duplicate(self, request, payload, proposal):
        incoming, target, error = self._canonical_pair(proposal)
        if error:
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "DUPLICATE_SCOPE_MISMATCH" if error == "MODIFICATION_SCOPE_MISMATCH" else error)
        if not self._equivalent_applicability(incoming, target):
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "EQUIVALENT_APPLICABILITY_NOT_ESTABLISHED")
        previous = self._snapshot(target)
        target.version += 1
        self.session.add(MemoryVersion(memory_id=target.id, version=target.version, status=target.status, snapshot=self._snapshot(target), reason="Authorized duplicate evidence consolidation"))
        relationship = self.session.query(MemoryRelationship).filter_by(source_memory_id=incoming.id, target_memory_id=target.id, relationship_type=RelationshipType.SUPPORTS).one_or_none()
        if relationship is None:
            self.session.add(MemoryRelationship(source_memory_id=incoming.id, target_memory_id=target.id, relationship_type=RelationshipType.SUPPORTS, relationship_origin="RESOLUTION_EXECUTOR", verification_status="APPROVED", metadata_json={"resolution": "MERGE_DUPLICATE", "evidence_ids": proposal.evidence_ids, "independent_corroboration": False}))
        decision = self._new_decision(proposal, request.approval_id, "Authorized evidence-preserving duplicate consolidation")
        return self._finish(request, payload, proposal, decision, {"canonical": previous, "duplicate": self._snapshot(incoming)}, {"action": proposal.action.value, "canonical_memory_id": target.id, "duplicate_memory_id": incoming.id, "duplicate_status": incoming.status.value, "evidence_ids": proposal.evidence_ids})

    def _replace_target(self, target, boundary, status, reason):
        previous = self._snapshot(target)
        metadata = dict(target.additional_metadata or {})
        metadata["valid_until_boundary"] = BoundaryKind.KNOWN.value
        target.valid_until = boundary
        target.additional_metadata = metadata
        target.status = status
        target.version += 1
        self.session.add(MemoryVersion(memory_id=target.id, version=target.version, status=status, snapshot=self._snapshot(target), reason=reason))
        return previous

    def _has_new_incompatible_authority(self, incoming, target, workspace_id):
        candidates = self.session.query(Memory).filter(
            Memory.workspace_id == workspace_id,
            Memory.entity_id == incoming.entity_id,
            Memory.id.notin_([incoming.id, target.id]),
            Memory.status.in_([MemoryStatus.ACTIVE, MemoryStatus.SCHEDULED]),
        ).all()
        return any(not self._compatible(incoming, candidate) for candidate in candidates)

    def _execute_replace(self, request, payload, row, proposal):
        incoming = self.session.get(Memory, proposal.incoming_memory_id)
        target = self.session.get(Memory, proposal.target_memory_ids[0])
        # Refresh the two mutable rows immediately before transition so a
        # retained SQLite session cannot apply against an identity-map copy.
        self.session.refresh(incoming)
        self.session.refresh(target)
        boundary = proposal.effective_boundary
        if (
            incoming.version != proposal.expected_versions.get(incoming.id)
            or target.version != proposal.expected_versions.get(target.id)
            or incoming.status.value != proposal.expected_statuses.get(incoming.id)
            or target.status.value != proposal.expected_statuses.get(target.id)
        ):
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "STALE_MEMORY_VERSION")
        if incoming.status != MemoryStatus.PENDING_VERIFICATION or target.status != MemoryStatus.ACTIVE:
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "REPLACEMENT_MEMORY_NOT_ELIGIBLE")
        if (
            incoming.entity_id != target.entity_id
            or self.properties.key(incoming) != self.properties.key(target)
            or incoming.context_json != target.context_json
            or incoming.object_value == target.object_value
        ):
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "REPLACEMENT_SCOPE_MISMATCH")
        if (
            boundary is None
            or self._boundary_kind(incoming, "valid_from_boundary") != BoundaryKind.KNOWN
            or incoming.valid_from != boundary
            or self._boundary_kind(target, "valid_from_boundary") != BoundaryKind.KNOWN
            or self._boundary_kind(target, "valid_until_boundary") != BoundaryKind.UNBOUNDED
            or target.valid_from is None
            or boundary <= target.valid_from
        ):
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "INVALID_REPLACEMENT_BOUNDARY")
        successor_state = self._effective_state(incoming, proposal.reference_at)
        if successor_state == EffectiveState.UNKNOWN:
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "TEMPORAL_AMBIGUITY")
        if successor_state == EffectiveState.HISTORICAL:
            # A late interval must not erase a fact that is currently authoritative.
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "HISTORICAL_REPLACEMENT_AMBIGUOUS")
        if self._has_new_incompatible_authority(incoming, target, row.workspace_id):
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "NEW_INCOMPATIBLE_AUTHORITATIVE_FACT")

        if successor_state == EffectiveState.FUTURE:
            target_status, incoming_status = MemoryStatus.ACTIVE, MemoryStatus.SCHEDULED
            reason = "Authorized future REPLACE execution"
        else:
            target_status, incoming_status = MemoryStatus.SUPERSEDED, MemoryStatus.ACTIVE
            reason = "Authorized current REPLACE execution"
        target_previous = self._replace_target(target, boundary, target_status, reason)
        incoming_previous = self._apply_status(incoming, incoming_status, reason)
        existing = self.session.query(MemoryRelationship).filter_by(
            source_memory_id=incoming.id, target_memory_id=target.id, relationship_type=RelationshipType.SUPERSEDES
        ).one_or_none()
        if existing is None:
            self.session.add(MemoryRelationship(source_memory_id=incoming.id, target_memory_id=target.id, relationship_type=RelationshipType.SUPERSEDES, relationship_origin="RESOLUTION_EXECUTOR", verification_status="APPROVED"))
        decision = self._new_decision(proposal, request.approval_id, reason)
        applied = {
            "action": proposal.action.value,
            "effective_boundary": boundary.isoformat(),
            "previous": {"memory_id": target.id, "status": target_status.value, "valid_until": boundary.isoformat()},
            "successor": {"memory_id": incoming.id, "status": incoming_status.value, "valid_from": incoming.valid_from.isoformat()},
            "relationship": {"source_memory_id": incoming.id, "target_memory_id": target.id, "type": RelationshipType.SUPERSEDES.value},
        }
        return self._finish(request, payload, proposal, decision, {"previous": target_previous, "successor": incoming_previous}, applied)

    def execute(self, request: ExecutionRequest) -> ExecutionResult:
        payload = hashlib.sha256(request.model_dump_json().encode()).hexdigest()
        existing = self.session.query(ResolutionExecution).filter_by(execution_id=request.execution_id).one_or_none()
        if existing:
            if existing.payload_hash != payload:
                return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "EXECUTION_ID_PAYLOAD_CONFLICT")
            return ExecutionResult(execution_id=request.execution_id, status=ExecutionStatus.ALREADY_APPLIED, decision_id=existing.decision_id, idempotent_replay=True)
        row, proposal, error = self._load_proposal(request)
        if error:
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, error)
        error = self._validate_state(row, proposal)
        if error:
            return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, error)
        error = self._validate_approval(request, row, proposal)
        if error:
            return self._failure(request, ExecutionStatus.UNAUTHORIZED, error)
        if proposal.action == ResolutionAction.INSERT_NEW:
            try:
                return self._execute_insert_new(request, payload, row, proposal)
            except Exception:
                self.session.rollback()
                raise
        if proposal.action == ResolutionAction.COEXIST:
            try:
                return self._execute_coexist(request, payload, row, proposal)
            except Exception:
                self.session.rollback()
                raise
        if proposal.action == ResolutionAction.REJECT:
            try:
                return self._execute_reject(request, payload, proposal)
            except Exception:
                self.session.rollback()
                raise
        if proposal.action == ResolutionAction.REPLACE:
            try:
                return self._execute_replace(request, payload, row, proposal)
            except OperationalError as error:
                self.session.rollback()
                if "locked" in str(error).casefold() or "busy" in str(error).casefold():
                    return self._failure(request, ExecutionStatus.PRECONDITION_FAILED, "CONCURRENT_EXECUTION_CONFLICT")
                raise
            except Exception:
                self.session.rollback()
                raise
        if proposal.action == ResolutionAction.MODIFY:
            try:
                return self._execute_modify(request, payload, proposal)
            except Exception:
                self.session.rollback()
                raise
        if proposal.action == ResolutionAction.MERGE_DUPLICATE:
            try:
                return self._execute_merge_duplicate(request, payload, proposal)
            except Exception:
                self.session.rollback()
                raise
        if proposal.action != ResolutionAction.DEFER_FOR_REVIEW:
            return self._failure(request, ExecutionStatus.FAILED, "HANDLER_NOT_IMPLEMENTED")
        try:
            decision = ResolutionDecision(
                incoming_memory_id=proposal.incoming_memory_id,
                resolution_action=ResolutionAction.DEFER_FOR_REVIEW,
                decision_reason="Deferred by persisted transactional proposal",
                policy_version=proposal.policy_version,
                structured_decision_trace={
                    "proposal_id": proposal.proposal_id,
                    "proposal_fingerprint": proposal.fingerprint(),
                    "evidence_ids": proposal.evidence_ids,
                    "conflict_ids": proposal.conflict_ids,
                },
                requires_human_review=True,
            )
            self.session.add(decision)
            self.session.flush()
            self.session.add(ResolutionExecution(execution_id=request.execution_id, payload_hash=payload, decision_id=decision.id, status="APPLIED"))
            self.session.add(AuditEvent(event_type=AuditEventType.DECISION_RECORDED, entity_type="resolution_decision", entity_id=decision.id, action="RESOLUTION_DEFERRED"))
            self.session.commit()
            return ExecutionResult(execution_id=request.execution_id, status=ExecutionStatus.DEFERRED, decision_id=decision.id, applied_changes={"decision": "DEFER_FOR_REVIEW"})
        except Exception:
            self.session.rollback()
            raise
