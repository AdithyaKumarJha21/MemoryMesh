from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select

from app.models.enums import MemoryStatus, RelationshipType
from app.models.records import Conflict, Memory, MemoryRelationship, ResolutionDecision
from app.schemas.api import MemorySummary
from app.schemas.temporal import BoundaryKind, EffectiveState
from app.services.temporal.intervals import effective


class RetrievalService:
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

    def _incorporated(self, memory_id):
        relation = self.session.scalar(select(MemoryRelationship).where(MemoryRelationship.source_memory_id == memory_id, MemoryRelationship.relationship_type.in_([RelationshipType.SUPPORTS, RelationshipType.REFINES])))
        return relation is not None and self.session.scalar(select(ResolutionDecision).where(ResolutionDecision.incoming_memory_id == memory_id, ResolutionDecision.resolution_action.in_(["MODIFY", "MERGE_DUPLICATE"]))) is not None

    def search(self, *, workspace_id="default", entity_id=None, predicate=None, context=None, text=None, as_of=None, mode="current", limit=25):
        at = as_of or datetime.now(UTC)
        query = select(Memory).where(Memory.workspace_id == workspace_id)
        if entity_id: query = query.where(Memory.entity_id == entity_id)
        if predicate: query = query.where(Memory.predicate == predicate)
        items = list(self.session.scalars(query.order_by(Memory.ingested_at.desc(), Memory.id).limit(limit * 4)))
        results, warnings = [], []
        for memory in items:
            if memory.status == MemoryStatus.REJECTED: continue
            if mode in {"current", "historical", "future", "all"} and self._incorporated(memory.id): continue
            if context is not None and any((memory.context_json or {}).get(k) != v for k, v in context.items()): continue
            if text:
                haystack = f"{memory.raw_statement} {memory.object_value or ''}".casefold()
                if not all(term in haystack for term in text.casefold().split()): continue
            state = effective(memory.valid_from, memory.valid_until, at, self._kind(memory, "valid_from_boundary"), self._kind(memory, "valid_until_boundary"))
            if mode == "current" and state != EffectiveState.CURRENT: continue
            if mode == "future" and state != EffectiveState.FUTURE: continue
            if mode == "historical" and state not in {EffectiveState.CURRENT, EffectiveState.HISTORICAL}: continue
            if mode == "disputed":
                conflict = self.session.scalar(select(Conflict).where(Conflict.conflict_status.in_(["OPEN", "UNDER_REVIEW"]), (Conflict.memory_a_id == memory.id) | (Conflict.memory_b_id == memory.id)))
                if conflict is None: continue
            confidence = "VERIFIED" if memory.confidence_score is not None and memory.confidence_score >= .8 else "SUPPORTED" if memory.status in {MemoryStatus.ACTIVE, MemoryStatus.SCHEDULED} else "UNKNOWN"
            results.append(MemorySummary(id=memory.id, workspace_id=memory.workspace_id, entity_id=memory.entity_id, statement=memory.raw_statement, predicate=memory.predicate, object_value=memory.object_value, context=memory.context_json, status=memory.status.value, valid_from=memory.valid_from, valid_until=memory.valid_until, temporal_state=state.value, explanation=f"Selected by workspace/scope filters at {at.isoformat()} with {state.value} applicability.", confidence=confidence))
            if state == EffectiveState.UNKNOWN: warnings.append(f"Memory {memory.id} has ambiguous temporal boundaries.")
            if len(results) >= limit: break
        return results, warnings, at

