from datetime import UTC,datetime
import pytest
from app.models.enums import ResolutionAction as A
from app.schemas.proposal import Change,ExecutableProposal
from app.schemas.temporal import BoundaryKind as B
def proposal(action,**extra): return ExecutableProposal(proposal_id="p",incoming_memory_id="in",action=action,reference_at=datetime(2026,1,1,tzinfo=UTC),**extra)
def test_all_actions_and_deterministic_fingerprint():
 cases=[proposal(A.INSERT_NEW),proposal(A.REPLACE,target_memory_ids=["old"],effective_boundary=datetime(2026,2,1,tzinfo=UTC),boundary_kinds={"old_end":B.KNOWN}),proposal(A.MODIFY,target_memory_ids=["old"],changes=[Change(field="object_type",replacement="x")]),proposal(A.COEXIST,target_memory_ids=["old"]),proposal(A.REJECT),proposal(A.MERGE_DUPLICATE,target_memory_ids=["old"]),proposal(A.DEFER_FOR_REVIEW)]
 assert len(cases)==7 and cases[0].fingerprint()==cases[0].fingerprint()
 assert cases[0].fingerprint()!=proposal(A.INSERT_NEW,evidence_ids=["e"]).fingerprint()
def test_invalid_modify_and_legacy_replace_rejected():
 with pytest.raises(ValueError):proposal(A.MODIFY,target_memory_ids=["old"])
 with pytest.raises(ValueError):proposal(A.REPLACE,target_memory_ids=["old"],effective_boundary=datetime(2026,2,1,tzinfo=UTC),boundary_kinds={"old_end":B.UNKNOWN})
