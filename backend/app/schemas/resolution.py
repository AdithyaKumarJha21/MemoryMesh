from __future__ import annotations
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field
from app.models.enums import ResolutionAction
class ResolutionProposal(BaseModel):
 incoming_memory_id:str; action:ResolutionAction; affected_memory_ids:list[str]=Field(default_factory=list); comparison_evidence:list[dict[str,Any]]=Field(default_factory=list); temporal_evidence:list[dict[str,Any]]=Field(default_factory=list); proposed_status_changes:dict[str,str]=Field(default_factory=dict); proposed_validity_changes:dict[str,dict[str,datetime|None]]=Field(default_factory=dict); proposed_relationships:list[dict[str,str]]=Field(default_factory=list); preconditions:list[str]=Field(default_factory=list); reason_codes:list[str]=Field(default_factory=list); explanation:str; requires_review:bool=True; policy_version:str="resolution-v1"; reference_at:datetime; warnings:list[str]=Field(default_factory=list)
