from __future__ import annotations
from datetime import datetime
from enum import StrEnum
from typing import Any
from pydantic import BaseModel, Field

class IntervalRelation(StrEnum): EQUAL="EQUAL"; OVERLAPPING="OVERLAPPING"; DISJOINT_BEFORE="DISJOINT_BEFORE"; DISJOINT_AFTER="DISJOINT_AFTER"; ADJACENT="ADJACENT"; CONTAINS="CONTAINS"; CONTAINED_BY="CONTAINED_BY"; UNKNOWN="UNKNOWN"
class BoundaryKind(StrEnum): KNOWN="KNOWN"; UNBOUNDED="UNBOUNDED"; UNKNOWN="UNKNOWN"
class EffectiveState(StrEnum): CURRENT="CURRENT"; HISTORICAL="HISTORICAL"; FUTURE="FUTURE"; UNKNOWN="UNKNOWN"
class TransitionType(StrEnum): NO_TRANSITION="NO_TRANSITION"; POSSIBLE_SUCCESSION="POSSIBLE_SUCCESSION"; EXPLICIT_SUCCESSION="EXPLICIT_SUCCESSION"; HISTORICAL_ADDITION="HISTORICAL_ADDITION"; FUTURE_CHANGE="FUTURE_CHANGE"; CORRECTION_CANDIDATE="CORRECTION_CANDIDATE"; OVERLAPPING_CONFLICT="OVERLAPPING_CONFLICT"; INSUFFICIENT_INFORMATION="INSUFFICIENT_INFORMATION"
class TransitionProposal(BaseModel):
    existing_memory_id:str; incoming_memory_id:str; effective_boundary:datetime|None=None; proposed_existing_valid_until:datetime|None=None; proposed_incoming_valid_from:datetime|None=None; transition:TransitionType; evidence:dict[str,Any]=Field(default_factory=dict); preconditions:list[str]=Field(default_factory=list); requires_review:bool=True; reason_codes:list[str]=Field(default_factory=list)
class TemporalAssessment(BaseModel):
    existing_memory_id:str|None=None; incoming_memory_id:str|None=None; reference_at:datetime; existing_interval:tuple[datetime|None,datetime|None]|None=None; incoming_interval:tuple[datetime|None,datetime|None]|None=None; interval_relation:IntervalRelation; existing_state:EffectiveState; incoming_state:EffectiveState; change_intent:str|None=None; transition:TransitionType; proposal:TransitionProposal|None=None; evidence:dict[str,Any]=Field(default_factory=dict); reason_codes:list[str]=Field(default_factory=list); explanation:str; uncertainties:list[str]=Field(default_factory=list); requires_review:bool=False; policy_version:str="temporal-v1"
class TimelineResult(BaseModel):
    memory_ids:list[str]; intervals:list[tuple[datetime|None,datetime|None]]; overlaps:list[tuple[str,str]]=Field(default_factory=list); adjacent:list[tuple[str,str]]=Field(default_factory=list); gaps:list[tuple[datetime,datetime]]=Field(default_factory=list); unknown_memory_ids:list[str]=Field(default_factory=list); warnings:list[str]=Field(default_factory=list)
