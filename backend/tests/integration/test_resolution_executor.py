from datetime import UTC,datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.base import Base
from app.models.enums import MemoryStatus,ResolutionAction
from app.models.records import Entity,Memory,ResolutionDecision,ResolutionExecution
from app.schemas.execution import ExecutionRequest,ExecutionStatus
from app.services.resolution.executor import ResolutionExecutor
def test_defer_execution_idempotency_and_safety(tmp_path):
 engine=create_engine(f"sqlite:///{(tmp_path/'x.db').as_posix()}");Base.metadata.create_all(engine)
 with Session(engine) as s:
  s.add(Entity(id="e",canonical_name="E",normalized_name="e",entity_type="system"));s.add(Memory(id="m",entity_id="e",workspace_id="default",raw_statement="x",status=MemoryStatus.PENDING_VERIFICATION));s.commit()
  request=ExecutionRequest(execution_id="one",incoming_memory_id="m",action=ResolutionAction.DEFER_FOR_REVIEW,expected_versions={"m":1},reference_at=datetime(2026,1,1,tzinfo=UTC))
  first=ResolutionExecutor(s).execute(request);assert first.status==ExecutionStatus.DEFERRED and s.query(ResolutionDecision).count()==1
  assert ResolutionExecutor(s).execute(request).status==ExecutionStatus.ALREADY_APPLIED
  bad=request.model_copy(update={"action":ResolutionAction.REPLACE});assert ResolutionExecutor(s).execute(bad).status==ExecutionStatus.PRECONDITION_FAILED
  unsupported=ExecutionRequest(execution_id="two",incoming_memory_id="m",action=ResolutionAction.REPLACE,reference_at=datetime(2026,1,1,tzinfo=UTC));assert ResolutionExecutor(s).execute(unsupported).status==ExecutionStatus.FAILED and s.query(ResolutionExecution).count()==1
