from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class ExecutionStatus(StrEnum):
    APPLIED = "APPLIED"
    DEFERRED = "DEFERRED"
    ALREADY_APPLIED = "ALREADY_APPLIED"
    PRECONDITION_FAILED = "PRECONDITION_FAILED"
    UNAUTHORIZED = "UNAUTHORIZED"
    FAILED = "FAILED"


class ExecutionRequest(BaseModel):
    """Identity-only request for an already persisted executable proposal."""

    execution_id: str
    proposal_id: str
    expected_proposal_fingerprint: str
    approval_id: str | None = None
    model_config = ConfigDict(extra="forbid")


class ExecutionResult(BaseModel):
    execution_id: str
    status: ExecutionStatus
    decision_id: str | None = None
    applied_changes: dict = Field(default_factory=dict)
    reason_codes: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    idempotent_replay: bool = False
