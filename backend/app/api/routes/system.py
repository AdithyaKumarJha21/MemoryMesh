from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy import func, select
from app.db.session import database_ready, database_schema_ready
from app.models.records import Conflict, Entity, Memory, Source

router = APIRouter(tags=["system"])


class HealthResponse(BaseModel):
    service: str
    version: str
    status: str


class CapabilityStatus(BaseModel):
    status: str
    detail: str


class ReadinessResponse(BaseModel):
    service: str
    status: str
    configuration: CapabilityStatus
    database: CapabilityStatus
    ai_runtime: CapabilityStatus
    models: CapabilityStatus
    memory_engine: CapabilityStatus


@router.get("/health", response_model=HealthResponse, summary="Check backend process health")
def health(request: Request) -> HealthResponse:
    settings = request.app.state.settings
    return HealthResponse(service=settings.app_name, version=settings.app_version, status="healthy")


@router.get("/ready", response_model=ReadinessResponse, summary="Report Batch 02 scaffold readiness")
def ready(request: Request) -> ReadinessResponse:
    settings = request.app.state.settings
    schema_ready = database_schema_ready(request.app.state.db_engine)
    return ReadinessResponse(
        service=settings.app_name,
        status="ready" if schema_ready else "degraded",
        configuration=CapabilityStatus(status="ready", detail="Typed local configuration loaded."),
        database=CapabilityStatus(status="ready" if schema_ready else ("reachable" if database_ready(request.app.state.db_engine) else "unreachable"), detail="Alembic head schema is required for memory operations."),
        ai_runtime=CapabilityStatus(status="not_loaded", detail="AI libraries and models are not loaded during application startup."),
        models=CapabilityStatus(status="unknown", detail="Run scripts/check_models.py for opt-in model validation."),
        memory_engine=CapabilityStatus(status="ready" if schema_ready else "not_ready", detail="Pipeline, temporal, provenance and lifecycle services are available when the migrated schema is ready."),
    )

@router.get("/dashboard/stats")
def dashboard_stats(request: Request):
    with request.app.state.session_factory() as session:
        if not database_schema_ready(request.app.state.db_engine): return {"status": "unavailable", "reason": "database schema is not at migration head"}
        return {"status": "ready", "memories": session.scalar(select(func.count()).select_from(Memory)), "active_memories": session.scalar(select(func.count()).select_from(Memory).where(Memory.status == "ACTIVE")), "conflicts": session.scalar(select(func.count()).select_from(Conflict)), "open_conflicts": session.scalar(select(func.count()).select_from(Conflict).where(Conflict.conflict_status.in_(["OPEN", "UNDER_REVIEW"]))), "entities": session.scalar(select(func.count()).select_from(Entity)), "sources": session.scalar(select(func.count()).select_from(Source))}
