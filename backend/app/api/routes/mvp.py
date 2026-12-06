from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_session
from app.models.enums import SourceType
from app.models.records import Conflict, Entity, Memory, ResolutionApproval, ResolutionProposal, Source
from app.schemas.api import GraphResponse, IngestRequest, MemorySummary, ProvenanceResponse, QueryRequest, QueryResponse, ReviewRequest, SourceResponse
from app.services.graph import GraphService
from app.services.memory_pipeline import MemoryPipeline
from app.services.provenance import ProvenanceService
from app.services.retrieval import RetrievalService

router = APIRouter(tags=["memory"])


def _memory_summary(memory):
    from app.services.retrieval import RetrievalService
    service = RetrievalService(memory._sa_instance_state.session)
    results, _, _ = service.search(entity_id=memory.entity_id, workspace_id=memory.workspace_id, mode="all", limit=100)
    return next((item for item in results if item.id == memory.id), None)


@router.post("/memories")
def ingest(payload: IngestRequest, request: Request, session: Session = Depends(get_session), x_local_demo_token: str | None = Header(default=None)):
    source = session.scalar(select(Source).where(Source.name == payload.source_name))
    if source and source.source_type == SourceType.VERIFIED_RECORD and x_local_demo_token != request.app.state.settings.local_review_token:
        raise HTTPException(403, "verified sources require the configured local demo boundary")
    result = MemoryPipeline(session).process(payload.statement, payload.source_name, context=payload.context, idempotency_key=payload.idempotency_key, workspace_id=payload.workspace_id, structured=payload.structured)
    return result.model_dump(mode="json")


@router.get("/memories")
def list_memories(workspace_id: str = "default", status: str | None = None, limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0), session: Session = Depends(get_session)):
    query = select(Memory).where(Memory.workspace_id == workspace_id).order_by(Memory.ingested_at.desc(), Memory.id).offset(offset).limit(limit)
    if status: query = query.where(Memory.status == status)
    return {"items": [{"id": item.id, "statement": item.raw_statement, "status": item.status.value, "entity_id": item.entity_id, "predicate": item.predicate, "context": item.context_json, "valid_from": item.valid_from, "valid_until": item.valid_until} for item in session.scalars(query)], "limit": limit, "offset": offset}


@router.get("/memories/{memory_id}")
def memory_detail(memory_id: str, session: Session = Depends(get_session)):
    memory = session.get(Memory, memory_id)
    if not memory: raise HTTPException(404, "memory not found")
    return {"id": memory.id, "statement": memory.raw_statement, "workspace_id": memory.workspace_id, "entity_id": memory.entity_id, "predicate": memory.predicate, "object_value": memory.object_value, "context": memory.context_json, "status": memory.status.value, "valid_from": memory.valid_from, "valid_until": memory.valid_until, "version": memory.version, "additional_metadata": memory.additional_metadata}


@router.get("/memories/{memory_id}/history")
def memory_history(memory_id: str, session: Session = Depends(get_session)):
    if not session.get(Memory, memory_id): raise HTTPException(404, "memory not found")
    from app.models.records import MemoryVersion
    return {"memory_id": memory_id, "versions": [{"version": item.version, "status": item.status.value, "snapshot": item.snapshot, "reason": item.reason, "created_at": item.created_at} for item in session.scalars(select(MemoryVersion).where(MemoryVersion.memory_id == memory_id).order_by(MemoryVersion.version))]}


@router.get("/memories/{memory_id}/provenance", response_model=ProvenanceResponse)
def memory_provenance(memory_id: str, session: Session = Depends(get_session)):
    result = ProvenanceService(session).get(memory_id)
    if result is None: raise HTTPException(404, "memory not found")
    return result


@router.post("/query", response_model=QueryResponse)
def query(payload: QueryRequest, session: Session = Depends(get_session)):
    results, warnings, at = RetrievalService(session).search(workspace_id=payload.workspace_id, entity_id=payload.entity_id, predicate=payload.predicate, context=payload.context, text=payload.text, as_of=payload.as_of, mode=payload.mode, limit=payload.limit)
    return QueryResponse(results=results, warnings=warnings, as_of=at, explanation=f"Read-only {payload.mode} retrieval evaluated persisted half-open validity intervals.")


@router.get("/conflicts")
def conflicts(workspace_id: str = "default", status: str | None = None, limit: int = Query(25, ge=1, le=100), session: Session = Depends(get_session)):
    query = select(Conflict).join(Memory, Memory.id == Conflict.memory_a_id).where(Memory.workspace_id == workspace_id).order_by(Conflict.created_at.desc()).limit(limit)
    if status: query = query.where(Conflict.conflict_status == status)
    return {"items": [{"id": item.id, "memory_a_id": item.memory_a_id, "memory_b_id": item.memory_b_id, "type": item.conflict_type, "status": item.conflict_status.value, "metadata": item.metadata_json} for item in session.scalars(query)]}


@router.get("/conflicts/{conflict_id}")
def conflict_detail(conflict_id: str, session: Session = Depends(get_session)):
    item = session.get(Conflict, conflict_id)
    if not item: raise HTTPException(404, "conflict not found")
    return {"id": item.id, "memory_a_id": item.memory_a_id, "memory_b_id": item.memory_b_id, "type": item.conflict_type, "status": item.conflict_status.value, "metadata": item.metadata_json}


@router.get("/proposals")
def proposals(workspace_id: str = "default", limit: int = Query(25, ge=1, le=100), session: Session = Depends(get_session)):
    return {"items": [{"proposal_id": item.proposal_id, "incoming_memory_id": item.incoming_memory_id, "action": item.action, "fingerprint": item.fingerprint, "created_at": item.created_at} for item in session.scalars(select(ResolutionProposal).where(ResolutionProposal.workspace_id == workspace_id).order_by(ResolutionProposal.created_at.desc()).limit(limit))]}


@router.post("/proposals/{proposal_id}/review")
def review(proposal_id: str, payload: ReviewRequest, request: Request, session: Session = Depends(get_session), x_local_review_token: str | None = Header(default=None)):
    expected = request.app.state.settings.local_review_token
    if not expected or x_local_review_token != expected: raise HTTPException(403, "local trusted review boundary required")
    proposal = session.get(ResolutionProposal, proposal_id)
    if not proposal: raise HTTPException(404, "proposal not found")
    from app.models.records import ResolutionApproval
    approval = ResolutionApproval(approval_id=payload.approval_id, workspace_id=proposal.workspace_id, incoming_memory_id=proposal.incoming_memory_id, target_memory_ids=proposal.payload_json.get("target_memory_ids", []), authorized_action=proposal.action, origin="LOCAL_OPERATOR_REVIEW", trusted_actor=payload.trusted_actor, evidence_ids=payload.evidence_ids or proposal.payload_json.get("evidence_ids", []), rationale=payload.rationale, proposal_fingerprint=proposal.fingerprint, approval_state="APPROVED")
    from app.services.resolution.authorization import ApprovalProvider
    try: ApprovalProvider(session).create_local_review(approval); session.commit()
    except ValueError as error: session.rollback(); raise HTTPException(400, str(error)) from error
    result = MemoryPipeline(session).continue_local_review(proposal_id, payload.approval_id)
    return result.model_dump(mode="json")


@router.get("/graph", response_model=GraphResponse)
def graph(workspace_id: str = "default", entity_id: str | None = None, memory_id: str | None = None, session: Session = Depends(get_session)):
    return GraphService(session).build(workspace_id, entity_id, memory_id)


@router.get("/timeline")
def timeline(workspace_id: str = "default", entity_id: str | None = None, predicate: str | None = None, context: str | None = None, session: Session = Depends(get_session)):
    parsed = None if context is None else {part.split("=", 1)[0]: part.split("=", 1)[1] for part in context.split(",") if "=" in part}
    from app.services.temporal.engine import TemporalEngine
    if not entity_id or not predicate: raise HTTPException(422, "entity_id and predicate are required")
    return TemporalEngine().timeline(session, workspace_id, entity_id, predicate, parsed).model_dump(mode="json")


@router.get("/sources")
def sources(limit: int = Query(100, ge=1, le=200), session: Session = Depends(get_session)):
    return {"items": [SourceResponse(id=item.id, name=item.name, source_type=item.source_type, reference=item.reference, verification_status=item.verification_status, declared_reliability=item.declared_reliability) for item in session.scalars(select(Source).order_by(Source.name).limit(limit))]}


@router.get("/sources/{source_id}")
def source_detail(source_id: str, session: Session = Depends(get_session)):
    source = session.get(Source, source_id)
    if not source: raise HTTPException(404, "source not found")
    return {"id": source.id, "name": source.name, "source_type": source.source_type.value, "reference": source.reference, "verification_status": source.verification_status, "declared_reliability": source.declared_reliability, "evidence_count": len(source.evidence)}


@router.get("/evaluation/results")
def evaluation_results():
    report = Path(__file__).resolve().parents[4] / "evaluation" / "results.json"
    if not report.exists():
        return {"status": "not_run", "message": "Run scripts/evaluate_memorymesh.py to generate the checked-in synthetic evaluation report."}
    try:
        return json.loads(report.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"status": "unavailable", "message": "The evaluation report could not be read."}
