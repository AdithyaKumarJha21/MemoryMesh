from __future__ import annotations
from datetime import UTC, datetime
from app.schemas.temporal import IntervalRelation
def utc(value:datetime|None)->datetime|None:
 if value is None:return None
 if value.tzinfo is None: raise ValueError("timestamps must be timezone-aware")
 return value.astimezone(UTC)
def validate(start,end):
 start,end=utc(start),utc(end)
 if start and end and end<=start: raise ValueError("interval end must be after start")
 return start,end
def contains(start,end,point):
 start,end=validate(start,end); point=utc(point)
 if start is None or end is None:return None
 return start<=point<end
def relation(a_start,a_end,b_start,b_end):
 a_start,a_end=validate(a_start,a_end); b_start,b_end=validate(b_start,b_end)
 if None in (a_start,a_end,b_start,b_end): return IntervalRelation.UNKNOWN
 if (a_start,a_end)==(b_start,b_end): return IntervalRelation.EQUAL
 if a_end==b_start or b_end==a_start:return IntervalRelation.ADJACENT
 if a_end<b_start:return IntervalRelation.DISJOINT_BEFORE
 if b_end<a_start:return IntervalRelation.DISJOINT_AFTER
 if a_start<=b_start and a_end>=b_end:return IntervalRelation.CONTAINS
 if b_start<=a_start and b_end>=a_end:return IntervalRelation.CONTAINED_BY
 return IntervalRelation.OVERLAPPING
def effective(start,end,at):
 from app.schemas.temporal import EffectiveState
 start,end=validate(start,end); at=utc(at)
 if start is None and end is None:return EffectiveState.UNKNOWN
 if start and at<start:return EffectiveState.FUTURE
 if end and at>=end:return EffectiveState.HISTORICAL
 if start is None or end is None:return EffectiveState.UNKNOWN
 return EffectiveState.CURRENT
