from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import ResolutionAction, SourceType


class APIContract(BaseModel):
    model_config = ConfigDict(extra="forbid")

    @field_validator("valid_from", "valid_until", "as_of", mode="before", check_fields=False)
    @classmethod
    def utc(cls, value):
        if value is None:
            return value
        if isinstance(value, datetime):
            if value.tzinfo is None:
                raise ValueError("timestamps must be timezone-aware")
            return value.astimezone(UTC)
        return value


class IngestRequest(APIContract):
    statement: str = Field(min_length=1, max_length=10000)
    source_name: str = Field(min_length=1, max_length=256)
    workspace_id: str = Field(default="default", min_length=1, max_length=128)
    context: dict[str, Any] | None = None
    idempotency_key: str | None = Field(default=None, max_length=128)
    structured: dict[str, Any] | None = None


class QueryRequest(APIContract):
    text: str | None = Field(default=None, max_length=2000)
    workspace_id: str = Field(default="default", min_length=1, max_length=128)
    entity_id: str | None = None
    predicate: str | None = None
    context: dict[str, Any] | None = None
    as_of: datetime | None = None
    mode: str = Field(default="current", pattern="^(current|historical|future|disputed|all)$")
    limit: int = Field(default=25, ge=1, le=100)


class ReviewRequest(APIContract):
    approval_id: str = Field(min_length=1, max_length=128)
    trusted_actor: str = Field(min_length=1, max_length=256)
    rationale: str = Field(min_length=1, max_length=4000)
    evidence_ids: list[str] = Field(default_factory=list)


class SourceResponse(BaseModel):
    id: str
    name: str
    source_type: SourceType
    reference: str | None = None
    verification_status: str
    declared_reliability: float | None = None


class MemorySummary(BaseModel):
    id: str
    workspace_id: str
    entity_id: str
    statement: str
    predicate: str | None
    object_value: str | None
    context: dict[str, Any]
    status: str
    valid_from: datetime | None
    valid_until: datetime | None
    temporal_state: str
    explanation: str
    confidence: str


class PipelineResponse(BaseModel):
    result: dict[str, Any]


class QueryResponse(BaseModel):
    results: list[MemorySummary]
    warnings: list[str] = Field(default_factory=list)
    as_of: datetime
    explanation: str


class ProvenanceResponse(BaseModel):
    memory: dict[str, Any]
    sources: list[SourceResponse]
    evidence: list[dict[str, Any]]
    decisions: list[dict[str, Any]]
    relationships: list[dict[str, Any]]
    supporting_memories: list[str]
    refining_memories: list[str]
    conflicts: list[dict[str, Any]]
    confidence: str
    warnings: list[str] = Field(default_factory=list)


class GraphNode(BaseModel):
    id: str
    label: str
    type: str
    status: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    type: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class GraphResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]

