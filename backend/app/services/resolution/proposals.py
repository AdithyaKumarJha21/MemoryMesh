from app.models.records import ResolutionProposal
from app.schemas.proposal import ExecutableProposal
class ProposalRepository:
 def __init__(self,session):self.session=session
 def save(self,proposal,workspace_id):
  fingerprint=proposal.fingerprint();existing=self.session.get(ResolutionProposal,proposal.proposal_id)
  if existing:
   if existing.fingerprint!=fingerprint:raise ValueError("proposal ID payload conflict")
   return existing
  row=ResolutionProposal(proposal_id=proposal.proposal_id,workspace_id=workspace_id,incoming_memory_id=proposal.incoming_memory_id,action=str(proposal.action),payload_json=proposal.model_dump(mode="json"),fingerprint=fingerprint,policy_version=proposal.policy_version);self.session.add(row);return row
 def get(self,proposal_id):
  row=self.session.get(ResolutionProposal,proposal_id)
  if not row:return None
  proposal=ExecutableProposal.model_validate(row.payload_json)
  if proposal.fingerprint()!=row.fingerprint:raise ValueError("proposal payload integrity mismatch")
  return proposal
