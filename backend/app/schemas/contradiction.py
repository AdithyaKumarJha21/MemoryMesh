from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class NliLabel(StrEnum):
    CONTRADICTION = "contradiction"
    ENTAILMENT = "entailment"
    NEUTRAL = "neutral"


class ComparisonClassification(StrEnum):
    CONTRADICTION = "CONTRADICTION"
    EQUIVALENT = "EQUIVALENT"
    CONTEXT_COMPATIBLE = "CONTEXT_COMPATIBLE"
    TEMPORALLY_COMPATIBLE = "TEMPORALLY_COMPATIBLE"
    MULTI_VALUE_COMPATIBLE = "MULTI_VALUE_COMPATIBLE"
    RELATED_NON_CONFLICTING = "RELATED_NON_CONFLICTING"
    UNRELATED = "UNRELATED"
    POTENTIAL_CONFLICT = "POTENTIAL_CONFLICT"
    UNCERTAIN = "UNCERTAIN"


class Relationship(StrEnum):
    MATCH = "MATCH"
    DISJOINT = "DISJOINT"
    UNKNOWN = "UNKNOWN"
    DIFFERENT = "DIFFERENT"
    COMPATIBLE = "COMPATIBLE"


class PropertySemantics(StrEnum):
    SINGLE_VALUED = "SINGLE_VALUED"
    MULTI_VALUED = "MULTI_VALUED"
    UNKNOWN = "UNKNOWN"


class NliPrediction(BaseModel):
    premise: str
    hypothesis: str
    predicted_label: NliLabel
    contradiction_score: float = Field(ge=0, le=1)
    entailment_score: float = Field(ge=0, le=1)
    neutral_score: float = Field(ge=0, le=1)
    model_identifier: str
    model_revision: str
    inference_occurred: bool = True
    duration_seconds: float | None = Field(default=None, ge=0)


class ComparisonResult(BaseModel):
    incoming_memory_id: str | None = None
    compared_memory_id: str | None = None
    classification: ComparisonClassification
    entity_compatibility: Relationship
    predicate_compatibility: Relationship
    value_compatibility: Relationship
    context_relationship: Relationship
    temporal_relationship: Relationship
    property_semantics: PropertySemantics
    nli_predictions: list[NliPrediction] = Field(default_factory=list)
    semantic_similarity: float | None = Field(default=None, ge=-1, le=1)
    structured_evidence: dict[str, Any] = Field(default_factory=dict)
    reason_codes: list[str] = Field(default_factory=list)
    explanation: str
    model_rule_disagreement: bool = False
    requires_review: bool = False
    warnings: list[str] = Field(default_factory=list)
    policy_version: str = "contradiction-v1"


class AnalysisStatus(StrEnum):
    COMPLETE = "COMPLETE"
    DEGRADED = "DEGRADED"
    FAILED = "FAILED"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"


class IntegratedAnalysisResult(BaseModel):
    memory_id: str | None = None
    ingestion_succeeded: bool
    replayed: bool = False
    extraction_warnings: list[str] = Field(default_factory=list)
    embedding_available: bool = False
    candidate_count: int = 0
    analyzed_candidate_count: int = 0
    comparisons: list[ComparisonResult] = Field(default_factory=list)
    persisted_conflict_ids: list[str] = Field(default_factory=list)
    definite_contradiction_count: int = 0
    potential_conflict_count: int = 0
    review_required_count: int = 0
    analysis_status: AnalysisStatus
    warnings: list[str] = Field(default_factory=list)
    policy_version: str = "conflict-persistence-v1"
    correlation_id: str | None = None
