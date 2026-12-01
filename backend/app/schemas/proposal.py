from __future__ import annotations
import hashlib,json
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, model_validator
from app.models.enums import ResolutionAction
from app.schemas.temporal import BoundaryKind
class Change(BaseModel): field:Literal["context_json","additional_metadata","object_type"]; expected:object|None=None; replacement:object
class ExecutableProposal(BaseModel):
 proposal_id:str; incoming_memory_id:str; action:ResolutionAction; target_memory_ids:list[str]=Field(default_factory=list); expected_versions:dict[str,int]=Field(default_factory=dict); boundary_kinds:dict[str,BoundaryKind]=Field(default_factory=dict); expected_statuses:dict[str,str]=Field(default_factory=dict); conflict_ids:list[str]=Field(default_factory=list); evidence_ids:list[str]=Field(default_factory=list); policy_version:str="resolution-v1"; reference_at:datetime; changes:list[Change]=Field(default_factory=list); effective_boundary:datetime|None=None; required_preconditions:list[str]=Field(default_factory=list)
 @model_validator(mode="after")
 def valid(self):
  if self.action==ResolutionAction.REPLACE and (len(self.target_memory_ids)!=1 or self.effective_boundary is None): raise ValueError("REPLACE requires one target and effective boundary")
  if self.action==ResolutionAction.MODIFY and not self.changes: raise ValueError("MODIFY requires allowlisted changes")
  if self.action in {ResolutionAction.REJECT,ResolutionAction.INSERT_NEW} and self.changes: raise ValueError("action cannot patch fields")
  if any(kind==BoundaryKind.UNKNOWN for kind in self.boundary_kinds.values()) and self.action==ResolutionAction.REPLACE: raise ValueError("REPLACE cannot use unknown temporal boundaries")
  return self
 def fingerprint(self): return hashlib.sha256(json.dumps(self.model_dump(mode="json"),sort_keys=True,separators=(",",":"),default=str).encode()).hexdigest()
