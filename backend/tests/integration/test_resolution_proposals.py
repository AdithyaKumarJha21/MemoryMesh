import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.base import Base
from app.models.enums import ResolutionAction
from app.models.records import Entity,Memory,ResolutionProposal
from app.schemas.proposal import ExecutableProposal
from app.services.resolution.proposals import ProposalRepository
def proposal(identifier="p", action=ResolutionAction.DEFER_FOR_REVIEW): return ExecutableProposal(proposal_id=identifier,incoming_memory_id="m",action=action,reference_at=__import__('datetime').datetime(2026,1,1,tzinfo=__import__('datetime').UTC))
def test_proposals_persist_reopen_conflict_and_integrity(tmp_path):
 engine=create_engine(f"sqlite:///{(tmp_path/'p.db').as_posix()}");Base.metadata.create_all(engine)
 with Session(engine) as s:
  s.add(Entity(id="e",canonical_name="E",normalized_name="e",entity_type="system"));s.add(Memory(id="m",entity_id="e",workspace_id="default",raw_statement="x"));s.commit();repo=ProposalRepository(s);row=repo.save(proposal(),"default");s.commit();assert repo.save(proposal(),"default").fingerprint==row.fingerprint
  with pytest.raises(ValueError):repo.save(proposal("p",ResolutionAction.INSERT_NEW),"default")
 with Session(engine) as s:
  repo=ProposalRepository(s);assert repo.get("p").proposal_id=="p";s.get(ResolutionProposal,"p").payload_json={"broken":True};s.commit()
 with Session(engine) as s:
  with pytest.raises(Exception):ProposalRepository(s).get("p")
