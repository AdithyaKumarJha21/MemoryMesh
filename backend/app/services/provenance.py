from __future__ import annotations

from sqlalchemy import select

from app.models.enums import RelationshipType
from app.models.records import Conflict, DecisionAffectedMemory, Evidence, Memory, MemoryRelationship, ResolutionDecision, Source


class ProvenanceService:
    def __init__(self, session): self.session = session

    def _memory_ids(self, memory_id: str) -> set[str]:
        ids = {memory_id}
        for relation in self.session.scalars(select(MemoryRelationship).where((MemoryRelationship.source_memory_id == memory_id) | (MemoryRelationship.target_memory_id == memory_id))):
            if relation.relationship_type in {RelationshipType.SUPPORTS, RelationshipType.REFINES}:
                ids.add(relation.source_memory_id); ids.add(relation.target_memory_id)
        return ids

    @staticmethod
    def _source(source):
        return {"id": source.id, "name": source.name, "source_type": source.source_type.value, "reference": source.reference, "verification_status": source.verification_status, "declared_reliability": source.declared_reliability}

    def get(self, memory_id: str) -> dict | None:
        memory = self.session.get(Memory, memory_id)
        if memory is None: return None
        ids = self._memory_ids(memory_id)
        evidence = list(self.session.scalars(select(Evidence).where(Evidence.memory_id.in_(ids)).order_by(Evidence.created_at)))
        source_ids = {item.source_id for item in evidence}
        sources = list(self.session.scalars(select(Source).where(Source.id.in_(source_ids)))) if source_ids else []
        decisions = list(self.session.scalars(select(ResolutionDecision).where(ResolutionDecision.incoming_memory_id.in_(ids)).order_by(ResolutionDecision.created_at)))
        relationships = list(self.session.scalars(select(MemoryRelationship).where((MemoryRelationship.source_memory_id.in_(ids)) | (MemoryRelationship.target_memory_id.in_(ids)))))
        conflicts = list(self.session.scalars(select(Conflict).where((Conflict.memory_a_id.in_(ids)) | (Conflict.memory_b_id.in_(ids)))))
        corroboration = {(item.source_id) for item in evidence}
        confidence = "VERIFIED" if any(s.verification_status == "VERIFIED" for s in sources) else "SUPPORTED" if corroboration else "UNKNOWN"
        return {
            "memory": {"id": memory.id, "statement": memory.raw_statement, "workspace_id": memory.workspace_id, "status": memory.status.value, "valid_from": memory.valid_from, "valid_until": memory.valid_until, "ingested_at": memory.ingested_at, "confidence_score": memory.confidence_score},
            "sources": [self._source(item) for item in sources],
            "evidence": [{"id": item.id, "memory_id": item.memory_id, "source_id": item.source_id, "text": item.evidence_text, "reference": item.evidence_reference, "extraction_confidence": item.extraction_confidence} for item in evidence],
            "decisions": [{"id": item.id, "action": item.resolution_action.value, "reason": item.decision_reason, "policy_version": item.policy_version, "trace": item.structured_decision_trace, "requires_human_review": item.requires_human_review, "created_at": item.created_at} for item in decisions],
            "relationships": [{"id": item.id, "source_memory_id": item.source_memory_id, "target_memory_id": item.target_memory_id, "type": item.relationship_type.value, "metadata": item.metadata_json} for item in relationships],
            "supporting_memories": [item.source_memory_id for item in relationships if item.target_memory_id == memory_id and item.relationship_type == RelationshipType.SUPPORTS],
            "refining_memories": [item.source_memory_id for item in relationships if item.target_memory_id == memory_id and item.relationship_type == RelationshipType.REFINES],
            "conflicts": [{"id": item.id, "memory_a_id": item.memory_a_id, "memory_b_id": item.memory_b_id, "type": item.conflict_type, "status": item.conflict_status.value, "metadata": item.metadata_json} for item in conflicts],
            "confidence": confidence,
            "warnings": ["Confidence is qualitative; source verification and evidence count are not probabilities."],
        }

