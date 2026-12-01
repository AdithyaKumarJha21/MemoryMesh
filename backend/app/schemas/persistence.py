from datetime import UTC, datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.models.enums import MemoryStatus, SourceType
class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")
    @field_validator("valid_from", "valid_until", "source_event_at", "reported_at", mode="before", check_fields=False)
    @classmethod
    def utc(cls, value):
        if value is None: return None
        if isinstance(value, datetime) and value.tzinfo is None: raise ValueError("timestamps must be timezone-aware")
        return value.astimezone(UTC) if isinstance(value, datetime) else value
class EntityCreate(Contract):
    canonical_name: str = Field(min_length=1, max_length=256); normalized_name: str = Field(min_length=1, max_length=256); entity_type: str = Field(min_length=1, max_length=128); workspace_id: str = Field(default="default", max_length=128); description: str | None = None; metadata_json: dict[str, Any] = Field(default_factory=dict)
class SourceCreate(Contract):
    name: str = Field(min_length=1, max_length=256); source_type: SourceType; reference: str | None = Field(default=None, max_length=1024); declared_reliability: float | None = Field(default=None, ge=0, le=1); metadata_json: dict[str, Any] = Field(default_factory=dict)
class MemoryCreate(Contract):
    entity_id: str; raw_statement: str = Field(min_length=1); status: MemoryStatus = MemoryStatus.PENDING_VERIFICATION; workspace_id: str = "default"; predicate: str | None = None; object_value: str | None = None; context_json: dict[str, Any] = Field(default_factory=dict); context_key: str = ""; valid_from: datetime | None = None; valid_until: datetime | None = None; source_event_at: datetime | None = None; reported_at: datetime | None = None; confidence_score: float | None = Field(default=None, ge=0, le=1)
    @field_validator("valid_until")
    @classmethod
    def interval(cls, value, info):
        start = info.data.get("valid_from")
        if value and start and value <= start: raise ValueError("valid_until must be after valid_from")
        return value
