from __future__ import annotations

import uuid
from datetime import UTC, datetime

from app.models.enums import AuditEventType, ConflictStatus
from app.models.records import AuditEvent, Conflict, Memory
from app.repositories.persistence import ConflictRepository
from app.schemas.contradiction import AnalysisStatus, ComparisonClassification as C, IntegratedAnalysisResult
from app.services.contradiction.engine import ContradictionEngine
from app.services.ingestion import IngestionService
from app.services.semantic import EmbeddingService, HybridCandidateService, embedding_text


class ConflictIntegrationService:
    """Coordinates already-persisted pending memories; never changes their lifecycle."""
    def __init__(self, session, engine=None, embeddings=None, candidates=None, failure_hook=None):
        self.session, self.engine = session, engine or ContradictionEngine()
        self.embeddings, self.candidates, self.failure_hook = embeddings or EmbeddingService(), candidates or HybridCandidateService(), failure_hook

    def _evidence(self, result):
        data = result.model_dump(mode="json")
        data["nli_execution"] = "EXECUTED" if result.nli_predictions else ("UNAVAILABLE" if "NLI_UNAVAILABLE" in result.reason_codes else "NOT_RUN")
        data["detected_at"] = datetime.now(UTC).isoformat()
        return data

    def analyze(self, memory: Memory, limit: int = 25) -> IntegratedAnalysisResult:
        warnings, embedded = [], False
        try:
            vector = self.embeddings.embed(embedding_text(memory)); memory.embedding_vector=vector; memory.embedding_model=self.embeddings.model_name; memory.embedding_dimension=len(vector); embedded=True
            self.session.commit()
        except Exception as error:
            self.session.rollback(); warnings.append(f"embedding unavailable: {error}")
        candidates = self.candidates.search(self.session, memory, top_k=limit)
        if len(candidates) >= limit: warnings.append("candidate result limit reached; analysis may not be exhaustive")
        existing = [self.session.get(Memory, item.memory_id) for item in candidates]
        comparisons = self.engine.analyze(memory, [item for item in existing if item is not None], {item.memory_id:item.score for item in candidates})
        repo, persisted, correlation = ConflictRepository(self.session), [], str(uuid.uuid4())
        try:
            for result in comparisons:
                if result.classification not in {C.CONTRADICTION, C.POTENTIAL_CONFLICT}: continue
                status = ConflictStatus.OPEN if result.classification == C.CONTRADICTION else ConflictStatus.UNDER_REVIEW
                if repo.find(memory.id, result.compared_memory_id, status): continue
                left, right = repo.pair(memory.id, result.compared_memory_id)
                conflict = Conflict(memory_a_id=left, memory_b_id=right, conflict_type=result.classification.value, conflict_status=status, detection_method="HYBRID_CONTRADICTION_V1", context_overlap=result.context_relationship.value == "MATCH", temporal_overlap=result.temporal_relationship.value == "COMPATIBLE", metadata_json=self._evidence(result))
                repo.add(conflict); self.session.flush(); persisted.append(conflict.id)
                self.session.add(AuditEvent(event_type=AuditEventType.CONFLICT_RECORDED, entity_type="conflict", entity_id=conflict.id, action="CONFLICT_DETECTED", correlation_id=correlation, metadata_json={"classification":result.classification.value, "memory_id":memory.id}))
            if self.failure_hook: self.failure_hook()
            self.session.commit()
        except Exception:
            self.session.rollback(); raise
        definite=sum(item.classification == C.CONTRADICTION for item in comparisons); potential=sum(item.classification == C.POTENTIAL_CONFLICT for item in comparisons)
        degraded=any("NLI_UNAVAILABLE" in item.reason_codes for item in comparisons) or bool(warnings)
        return IntegratedAnalysisResult(memory_id=memory.id, ingestion_succeeded=True, embedding_available=embedded, candidate_count=len(candidates), analyzed_candidate_count=len(comparisons), comparisons=comparisons, persisted_conflict_ids=persisted, definite_contradiction_count=definite, potential_conflict_count=potential, review_required_count=sum(item.requires_review for item in comparisons), analysis_status=AnalysisStatus.DEGRADED if degraded else AnalysisStatus.COMPLETE, warnings=warnings, correlation_id=correlation)

    def ingest_and_analyze(self, *args, **kwargs) -> IntegratedAnalysisResult:
        memory, replayed, fact = IngestionService(self.session).ingest(*args, **kwargs)
        if memory is None: return IntegratedAnalysisResult(ingestion_succeeded=False, replayed=False, extraction_warnings=fact.warnings, analysis_status=AnalysisStatus.REVIEW_REQUIRED)
        result = self.analyze(memory)
        result.replayed = replayed; result.extraction_warnings = fact.warnings
        return result
