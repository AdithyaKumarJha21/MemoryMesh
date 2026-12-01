from __future__ import annotations
import hashlib
from app.models.enums import AuditEventType, ResolutionAction
from app.models.records import AuditEvent, Memory, ResolutionDecision, ResolutionExecution
from app.schemas.execution import ExecutionRequest, ExecutionResult, ExecutionStatus
class ResolutionExecutor:
 """Internal transactional executor; only safe DEFER is implemented in 08B-1."""
 def __init__(self,session, trusted_actor="internal-resolution-service"): self.session,self.trusted_actor=session,trusted_actor
 def execute(self,request:ExecutionRequest)->ExecutionResult:
  payload=hashlib.sha256(request.model_dump_json().encode()).hexdigest(); existing=self.session.query(ResolutionExecution).filter_by(execution_id=request.execution_id).one_or_none()
  if existing:
   if existing.payload_hash!=payload:return ExecutionResult(execution_id=request.execution_id,status=ExecutionStatus.PRECONDITION_FAILED,reason_codes=["EXECUTION_ID_PAYLOAD_CONFLICT"])
   return ExecutionResult(execution_id=request.execution_id,status=ExecutionStatus.ALREADY_APPLIED,decision_id=existing.decision_id,idempotent_replay=True)
  incoming=self.session.get(Memory,request.incoming_memory_id)
  if incoming is None:return ExecutionResult(execution_id=request.execution_id,status=ExecutionStatus.PRECONDITION_FAILED,reason_codes=["INCOMING_NOT_FOUND"])
  if request.policy_version!="resolution-v1":return ExecutionResult(execution_id=request.execution_id,status=ExecutionStatus.PRECONDITION_FAILED,reason_codes=["POLICY_VERSION_MISMATCH"])
  if any((self.session.get(Memory,key) is None or self.session.get(Memory,key).version!=value) for key,value in request.expected_versions.items()):return ExecutionResult(execution_id=request.execution_id,status=ExecutionStatus.PRECONDITION_FAILED,reason_codes=["STALE_MEMORY_VERSION"])
  if request.action!=ResolutionAction.DEFER_FOR_REVIEW:return ExecutionResult(execution_id=request.execution_id,status=ExecutionStatus.FAILED,reason_codes=["HANDLER_NOT_IMPLEMENTED"])
  try:
   decision=ResolutionDecision(incoming_memory_id=incoming.id,resolution_action=ResolutionAction.DEFER_FOR_REVIEW,decision_reason="Deferred by transactional foundation",policy_version=request.policy_version,requires_human_review=True)
   self.session.add(decision);self.session.flush(); self.session.add(ResolutionExecution(execution_id=request.execution_id,payload_hash=payload,decision_id=decision.id,status="APPLIED"));self.session.add(AuditEvent(event_type=AuditEventType.DECISION_RECORDED,entity_type="resolution_decision",entity_id=decision.id,action="RESOLUTION_DEFERRED"));self.session.commit()
   return ExecutionResult(execution_id=request.execution_id,status=ExecutionStatus.DEFERRED,decision_id=decision.id,applied_changes={"decision":"DEFER_FOR_REVIEW"})
  except Exception:
   self.session.rollback();raise
