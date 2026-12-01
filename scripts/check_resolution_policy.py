"""Twenty asserted production-planner validation fixtures; no writes occur."""
from datetime import UTC, datetime
from app.models.enums import ResolutionAction as A
from app.models.records import Memory
from app.schemas.contradiction import ComparisonClassification as C, ComparisonResult, PropertySemantics as P, Relationship as R
from app.schemas.resolution import EvidenceKind as K, TrustedAuthorization
from app.schemas.temporal import EffectiveState as E, IntervalRelation as I, TemporalAssessment, TransitionProposal, TransitionType as T
from app.services.resolution.planner import ResolutionPlanner
NOW=datetime(2026,12,1,tzinfo=UTC); planner=ResolutionPlanner()
def m(i="new",v="Python 3.12"): return Memory(id=i,entity_id="server",workspace_id="default",raw_statement=v,predicate="runtime_version",object_value=v,context_json={"environment":"production"})
def c(kind,target="old",reason=None): return ComparisonResult(incoming_memory_id="new",compared_memory_id=target,classification=kind,entity_compatibility=R.MATCH,predicate_compatibility=R.MATCH,value_compatibility=R.DIFFERENT,context_relationship=R.MATCH,temporal_relationship=R.COMPATIBLE,property_semantics=P.SINGLE_VALUED,explanation="fixture",reason_codes=[reason] if reason else [])
def a(action,target=None,kind=K.TRUSTED_REVIEW): return TrustedAuthorization(incoming_memory_id="new",target_memory_id=target,authorized_action=action,kind=kind,trusted_actor="SYNTHETIC_TEST_FIXTURE",reason="synthetic authorization",scope={"workspace_id":"default"})
def succ():
 p=TransitionProposal(existing_memory_id="old",incoming_memory_id="new",effective_boundary=datetime(2026,6,1,tzinfo=UTC),proposed_existing_valid_until=datetime(2026,6,1,tzinfo=UTC),proposed_incoming_valid_from=datetime(2026,6,1,tzinfo=UTC),transition=T.EXPLICIT_SUCCESSION)
 return TemporalAssessment(existing_memory_id="old",incoming_memory_id="new",reference_at=NOW,interval_relation=I.ADJACENT,existing_state=E.HISTORICAL,incoming_state=E.CURRENT,transition=T.EXPLICIT_SUCCESSION,proposal=p,explanation="fixture")
old=m("old","Python 3.10"); new=m()
cases=[
("supported first",A.INSERT_NEW,[],[],[],[a(A.INSERT_NEW)],True),("verified migration",A.REPLACE,[old],[c(C.CONTRADICTION)],[succ()],[],True),("context refinement",A.MODIFY,[old],[c(C.CONTRADICTION)],[],[a(A.MODIFY,"old",K.REFINEMENT)],True),("metadata correction",A.MODIFY,[old],[c(C.CONTRADICTION)],[],[a(A.MODIFY,"old",K.CORRECTION)],True),("environment separation",A.COEXIST,[old],[c(C.CONTEXT_COMPATIBLE)],[],[a(A.COEXIST)],True),("multi valued",A.COEXIST,[old],[c(C.MULTI_VALUE_COMPATIBLE)],[],[a(A.COEXIST)],True),("historical periods",A.COEXIST,[old],[c(C.TEMPORALLY_COMPATIBLE)],[],[a(A.COEXIST)],True),("invalid claim",A.REJECT,[old],[c(C.CONTRADICTION)],[],[a(A.REJECT,kind=K.REJECTION)],True),("equivalent",A.MERGE_DUPLICATE,[old],[c(C.EQUIVALENT)],[],[],True),("unsupported conflict",A.DEFER_FOR_REVIEW,[old],[c(C.CONTRADICTION)],[],[],True),("unknown migration",A.DEFER_FOR_REVIEW,[old],[],[],[],True),("late historical",A.COEXIST,[old],[c(C.TEMPORALLY_COMPATIBLE)],[],[a(A.COEXIST)],True),("future change",A.DEFER_FOR_REVIEW,[old],[c(C.TEMPORALLY_COMPATIBLE)],[],[],True),("ambiguous context",A.DEFER_FOR_REVIEW,[old],[c(C.POTENTIAL_CONFLICT)],[],[],True),("incomplete candidates",A.DEFER_FOR_REVIEW,[old],[],[],[],False),("mixed candidates",A.DEFER_FOR_REVIEW,[old,m("other")],[c(C.CONTEXT_COMPATIBLE),c(C.CONTRADICTION,"other")],[],[a(A.COEXIST)],True),("invalid boundary",A.DEFER_FOR_REVIEW,[old],[c(C.CONTRADICTION)],[],[],True),("model unavailable",A.DEFER_FOR_REVIEW,[old],[c(C.CONTRADICTION,reason="NLI_UNAVAILABLE")],[],[],True),("unverified contradiction",A.DEFER_FOR_REVIEW,[old],[c(C.CONTRADICTION)],[],[],True),("unsupported first",A.DEFER_FOR_REVIEW,[],[],[],[],True)]
passed=0
for number,(name,expected,candidates,comparisons,assessments,auth,complete) in enumerate(cases,1):
 r=planner.plan(new,candidates,comparisons,assessments,NOW,source_verified=number==2,candidates_complete=complete,authorizations=auth); ok=r.action==expected
 ok=ok and (expected!=A.REPLACE or bool(r.proposed_validity_changes)) and (expected!=A.REJECT or r.proposed_status_changes.get("new")=="REJECTED") and (expected!=A.MODIFY or bool(r.proposed_relationships));passed+=ok
 print({"id":number,"expected":expected.value,"actual":r.action.value,"changes":{"status":r.proposed_status_changes,"validity":r.proposed_validity_changes,"relationships":r.proposed_relationships},"reasons":r.reason_codes,"result":"PASS" if ok else "FAIL"})
print({"total_scenarios_executed":20,"passed":passed,"failed":20-passed})
