from datetime import UTC, datetime
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.base import Base
from app.models.enums import MemoryStatus
from app.models.records import Entity, Memory
from app.schemas.temporal import EffectiveState, IntervalRelation, TransitionType
from app.services.temporal.engine import TemporalEngine
from app.services.temporal.intervals import contains, effective, relation, validate

def dt(month): return datetime(2026,month,1,tzinfo=UTC)
def mem(id,value,start=None,end=None,context=None,intent=None): return Memory(id=id,entity_id="server",workspace_id="default",raw_statement=value,predicate="runtime_version",object_value=value,context_json=context or {"environment":"production"},valid_from=start,valid_until=end,additional_metadata={"change_intent":intent} if intent else {})
def test_half_open_interval_utilities():
 assert contains(dt(1),dt(6),dt(1)) is True and contains(dt(1),dt(6),dt(6)) is False
 assert relation(dt(1),dt(6),dt(6),dt(12))==IntervalRelation.ADJACENT
 assert relation(dt(1),dt(6),dt(5),dt(12))==IntervalRelation.OVERLAPPING
 assert relation(dt(1),dt(6),dt(7),dt(12))==IntervalRelation.DISJOINT_BEFORE
 assert relation(dt(1),dt(12),dt(2),dt(6))==IntervalRelation.CONTAINS
 assert relation(None,dt(6),dt(2),dt(5))==IntervalRelation.UNKNOWN
 with pytest.raises(ValueError): validate(dt(6),dt(1))
def test_effective_states_are_not_lifecycle_status():
 assert effective(dt(1),dt(6),dt(2))==EffectiveState.CURRENT
 assert effective(dt(1),dt(6),dt(6))==EffectiveState.HISTORICAL
 assert effective(dt(6),None,dt(1))==EffectiveState.FUTURE
 assert effective(None,None,dt(1))==EffectiveState.UNKNOWN
def test_transition_assessments_are_non_mutating():
 old=mem("old","Python 3.10",dt(1),None); migrated=mem("new","Python 3.12",dt(6),None,intent="MIGRATION")
 assessment=TemporalEngine().assess(old,migrated,dt(12)); assert assessment.transition==TransitionType.EXPLICIT_SUCCESSION and assessment.proposal.proposed_existing_valid_until==dt(6) and old.valid_until is None
 assert TemporalEngine().assess(old,mem("future","Python 3.13",datetime(2027,1,1,tzinfo=UTC),None,intent="FUTURE_CHANGE"),dt(12)).transition==TransitionType.FUTURE_CHANGE
 known=mem("known","Python 3.10",dt(1),dt(12))
 assert TemporalEngine().assess(known,mem("overlap","Python 3.12",dt(2),dt(5)),dt(3)).transition==TransitionType.OVERLAPPING_CONFLICT
 assert TemporalEngine().assess(old,mem("dev","Python 3.12",dt(2),dt(5),{"environment":"development"}),dt(3)).transition==TransitionType.NO_TRANSITION
def test_timeline_and_as_of_filtering(tmp_path):
 engine=create_engine(f"sqlite:///{(tmp_path/'time.db').as_posix()}");Base.metadata.create_all(engine)
 with Session(engine) as s:
  e=Entity(id="server",canonical_name="Server",normalized_name="server",entity_type="system");s.add(e);s.add_all([mem("a","Python 3.10",dt(1),dt(6)),mem("b","Python 3.12",dt(6),dt(12)),mem("u","Python 3.9")]);s.commit()
  timeline=TemporalEngine().timeline(s,"default","server","runtime_version",{"environment":"production"});assert timeline.adjacent and timeline.unknown_memory_ids==["u"]
  current,review,unknown=TemporalEngine().candidates_at(s,dt(2),entity_id="server",predicate="runtime_version",context={"environment":"production"});assert [m.id for m in current]==["a"] and [m.id for m in unknown]==["u"]
