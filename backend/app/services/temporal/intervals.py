from __future__ import annotations
from datetime import UTC, datetime
from app.schemas.temporal import BoundaryKind, IntervalRelation
def utc(value:datetime|None)->datetime|None:
 if value is None:return None
 if value.tzinfo is None: raise ValueError("timestamps must be timezone-aware")
 return value.astimezone(UTC)
def validate(start,end):
 start,end=utc(start),utc(end)
 if start and end and end<=start: raise ValueError("interval end must be after start")
 return start,end
def validate_boundary(value, kind):
 kind=BoundaryKind(kind)
 if value is not None and kind != BoundaryKind.KNOWN: raise ValueError("timestamp requires KNOWN boundary")
 if value is None and kind == BoundaryKind.KNOWN: raise ValueError("KNOWN boundary requires timestamp")
 return kind
def contains(start,end,point,start_kind=BoundaryKind.KNOWN,end_kind=BoundaryKind.KNOWN):
 start,end=validate(start,end); point=utc(point)
 if start is None and start_kind != BoundaryKind.UNBOUNDED:return None
 if end is None and end_kind != BoundaryKind.UNBOUNDED:return None
 return (start is None or start<=point) and (end is None or point<end)
def relation(a_start,a_end,b_start,b_end,a_start_kind=BoundaryKind.KNOWN,a_end_kind=BoundaryKind.KNOWN,b_start_kind=BoundaryKind.KNOWN,b_end_kind=BoundaryKind.KNOWN):
 a_start,a_end=validate(a_start,a_end); b_start,b_end=validate(b_start,b_end)
 if (a_start is None and a_start_kind != BoundaryKind.UNBOUNDED) or (a_end is None and a_end_kind != BoundaryKind.UNBOUNDED) or (b_start is None and b_start_kind != BoundaryKind.UNBOUNDED) or (b_end is None and b_end_kind != BoundaryKind.UNBOUNDED): return IntervalRelation.UNKNOWN
 if a_end is not None and b_start is not None:
  if a_end==b_start:return IntervalRelation.ADJACENT
  if a_end<b_start:return IntervalRelation.DISJOINT_BEFORE
 if b_end is not None and a_start is not None:
  if b_end==a_start:return IntervalRelation.ADJACENT
  if b_end<a_start:return IntervalRelation.DISJOINT_AFTER
 if a_start is None or a_end is None or b_start is None or b_end is None: return IntervalRelation.OVERLAPPING
 if (a_start,a_end)==(b_start,b_end): return IntervalRelation.EQUAL
 if a_end==b_start or b_end==a_start:return IntervalRelation.ADJACENT
 if a_end<b_start:return IntervalRelation.DISJOINT_BEFORE
 if b_end<a_start:return IntervalRelation.DISJOINT_AFTER
 if a_start<=b_start and a_end>=b_end:return IntervalRelation.CONTAINS
 if b_start<=a_start and b_end>=a_end:return IntervalRelation.CONTAINED_BY
 return IntervalRelation.OVERLAPPING
def effective(start,end,at,start_kind=BoundaryKind.KNOWN,end_kind=BoundaryKind.KNOWN):
 from app.schemas.temporal import EffectiveState
 start,end=validate(start,end); at=utc(at)
 if start and at<start:return EffectiveState.FUTURE
 if end and at>=end:return EffectiveState.HISTORICAL
 if start is None and start_kind != BoundaryKind.UNBOUNDED:return EffectiveState.UNKNOWN
 if end is None and end_kind != BoundaryKind.UNBOUNDED:return EffectiveState.UNKNOWN
 if start is None or end is None:return EffectiveState.CURRENT
 return EffectiveState.CURRENT
