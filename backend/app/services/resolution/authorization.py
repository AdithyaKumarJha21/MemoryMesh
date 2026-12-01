from __future__ import annotations
from app.models.records import Evidence, Memory, ResolutionApproval
class ApprovalProvider:
 """Internal-only provider; ingestion/API callers cannot create approvals."""
 def __init__(self,session): self.session=session
 def get(self,approval_id): return self.session.query(ResolutionApproval).filter_by(approval_id=approval_id).one_or_none()
 def validate(self,approval_id,*,workspace_id,incoming_memory_id,action,target_memory_ids,fingerprint):
  item=self.get(approval_id)
  if not item or item.approval_state!="APPROVED" or item.revoked_at:return False,"APPROVAL_INELIGIBLE"
  if item.workspace_id!=workspace_id or item.incoming_memory_id!=incoming_memory_id:return False,"APPROVAL_SCOPE_MISMATCH"
  if item.authorized_action!=str(action): return False,"APPROVAL_ACTION_MISMATCH"
  if sorted(item.target_memory_ids)!=sorted(target_memory_ids):return False,"APPROVAL_TARGET_MISMATCH"
  if item.proposal_fingerprint!=fingerprint:return False,"APPROVAL_FINGERPRINT_MISMATCH"
  if any(self.session.get(Evidence,evidence_id) is None for evidence_id in item.evidence_ids):return False,"APPROVAL_EVIDENCE_MISSING"
  return True,"APPROVED"
 def create_local_review(self,approval):
  if approval.origin!="LOCAL_OPERATOR_REVIEW" or not approval.trusted_actor:raise ValueError("local review requires trusted actor")
  self.session.add(approval);return approval
 def create_policy(self,approval):
  if approval.origin!="INTERNAL_POLICY" or not approval.evidence_ids: raise ValueError("policy approval requires persisted evidence")
  self.session.add(approval);return approval
