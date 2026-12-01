from __future__ import annotations

import hashlib
import json
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import ResolutionAction
from app.schemas.temporal import BoundaryKind


class Change(BaseModel):
    field: Literal["context_json", "additional_metadata", "object_type"]
    expected: object | None = None
    replacement: object
    model_config = ConfigDict(extra="forbid")


class TemporalExpectation(BaseModel):
    """Exact persisted temporal precondition for one affected memory."""

    valid_from: datetime | None = None
    valid_until: datetime | None = None
    valid_from_boundary: BoundaryKind
    valid_until_boundary: BoundaryKind
    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def valid(self):
        if self.valid_from is not None and self.valid_from_boundary != BoundaryKind.KNOWN:
            raise ValueError("valid_from timestamp requires KNOWN boundary")
        if self.valid_until is not None and self.valid_until_boundary != BoundaryKind.KNOWN:
            raise ValueError("valid_until timestamp requires KNOWN boundary")
        if self.valid_from is None and self.valid_from_boundary == BoundaryKind.KNOWN:
            raise ValueError("KNOWN valid_from requires a timestamp")
        if self.valid_until is None and self.valid_until_boundary == BoundaryKind.KNOWN:
            raise ValueError("KNOWN valid_until requires a timestamp")
        if self.valid_from and self.valid_until and self.valid_until <= self.valid_from:
            raise ValueError("valid_until must be after valid_from")
        return self


class ExecutableProposal(BaseModel):
    proposal_id: str
    incoming_memory_id: str
    action: ResolutionAction
    target_memory_ids: list[str] = Field(default_factory=list)
    expected_versions: dict[str, int] = Field(default_factory=dict)
    boundary_kinds: dict[str, BoundaryKind] = Field(default_factory=dict)
    expected_temporal: dict[str, TemporalExpectation] = Field(default_factory=dict)
    expected_statuses: dict[str, str] = Field(default_factory=dict)
    conflict_ids: list[str] = Field(default_factory=list)
    expected_conflict_states: dict[str, str] = Field(default_factory=dict)
    evidence_ids: list[str] = Field(default_factory=list)
    policy_version: str = "resolution-v1"
    reference_at: datetime
    changes: list[Change] = Field(default_factory=list)
    effective_boundary: datetime | None = None
    required_preconditions: list[str] = Field(default_factory=list)
    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def valid(self):
        if self.action == ResolutionAction.REPLACE and (
            len(self.target_memory_ids) != 1 or self.effective_boundary is None
        ):
            raise ValueError("REPLACE requires one target and effective boundary")
        if self.action == ResolutionAction.MODIFY and not self.changes:
            raise ValueError("MODIFY requires allowlisted changes")
        if self.action in {ResolutionAction.MODIFY, ResolutionAction.MERGE_DUPLICATE} and len(self.target_memory_ids) != 1:
            raise ValueError(f"{self.action.value} requires one canonical target")
        if self.action in {ResolutionAction.REJECT, ResolutionAction.INSERT_NEW} and self.changes:
            raise ValueError("action cannot patch fields")
        if (
            any(kind == BoundaryKind.UNKNOWN for kind in self.boundary_kinds.values())
            and self.action == ResolutionAction.REPLACE
        ):
            raise ValueError("REPLACE cannot use unknown temporal boundaries")
        return self

    def fingerprint(self):
        return hashlib.sha256(
            json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), default=str).encode()
        ).hexdigest()
