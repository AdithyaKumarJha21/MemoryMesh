from datetime import UTC, datetime
import pytest
from app.models.records import Memory
from app.schemas.temporal import BoundaryKind as B, EffectiveState as E, IntervalRelation as I
from app.services.contradiction.engine import _temporal
from app.services.temporal.intervals import contains,effective,relation,validate_boundary
def d(month): return datetime(2026,month,1,tzinfo=UTC)
def mem(i,start,end,meta): return Memory(id=i,entity_id="e",workspace_id="default",raw_statement=i,predicate="runtime_version",object_value="Python 3.10",context_json={},valid_from=start,valid_until=end,additional_metadata=meta)
def test_known_unbounded_and_unknown_are_distinct():
 assert effective(d(1),None,d(2),B.KNOWN,B.UNBOUNDED)==E.CURRENT
 assert contains(d(1),None,d(2),B.KNOWN,B.UNBOUNDED) is True
 assert effective(d(1),None,d(2),B.KNOWN,B.UNKNOWN)==E.UNKNOWN
 assert contains(d(1),None,d(2),B.KNOWN,B.UNKNOWN) is None
def test_half_open_and_interval_relations():
 assert contains(d(1),d(6),d(1)) is True and contains(d(1),d(6),d(6)) is False
 assert relation(d(1),d(6),d(6),d(12))==I.ADJACENT
 assert relation(d(1),d(6),d(5),d(12))==I.OVERLAPPING
 assert relation(d(1),d(6),d(7),d(12))==I.DISJOINT_BEFORE
 assert relation(None,None,d(1),d(2),B.UNKNOWN,B.UNKNOWN)==I.UNKNOWN
def test_contradiction_uses_shared_boundary_semantics():
 unbounded=mem("a",d(1),None,{"valid_from_boundary":"KNOWN","valid_until_boundary":"UNBOUNDED"}); later=mem("b",d(6),d(12),{"valid_from_boundary":"KNOWN","valid_until_boundary":"KNOWN"}); unknown=mem("c",d(1),None,{"valid_from_boundary":"KNOWN","valid_until_boundary":"UNKNOWN"})
 assert _temporal(unbounded,later).value=="COMPATIBLE"
 assert _temporal(unknown,later).value=="UNKNOWN"
def test_inconsistent_boundary_metadata_is_rejected():
 with pytest.raises(ValueError): validate_boundary(None,B.KNOWN)
