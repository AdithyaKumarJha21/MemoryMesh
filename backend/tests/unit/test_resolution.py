from datetime import UTC, datetime
from app.models.enums import ResolutionAction
from app.models.records import Memory
from app.schemas.contradiction import ComparisonClassification as C, ComparisonResult, PropertySemantics as P, Relationship as R
from app.services.resolution.planner import ResolutionPlanner
from app.schemas.resolution import EvidenceKind, TrustedAuthorization
def memory(id,value): return Memory(id=id,entity_id="server",workspace_id="default",raw_statement=value,predicate="runtime_version",object_value=value,context_json={"environment":"production"})
def comparison(kind,id="old"):
 return ComparisonResult(incoming_memory_id="new",compared_memory_id=id,classification=kind,entity_compatibility=R.MATCH,predicate_compatibility=R.MATCH,value_compatibility=R.DIFFERENT,context_relationship=R.MATCH,temporal_relationship=R.COMPATIBLE,property_semantics=P.SINGLE_VALUED,explanation="test")
def test_resolution_paths_are_non_mutating():
 now=datetime(2026,1,1,tzinfo=UTC); incoming=memory("new","Python 3.12"); old=memory("old","Python 3.10"); planner=ResolutionPlanner()
 acceptance=TrustedAuthorization(incoming_memory_id="new",authorized_action=ResolutionAction.INSERT_NEW,kind=EvidenceKind.TRUSTED_REVIEW,trusted_actor="reviewer",reason="approved")
 assert planner.plan(incoming,[],[],[],now,authorizations=[acceptance]).action==ResolutionAction.INSERT_NEW
 assert planner.plan(incoming,[old],[comparison(C.EQUIVALENT)],[],now).action==ResolutionAction.MERGE_DUPLICATE
 coexist=TrustedAuthorization(incoming_memory_id="new",authorized_action=ResolutionAction.COEXIST,kind=EvidenceKind.VERIFIED_EVIDENCE,trusted_actor="reviewer",reason="compatible")
 assert planner.plan(incoming,[old],[comparison(C.CONTEXT_COMPATIBLE)],[],now,authorizations=[coexist]).action==ResolutionAction.COEXIST
 assert planner.plan(incoming,[old],[comparison(C.CONTRADICTION)],[],now).action==ResolutionAction.DEFER_FOR_REVIEW
 assert old.status is None and old.valid_until is None
def test_incomplete_candidates_defer():
 proposal=ResolutionPlanner().plan(memory("new","Python 3.12"),[memory("old","Python 3.10")],[],[],datetime(2026,1,1,tzinfo=UTC),candidates_complete=False)
 assert proposal.action==ResolutionAction.DEFER_FOR_REVIEW and proposal.warnings
def test_authorized_modify_and_reject_are_reachable():
 now=datetime(2026,1,1,tzinfo=UTC); incoming=memory("new","Python 3.12"); old=memory("old","Python 3.10"); planner=ResolutionPlanner(); conflict=[comparison(C.CONTRADICTION)]
 modify=TrustedAuthorization(incoming_memory_id="new",target_memory_id="old",authorized_action=ResolutionAction.MODIFY,kind=EvidenceKind.REFINEMENT,trusted_actor="review",reason="scoped refinement")
 reject=TrustedAuthorization(incoming_memory_id="new",authorized_action=ResolutionAction.REJECT,kind=EvidenceKind.REJECTION,trusted_actor="review",reason="verified invalid")
 assert planner.plan(incoming,[old],conflict,[],now,authorizations=[modify]).action==ResolutionAction.MODIFY
 assert planner.plan(incoming,[old],conflict,[],now,authorizations=[reject]).action==ResolutionAction.REJECT
 assert planner.plan(incoming,[old],conflict,[],now).action==ResolutionAction.DEFER_FOR_REVIEW
