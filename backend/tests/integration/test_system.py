from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def client() -> TestClient:
    return TestClient(create_app(Settings(app_name="MemoryMesh Test", app_version="0.1.0-test")))


def test_health_endpoint() -> None:
    response = client().get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"service": "MemoryMesh Test", "version": "0.1.0-test", "status": "healthy"}


def test_readiness_reports_schema_and_engine_state() -> None:
    response = client().get("/api/v1/ready")
    body = response.json()
    assert response.status_code == 200
    assert body["status"] in {"ready", "degraded"}
    assert body["database"]["status"] in {"ready", "reachable", "unreachable"}
    assert body["memory_engine"]["status"] in {"ready", "not_ready"}


def test_openapi_schema_is_available() -> None:
    response = client().get("/openapi.json")
    assert response.status_code == 200
    assert "/api/v1/health" in response.json()["paths"]


def test_cors_allows_configured_origin() -> None:
    response = client().options(
        "/api/v1/health",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
