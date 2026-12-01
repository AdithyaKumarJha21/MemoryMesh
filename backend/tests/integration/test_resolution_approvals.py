from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.base import Base
from app.models.enums import ResolutionAction,SourceType
from app.models.records import Entity,Memory,Source,Evidence,ResolutionApproval
from app.services.resolution.authorization import ApprovalProvider
from app.services.resolution.proposals import ProposalRepository
from app.schemas.proposal import ExecutableProposal
from datetime import UTC, datetime
def test_persisted_approval_validation_and_reopen(tmp_path):
 engine=create_engine(f"sqlite:///{(tmp_path/'a.db').as_posix()}");Base.metadata.create_all(engine)
 with Session(engine) as s:
  s.add_all([Entity(id="e",canonical_name="E",normalized_name="e",entity_type="system"),Source(id="s",name="s",source_type=SourceType.MANUAL_REVIEW),Memory(id="m",entity_id="e",workspace_id="default",raw_statement="x")]);s.flush();s.add(Evidence(id="ev",memory_id="m",source_id="s",evidence_text="fixture"));s.flush()
  proposal=ExecutableProposal(proposal_id="proposal",incoming_memory_id="m",action=ResolutionAction.DEFER_FOR_REVIEW,target_memory_ids=["m"],evidence_ids=["ev"],reference_at=datetime(2026,1,1,tzinfo=UTC)); ProposalRepository(s).save(proposal,"default")
  approval=ResolutionApproval(approval_id="approval",workspace_id="default",incoming_memory_id="m",target_memory_ids=["m"],authorized_action="DEFER_FOR_REVIEW",origin="LOCAL_OPERATOR_REVIEW",trusted_actor="SYNTHETIC_FIXTURE",evidence_ids=["ev"],rationale="fixture",proposal_fingerprint=proposal.fingerprint(),approval_state="APPROVED")
  ApprovalProvider(s).create_local_review(approval);s.commit()
 with Session(engine) as s:
  provider=ApprovalProvider(s); fp=proposal.fingerprint(); assert provider.validate("approval",workspace_id="default",incoming_memory_id="m",action=ResolutionAction.DEFER_FOR_REVIEW,target_memory_ids=["m"],fingerprint=fp)[0]
  assert not provider.validate("approval",workspace_id="wrong",incoming_memory_id="m",action=ResolutionAction.DEFER_FOR_REVIEW,target_memory_ids=["m"],fingerprint=fp)[0]
  assert not provider.validate("approval",workspace_id="default",incoming_memory_id="m",action=ResolutionAction.REJECT,target_memory_ids=["m"],fingerprint=fp)[0]
  assert not provider.validate("approval",workspace_id="default",incoming_memory_id="m",action=ResolutionAction.DEFER_FOR_REVIEW,target_memory_ids=[],fingerprint=fp)[0]
  assert not provider.validate("approval",workspace_id="default",incoming_memory_id="m",action=ResolutionAction.DEFER_FOR_REVIEW,target_memory_ids=["m"],fingerprint="bad")[0]
  provider.get("approval").approval_state="REVOKED";s.commit();assert not provider.validate("approval",workspace_id="default",incoming_memory_id="m",action=ResolutionAction.DEFER_FOR_REVIEW,target_memory_ids=["m"],fingerprint="fp")[0]
