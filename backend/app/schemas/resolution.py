from __future__ import annotations
from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field
from app.models.enums import ResolutionAction
from enum import StrEnum
class EvidenceKind(StrEnum): UNVERIFIED_ASSERTION="UNVERIFIED_ASSERTION"; VERIFIED_EVIDENCE="VERIFIED_EVIDENCE"; TRUSTED_REVIEW="TRUSTED_REVIEW"; REFINEMENT="REFINEMENT"; CORRECTION="CORRECTION"; REJECTION="REJECTION"; INSUFFICIENT="INSUFFICIENT"
class TrustedAuthorization(BaseModel):
    incoming_memory_id:str; target_memory_id:str|None=None; evidence_ids:list[str]=Field(default_factory=list); authorized_action:ResolutionAction|None=None; kind:EvidenceKind=EvidenceKind.INSUFFICIENT; reason:str; trusted_actor:str|None=None; scope:dict[str,str]=Field(default_factory=dict)
    def trusted(self)->bool: return self.kind in {EvidenceKind.VERIFIED_EVIDENCE,EvidenceKind.TRUSTED_REVIEW,EvidenceKind.REFINEMENT,EvidenceKind.CORRECTION,EvidenceKind.REJECTION} and bool(self.trusted_actor)
class ResolutionProposal(BaseModel):
 incoming_memory_id:str; action:ResolutionAction; affected_memory_ids:list[str]=Field(default_factory=list); comparison_evidence:list[dict[str,Any]]=Field(default_factory=list); temporal_evidence:list[dict[str,Any]]=Field(default_factory=list); proposed_status_changes:dict[str,str]=Field(default_factory=dict); proposed_validity_changes:dict[str,dict[str,datetime|None]]=Field(default_factory=dict); proposed_relationships:list[dict[str,str]]=Field(default_factory=list); preconditions:list[str]=Field(default_factory=list); reason_codes:list[str]=Field(default_factory=list); explanation:str; requires_review:bool=True; policy_version:str="resolution-v1"; reference_at:datetime; warnings:list[str]=Field(default_factory=list)
