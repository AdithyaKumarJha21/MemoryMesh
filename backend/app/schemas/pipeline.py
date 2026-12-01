"""Typed results returned by the production memory-resolution pipeline."""
from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field

from app.models.enums import ResolutionAction


class PipelineStatus(StrEnum):
    INGESTION_REVIEW_REQUIRED = "INGESTION_REVIEW_REQUIRED"
    PROCESSED = "PROCESSED"
    DEFERRED_FOR_REVIEW = "DEFERRED_FOR_REVIEW"
    EXECUTION_FAILED = "EXECUTION_FAILED"
    SKIPPED_INCORPORATED = "SKIPPED_INCORPORATED"


class CandidateReference(BaseModel):
    memory_id: str
    score: float | None = None
    classification: str
    reasons: list[str] = Field(default_factory=list)


class MemoryPipelineResult(BaseModel):
    """An honest account of planning versus committed lifecycle work."""

    incoming_memory_id: str | None = None
    ingestion_outcome: str
    replayed: bool = False
    processing_status: PipelineStatus
    candidate_references: list[CandidateReference] = Field(default_factory=list)
    contradiction_classifications: list[str] = Field(default_factory=list)
    temporal_assessments: list[dict] = Field(default_factory=list)
    proposed_action: ResolutionAction | None = None
    persisted_proposal_id: str | None = None
    execution_proposal_id: str | None = None
    authorization_outcome: str
    approval_id: str | None = None
    executed_action: ResolutionAction | None = None
    execution_status: str | None = None
    decision_id: str | None = None
    affected_memory_ids: list[str] = Field(default_factory=list)
    conflict_ids: list[str] = Field(default_factory=list)
    review_required: bool = True
    reason_codes: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    model_availability: dict[str, bool] = Field(default_factory=dict)
