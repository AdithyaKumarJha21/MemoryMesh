from __future__ import annotations
from datetime import datetime
from enum import StrEnum
from pydantic import BaseModel, Field
from app.models.enums import ResolutionAction
class ExecutionStatus(StrEnum): APPLIED="APPLIED"; DEFERRED="DEFERRED"; ALREADY_APPLIED="ALREADY_APPLIED"; PRECONDITION_FAILED="PRECONDITION_FAILED"; UNAUTHORIZED="UNAUTHORIZED"; FAILED="FAILED"
class ExecutionRequest(BaseModel):
 execution_id:str; incoming_memory_id:str; action:ResolutionAction; affected_memory_ids:list[str]=Field(default_factory=list); expected_versions:dict[str,int]=Field(default_factory=dict); policy_version:str="resolution-v1"; reference_at:datetime; authorization_id:str|None=None; required_preconditions:list[str]=Field(default_factory=list)
class ExecutionResult(BaseModel):
 execution_id:str; status:ExecutionStatus; decision_id:str|None=None; applied_changes:dict=Field(default_factory=dict); reason_codes:list[str]=Field(default_factory=list); warnings:list[str]=Field(default_factory=list); idempotent_replay:bool=False
