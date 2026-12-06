from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.main import create_app
from app.models.enums import ConflictStatus, MemoryStatus, RelationshipType, SourceType
from app.models.records import Conflict, Entity, Evidence, Memory, MemoryRelationship, Source


@pytest.fixture()
def client(tmp_path, monkeypatch):
    path = tmp_path / "mvp.db"
    url = f"sqlite:///{path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    command.upgrade(Config(str(Path(__file__).parents[2] / "alembic.ini")), "head")
    engine = create_engine(url)
    with Session(engine) as session:
        session.add_all([
            Entity(id="entity", canonical_name="Server A", normalized_name="server a", entity_type="system"),
            Source(id="source", name="synthetic source", source_type=SourceType.DOCUMENT, verification_status="UNKNOWN", declared_reliability=.7),
            Source(id="verified", name="DEMO_VERIFIED_RECORD", source_type=SourceType.VERIFIED_RECORD, verification_status="VERIFIED"),
            Memory(id="historical", entity_id="entity", workspace_id="default", raw_statement="Server A used Python 3.10", predicate="runtime_version", object_value="Python 3.10", context_json={"environment": "production"}, context_key="environment=production", status=MemoryStatus.SUPERSEDED, valid_from=datetime(2025, 1, 1, tzinfo=UTC), valid_until=datetime(2026, 6, 1, tzinfo=UTC), additional_metadata={"valid_from_boundary": "KNOWN", "valid_until_boundary": "KNOWN"}),
            Memory(id="current", entity_id="entity", workspace_id="default", raw_statement="Server A uses Python 3.12", predicate="runtime_version", object_value="Python 3.12", context_json={"environment": "production"}, context_key="environment=production", status=MemoryStatus.ACTIVE, valid_from=datetime(2026, 6, 1, tzinfo=UTC), additional_metadata={"valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED"}),
        ])
        session.flush()
        session.add_all([
            Evidence(id="evidence", memory_id="current", source_id="source", evidence_text="synthetic evidence"),
            MemoryRelationship(source_memory_id="current", target_memory_id="historical", relationship_type=RelationshipType.SUPERSEDES, relationship_origin="SYNTHETIC_TEST"),
            Conflict(memory_a_id="current", memory_b_id="historical", conflict_type="fixture", conflict_status=ConflictStatus.RESOLVED),
        ])
        session.commit()
    engine.dispose()
    return TestClient(create_app(Settings(database_url=url, local_review_token="local-test")))


def test_mvp_routes_return_real_persisted_data(client):
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/ready").json()["status"] == "ready"
    assert client.get("/api/v1/dashboard/stats").json()["memories"] == 2
    assert client.get("/api/v1/memories").json()["items"]
    provenance = client.get("/api/v1/memories/current/provenance")
    assert provenance.status_code == 200 and provenance.json()["evidence"][0]["id"] == "evidence"
    graph = client.get("/api/v1/graph").json()
    assert any(edge["type"] == "SUPERSEDES" for edge in graph["edges"])
    timeline = client.get("/api/v1/timeline", params={"entity_id": "entity", "predicate": "runtime_version"})
    assert timeline.status_code == 200 and timeline.json()["memory_ids"]
    assert client.get("/api/v1/conflicts").json()["items"][0]["status"] == "RESOLVED"
    assert client.get("/api/v1/sources/source").json()["declared_reliability"] == .7
    evaluation = client.get("/api/v1/evaluation/results").json()
    assert evaluation["status"] == "completed"
    assert evaluation["dataset"]["synthetic"] is True
    assert evaluation["dataset"]["total_cases"] >= 60


def test_contextual_query_uses_half_open_boundary(client):
    before = client.post("/api/v1/query", json={"predicate": "runtime_version", "context": {"environment": "production"}, "as_of": "2026-05-31T12:00:00Z", "mode": "historical"})
    assert before.status_code == 200
    assert [item["object_value"] for item in before.json()["results"]] == ["Python 3.10"]
    at_boundary = client.post("/api/v1/query", json={"predicate": "runtime_version", "context": {"environment": "production"}, "as_of": "2026-06-01T00:00:00Z", "mode": "current"})
    assert [item["object_value"] for item in at_boundary.json()["results"]] == ["Python 3.12"]


def test_ingestion_endpoint_does_not_impersonate_verified_source(client):
    response = client.post("/api/v1/memories", json={"statement": "unstructured claim requiring review", "source_name": "synthetic source", "idempotency_key": "api-1"})
    assert response.status_code == 200
    blocked = client.post("/api/v1/memories", json={"statement": "unstructured claim requiring review", "source_name": "DEMO_VERIFIED_RECORD", "idempotency_key": "api-2"})
    assert blocked.status_code == 403


def test_structured_ingestion_normalizes_json_timestamps(client):
    response = client.post(
        "/api/v1/memories",
        headers={"X-Local-Demo-Token": "local-test"},
        json={
            "statement": "Server B uses Python 3.12 in production",
            "source_name": "DEMO_VERIFIED_RECORD",
            "workspace_id": "default",
            "idempotency_key": "api-structured-date",
            "structured": {
                "entity_name": "Server B",
                "entity_type": "system",
                "predicate": "runtime_version",
                "object_value": "Python 3.12",
                "context": {"environment": "production"},
                "valid_from": "2026-06-01T00:00:00Z",
                "valid_from_boundary": "KNOWN",
                "valid_until_boundary": "UNBOUNDED",
            },
        },
    )
    assert response.status_code == 200
    assert response.json()["incoming_memory_id"]
