from __future__ import annotations
from datetime import datetime
from sqlalchemy import select
from app.models.enums import MemoryStatus
from app.models.records import Conflict, Memory
from app.schemas.temporal import BoundaryKind, EffectiveState, IntervalRelation, TemporalAssessment, TimelineResult, TransitionProposal, TransitionType
from app.services.contradiction.engine import PropertyRegistry
from app.services.temporal.intervals import effective, relation

class TemporalEngine:
 def __init__(self, properties=None): self.properties=properties or PropertyRegistry()
 def assess(self, existing:Memory, incoming:Memory, reference_at:datetime)->TemporalAssessment:
  def boundary(memory, field):
   value=memory.valid_from if field=="valid_from_boundary" else memory.valid_until
   raw=(memory.additional_metadata or {}).get(field)
   try:
    kind=BoundaryKind(raw)
    if (value is not None)==(kind==BoundaryKind.KNOWN): return kind
   except (TypeError, ValueError): pass
   return BoundaryKind.UNKNOWN
  existing_from,existing_until=boundary(existing,"valid_from_boundary"),boundary(existing,"valid_until_boundary")
  incoming_from,incoming_until=boundary(incoming,"valid_from_boundary"),boundary(incoming,"valid_until_boundary")
  rel=relation(existing.valid_from,existing.valid_until,incoming.valid_from,incoming.valid_until,existing_from,existing_until,incoming_from,incoming_until); es,is_=effective(existing.valid_from,existing.valid_until,reference_at,existing_from,existing_until),effective(incoming.valid_from,incoming.valid_until,reference_at,incoming_from,incoming_until)
  same=existing.entity_id==incoming.entity_id and self.properties.key(existing)==self.properties.key(incoming) and existing.context_json==incoming.context_json
  intent=incoming.additional_metadata.get("change_intent") if incoming.additional_metadata else None; transition=TransitionType.NO_TRANSITION; proposal=None; reasons=[]; review=False
  if not same: transition=TransitionType.NO_TRANSITION; reasons=["DIFFERENT_SCOPE"]
  elif intent in {"MIGRATION","UPGRADE"} and incoming.valid_from:
   transition=TransitionType.EXPLICIT_SUCCESSION; reasons=["EXPLICIT_CHANGE_DATE"]; proposal=TransitionProposal(existing_memory_id=existing.id,incoming_memory_id=incoming.id,effective_boundary=incoming.valid_from,proposed_existing_valid_until=incoming.valid_from,proposed_incoming_valid_from=incoming.valid_from,transition=transition,evidence={"change_intent":intent},preconditions=["verify source and compatible scope"],reason_codes=reasons)
  elif intent=="FUTURE_CHANGE" or is_==EffectiveState.FUTURE: transition=TransitionType.FUTURE_CHANGE; reasons=["FUTURE_EFFECTIVE"]
  elif incoming.additional_metadata.get("correction") if incoming.additional_metadata else False: transition=TransitionType.CORRECTION_CANDIDATE; reasons=["EXPLICIT_CORRECTION"]; review=True
  elif rel in {IntervalRelation.OVERLAPPING,IntervalRelation.EQUAL,IntervalRelation.CONTAINS,IntervalRelation.CONTAINED_BY} and existing.object_value!=incoming.object_value and self.properties.semantics(existing.predicate).value=="SINGLE_VALUED": transition=TransitionType.OVERLAPPING_CONFLICT; reasons=["OVERLAPPING_SINGLE_VALUE"]; review=True
  elif incoming.valid_until and incoming.valid_until<=reference_at: transition=TransitionType.HISTORICAL_ADDITION; reasons=["HISTORICAL_INTERVAL"]
  elif rel==IntervalRelation.UNKNOWN: transition=TransitionType.INSUFFICIENT_INFORMATION; reasons=["UNKNOWN_VALIDITY"]; review=True
  return TemporalAssessment(existing_memory_id=existing.id,incoming_memory_id=incoming.id,reference_at=reference_at,existing_interval=(existing.valid_from,existing.valid_until),incoming_interval=(incoming.valid_from,incoming.valid_until),interval_relation=rel,existing_state=es,incoming_state=is_,change_intent=intent,transition=transition,proposal=proposal,evidence={"same_scope":same},reason_codes=reasons,explanation=f"Temporal relation is {rel.value}; proposed transition is {transition.value}.",requires_review=review)
 def timeline(self, session, workspace_id, entity_id, predicate, context=None)->TimelineResult:
  items=list(session.scalars(select(Memory).where(Memory.workspace_id==workspace_id,Memory.entity_id==entity_id,Memory.predicate==predicate).order_by(Memory.valid_from,Memory.id)))
  if context is not None:items=[m for m in items if m.context_json==context]
  known=[m for m in items if m.valid_from and m.valid_until]; unknown=[m.id for m in items if not(m.valid_from and m.valid_until)]; overlaps=[]; adjacent=[];gaps=[]
  for a,b in zip(known,known[1:]):
   r=relation(a.valid_from,a.valid_until,b.valid_from,b.valid_until)
   if r in {IntervalRelation.OVERLAPPING,IntervalRelation.CONTAINS,IntervalRelation.CONTAINED_BY}:overlaps.append((a.id,b.id))
   elif r==IntervalRelation.ADJACENT:adjacent.append((a.id,b.id))
   elif a.valid_until<b.valid_from:gaps.append((a.valid_until,b.valid_from))
  return TimelineResult(memory_ids=[m.id for m in items],intervals=[(m.valid_from,m.valid_until) for m in items],overlaps=overlaps,adjacent=adjacent,gaps=gaps,unknown_memory_ids=unknown,warnings=["unknown validity is not inferred"] if unknown else [])
 def candidates_at(self, session, at, workspace_id="default", entity_id=None, predicate=None, context=None):
  query=select(Memory).where(Memory.workspace_id==workspace_id,Memory.status!=MemoryStatus.REJECTED)
  if entity_id:query=query.where(Memory.entity_id==entity_id)
  if predicate:query=query.where(Memory.predicate==predicate)
  items=list(session.scalars(query.order_by(Memory.valid_from,Memory.id))); matching=[]; review=[]; unknown=[]
  for item in items:
   if context is not None and item.context_json!=context:continue
   state=effective(item.valid_from,item.valid_until,at)
   if state==EffectiveState.CURRENT:matching.append(item)
   elif state==EffectiveState.UNKNOWN:unknown.append(item);review.append(item)
  return matching,review,unknown
