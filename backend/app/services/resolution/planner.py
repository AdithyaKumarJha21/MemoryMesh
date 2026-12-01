from __future__ import annotations
from datetime import datetime
from app.models.enums import ResolutionAction
from app.models.records import Memory
from app.schemas.contradiction import ComparisonClassification as C
from app.schemas.resolution import ResolutionProposal
from app.schemas.temporal import TransitionType
class ResolutionPlanner:
 def plan(self,incoming:Memory,candidates:list[Memory],comparisons:list,assessments:list,reference_at:datetime,source_verified:bool=False,candidates_complete:bool=True)->ResolutionProposal:
  warnings=[]; reasons=[]; affected=[]; action=ResolutionAction.INSERT_NEW; review=True; status={}; validity={}; relationships=[]
  if not candidates: reasons=["NO_RELEVANT_CANDIDATES"]
  elif not candidates_complete: action=ResolutionAction.DEFER_FOR_REVIEW; reasons=["INCOMPLETE_CANDIDATES"];warnings=["candidate analysis truncated"]
  else:
   classes={x.classification for x in comparisons}; affected=[x.compared_memory_id for x in comparisons if x.compared_memory_id]
   if C.EQUIVALENT in classes: action=ResolutionAction.MERGE_DUPLICATE; reasons=["EQUIVALENT_APPLICABILITY"]
   elif any(x.transition==TransitionType.EXPLICIT_SUCCESSION and x.proposal for x in assessments) and source_verified:
    item=next(x for x in assessments if x.transition==TransitionType.EXPLICIT_SUCCESSION and x.proposal); action=ResolutionAction.REPLACE; reasons=["VERIFIED_EXPLICIT_SUCCESSION"]; status={item.existing_memory_id:"SUPERSEDED",incoming.id:"ACTIVE"}; validity={item.existing_memory_id:{"valid_until":item.proposal.proposed_existing_valid_until},incoming.id:{"valid_from":item.proposal.proposed_incoming_valid_from}};relationships=[{"source":incoming.id,"target":item.existing_memory_id,"type":"SUPERSEDES"}]
   elif C.CONTEXT_COMPATIBLE in classes or C.TEMPORALLY_COMPATIBLE in classes or C.MULTI_VALUE_COMPATIBLE in classes: action=ResolutionAction.COEXIST; reasons=["COMPATIBLE_SCOPE"]
   elif C.CONTRADICTION in classes or C.POTENTIAL_CONFLICT in classes: action=ResolutionAction.DEFER_FOR_REVIEW; reasons=["UNRESOLVED_CONFLICT"]
   else: action=ResolutionAction.DEFER_FOR_REVIEW; reasons=["INSUFFICIENT_EVIDENCE"]
  return ResolutionProposal(incoming_memory_id=incoming.id,action=action,affected_memory_ids=affected,comparison_evidence=[x.model_dump(mode="json") for x in comparisons],temporal_evidence=[x.model_dump(mode="json") for x in assessments],proposed_status_changes=status,proposed_validity_changes=validity,proposed_relationships=relationships,preconditions=["execute only in Batch 08B after review"],reason_codes=reasons,explanation=f"Proposed {action.value}; no mutation was applied.",requires_review=review,reference_at=reference_at,warnings=warnings)
