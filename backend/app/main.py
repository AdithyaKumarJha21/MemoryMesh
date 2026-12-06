from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes.system import router as system_router
from app.api.routes.mvp import router as mvp_router
from app.core.config import Settings, get_settings
from app.db.session import create_engine_for, make_session_factory
import app.models  # register persistence metadata without creating tables


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create a small, testable application without loading model weights."""
    active_settings = settings or get_settings()
    logging.basicConfig(level=getattr(logging, active_settings.log_level.upper(), logging.INFO))
    app = FastAPI(title=active_settings.app_name, version=active_settings.app_version)
    app.state.settings = active_settings
    app.state.db_engine = create_engine_for(active_settings)
    app.state.session_factory = make_session_factory(app.state.db_engine)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.frontend_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "X-Local-Demo-Token", "X-Local-Review-Token"],
    )

    @app.exception_handler(ValueError)
    async def value_error_handler(_: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"code": "validation_error", "message": str(exc)})

    app.include_router(system_router, prefix=active_settings.api_prefix)
    app.include_router(mvp_router, prefix=active_settings.api_prefix)
    return app


app = create_app()
