"""Fixed-time Batch 07 temporal diagnostic; all operations are read-only."""
from datetime import UTC, datetime
from app.models.records import Memory
from app.services.temporal.engine import TemporalEngine
from app.services.temporal.intervals import effective, relation
def d(month,year=2026): return datetime(year,month,1,tzinfo=UTC)
def m(id,value,start=None,end=None,context=None,intent=None): return Memory(id=id,entity_id="server",workspace_id="default",raw_statement=value,predicate="runtime_version",object_value=value,context_json=context or {"environment":"production"},valid_from=start,valid_until=end,additional_metadata={"change_intent":intent} if intent else {})
reference=d(12); engine=TemporalEngine(); old=m("old","Python 3.10",d(1),d(6)); current=m("current","Python 3.12",d(6),d(12)); open_=m("open","Python 3.12",d(6),None); unknown=m("unknown","Python 3.9")
for number,label,value in [(1,"inside",effective(d(1),d(6),d(2))), (2,"at_start",effective(d(1),d(6),d(1))), (3,"at_end",effective(d(1),d(6),d(6))), (4,"overlap",relation(d(1),d(6),d(5),d(12))), (5,"disjoint",relation(d(1),d(6),d(7),d(12))), (6,"adjacent",relation(d(1),d(6),d(6),d(12))), (7,"open",effective(d(6),None,reference)), (8,"unknown",effective(None,None,reference))]: print(number,label,value.value)
scenarios=[("migration",old,m("migration","Python 3.12",d(6),None,intent="MIGRATION")),("historical",current,m("historical","Python 3.10",d(1),d(6))), ("future",open_,m("future","Python 3.13",d(1,2027),None,intent="FUTURE_CHANGE")), ("no_date",open_,unknown), ("overlap",m("known","Python 3.10",d(1),d(12)),m("conflict","Python 3.12",d(2),d(5))), ("contexts",old,m("dev","Python 3.12",d(2),d(5),{"environment":"development"})), ("correction",old,m("correction","Python 3.9",d(1),d(5)))]
scenarios[-1][2].additional_metadata={"correction":True}
for number,(label,existing,incoming) in enumerate(scenarios,9):
 result=engine.assess(existing,incoming,reference); print(number,label,result.interval_relation.value,result.transition.value,result.proposal.model_dump(mode="json") if result.proposal else None,result.reason_codes)
print(16,"non_mutation",old.valid_until.isoformat())
