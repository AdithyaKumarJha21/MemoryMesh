from __future__ import annotations
from datetime import datetime
from app.models.enums import ResolutionAction
from app.models.records import Memory
from app.schemas.contradiction import ComparisonClassification as C
from app.schemas.resolution import ResolutionProposal
from app.schemas.temporal import TransitionType
class ResolutionPlanner:
 def plan(self,incoming:Memory,candidates:list[Memory],comparisons:list,assessments:list,reference_at:datetime,source_verified:bool=False,candidates_complete:bool=True,authorizations:list|None=None)->ResolutionProposal:
  warnings=[]; reasons=[]; affected=[]; action=ResolutionAction.INSERT_NEW; review=True; status={}; validity={}; relationships=[]
  authorizations=authorizations or []
  def auth(action,target=None): return next((a for a in authorizations if a.incoming_memory_id==incoming.id and a.authorized_action==action and a.trusted() and (target is None or a.target_memory_id==target) and (not a.scope or a.scope.get("workspace_id")==incoming.workspace_id)),None)
  if not candidates:
   if auth(ResolutionAction.INSERT_NEW): action=ResolutionAction.INSERT_NEW; reasons=["TRUSTED_ACCEPTANCE"]
   else: action=ResolutionAction.DEFER_FOR_REVIEW; reasons=["MISSING_TRUSTED_ACCEPTANCE"]
  elif not candidates_complete: action=ResolutionAction.DEFER_FOR_REVIEW; reasons=["INCOMPLETE_CANDIDATES"];warnings=["candidate analysis truncated"]
  else:
   classes={x.classification for x in comparisons}; affected=[x.compared_memory_id for x in comparisons if x.compared_memory_id]
   target=affected[0] if affected else None
   if auth(ResolutionAction.REJECT): action=ResolutionAction.REJECT; reasons=["TRUSTED_REJECTION"];status={incoming.id:"REJECTED"}
   elif auth(ResolutionAction.MODIFY,target): action=ResolutionAction.MODIFY; reasons=["TRUSTED_REFINEMENT"];status={target:"PENDING_REFINEMENT"};relationships=[{"source":incoming.id,"target":target,"type":"REFINES"}]
   elif C.EQUIVALENT in classes: action=ResolutionAction.MERGE_DUPLICATE; reasons=["EQUIVALENT_APPLICABILITY"]
   elif any(x.transition==TransitionType.EXPLICIT_SUCCESSION and x.proposal for x in assessments) and source_verified:
    item=next(x for x in assessments if x.transition==TransitionType.EXPLICIT_SUCCESSION and x.proposal); affected=[item.existing_memory_id]; action=ResolutionAction.REPLACE; reasons=["VERIFIED_EXPLICIT_SUCCESSION"]; status={item.existing_memory_id:"SUPERSEDED",incoming.id:"ACTIVE"}; validity={item.existing_memory_id:{"valid_until":item.proposal.proposed_existing_valid_until},incoming.id:{"valid_from":item.proposal.proposed_incoming_valid_from}};relationships=[{"source":incoming.id,"target":item.existing_memory_id,"type":"SUPERSEDES"}]
   elif C.CONTRADICTION in classes or C.POTENTIAL_CONFLICT in classes: action=ResolutionAction.DEFER_FOR_REVIEW; reasons=["UNRESOLVED_CONFLICT"]
   elif C.CONTEXT_COMPATIBLE in classes or C.TEMPORALLY_COMPATIBLE in classes or C.MULTI_VALUE_COMPATIBLE in classes:
    if auth(ResolutionAction.COEXIST): action=ResolutionAction.COEXIST; reasons=["TRUSTED_COMPATIBLE_SCOPE"]
    else: action=ResolutionAction.DEFER_FOR_REVIEW; reasons=["MISSING_TRUSTED_ACCEPTANCE"]
   else: action=ResolutionAction.DEFER_FOR_REVIEW; reasons=["INSUFFICIENT_EVIDENCE"]
  return ResolutionProposal(incoming_memory_id=incoming.id,action=action,affected_memory_ids=affected,comparison_evidence=[x.model_dump(mode="json") for x in comparisons],temporal_evidence=[x.model_dump(mode="json") for x in assessments],proposed_status_changes=status,proposed_validity_changes=validity,proposed_relationships=relationships,preconditions=["execute only in Batch 08B after review"],reason_codes=reasons,explanation=f"Proposed {action.value}; no mutation was applied.",requires_review=review,reference_at=reference_at,warnings=warnings)
