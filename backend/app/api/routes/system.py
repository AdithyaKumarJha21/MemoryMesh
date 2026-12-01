from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel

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
    return ReadinessResponse(
        service=settings.app_name,
        status="scaffold_ready",
        configuration=CapabilityStatus(status="ready", detail="Typed local configuration loaded."),
        ai_runtime=CapabilityStatus(status="not_loaded", detail="AI libraries and models are not loaded during application startup."),
        models=CapabilityStatus(status="unknown", detail="Run scripts/check_models.py for opt-in model validation."),
        memory_engine=CapabilityStatus(status="not_implemented", detail="Memory schema and lifecycle engine begin in later batches."),
    )
