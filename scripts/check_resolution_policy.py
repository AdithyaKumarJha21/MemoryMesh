"""Exercise production non-mutating resolution planner with trusted fixtures."""
from datetime import UTC, datetime
from app.models.enums import ResolutionAction
from app.models.records import Memory
from app.schemas.contradiction import ComparisonClassification as C, ComparisonResult, PropertySemantics as P, Relationship as R
from app.schemas.resolution import EvidenceKind, TrustedAuthorization
from app.services.resolution.planner import ResolutionPlanner
def memory(i,v): return Memory(id=i,entity_id="server",workspace_id="default",raw_statement=v,predicate="runtime_version",object_value=v,context_json={"environment":"production"})
def compare(k): return ComparisonResult(incoming_memory_id="new",compared_memory_id="old",classification=k,entity_compatibility=R.MATCH,predicate_compatibility=R.MATCH,value_compatibility=R.DIFFERENT,context_relationship=R.MATCH,temporal_relationship=R.COMPATIBLE,property_semantics=P.SINGLE_VALUED,explanation="diagnostic")
now=datetime(2026,12,1,tzinfo=UTC); planner=ResolutionPlanner(); incoming=memory("new","Python 3.12"); old=memory("old","Python 3.10")
accepted=TrustedAuthorization(incoming_memory_id="new",authorized_action=ResolutionAction.INSERT_NEW,kind=EvidenceKind.TRUSTED_REVIEW,trusted_actor="fixture-review",reason="accepted")
modify=TrustedAuthorization(incoming_memory_id="new",target_memory_id="old",authorized_action=ResolutionAction.MODIFY,kind=EvidenceKind.REFINEMENT,trusted_actor="fixture-review",reason="refinement")
reject=TrustedAuthorization(incoming_memory_id="new",authorized_action=ResolutionAction.REJECT,kind=EvidenceKind.REJECTION,trusted_actor="fixture-review",reason="invalid")
cases=[("supported-first",[],[],[accepted]),("unverified-first",[],[],[]),("modify",[old],[compare(C.CONTRADICTION)],[modify]),("reject",[old],[compare(C.CONTRADICTION)],[reject]),("coexist",[old],[compare(C.CONTEXT_COMPATIBLE)],[]),("merge",[old],[compare(C.EQUIVALENT)],[]),("defer",[old],[compare(C.CONTRADICTION)],[]),("incomplete",[old],[],[])]
for name,candidates,comparisons,auth in cases:
 result=planner.plan(incoming,candidates,comparisons,[],now,candidates_complete=name!="incomplete",authorizations=auth)
 print({"case":name,"action":result.action.value,"reasons":result.reason_codes,"status_changes":result.proposed_status_changes,"mutated":False})
