from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.records import AuditEvent, Conflict, Entity, Evidence, IngestionRequest, Memory, MemoryVersion, Source
from app.repositories.persistence import ConflictRepository
from app.services.contradiction.integration import ConflictIntegrationService
from app.services.contradiction.engine import ContradictionEngine
from app.services.contradiction.nli import NliUnavailableError
from app.services.ingestion import IngestionService


class Embeddings:
    model_name = "fake"
    def embed(self, text): return [1.0, 0.0]

class UnavailableNli:
    def predict(self, premise, hypothesis): raise NliUnavailableError("controlled unavailable")


def add_memory(session, entity, value, context=None, start=None, end=None, predicate="runtime_version"):
    item = Memory(entity_id=entity.id, workspace_id="default", raw_statement=f"Server A uses {value}.", predicate=predicate, object_value=value, context_json=context or {"environment":"production"}, context_key="", valid_from=start, valid_until=end)
    session.add(item); session.commit(); return item


def test_conflict_persistence_deduplication_and_reopen(tmp_path):
    database = tmp_path / "conflict.db"; engine=create_engine(f"sqlite:///{database.as_posix()}"); Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        entity=Entity(canonical_name="Server A",normalized_name="server a",entity_type="system"); session.add(entity); session.commit()
        old=add_memory(session,entity,"Python 3.10",start=datetime(2026,1,1,tzinfo=UTC))
        new=add_memory(session,entity,"Python 3.12",start=datetime(2026,1,1,tzinfo=UTC))
        service=ConflictIntegrationService(session, embeddings=Embeddings())
        first=service.analyze(new); second=service.analyze(new)
        assert first.definite_contradiction_count == 1 and len(first.persisted_conflict_ids) == 1 and second.persisted_conflict_ids == []
        conflict=ConflictRepository(session).get(first.persisted_conflict_ids[0]); assert conflict.metadata_json["classification"] == "CONTRADICTION" and conflict.metadata_json["nli_execution"] in {"EXECUTED", "UNAVAILABLE"}
        assert session.query(Conflict).count() == 1 and session.query(AuditEvent).filter_by(action="CONFLICT_DETECTED").count() == 1
    with Session(engine) as reopened:
        assert len(ConflictRepository(reopened).unresolved()) == 1


@pytest.mark.parametrize("context,start,end", [({"environment":"development"},None,None), ({"environment":"production"},datetime(2026,6,1,tzinfo=UTC),None)])
def test_compatible_context_or_time_does_not_persist_conflict(tmp_path, context, start, end):
    engine=create_engine(f"sqlite:///{(tmp_path/'compatible.db').as_posix()}"); Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        entity=Entity(canonical_name="Server A",normalized_name="server a",entity_type="system");session.add(entity);session.commit()
        old=add_memory(session,entity,"Python 3.10",start=datetime(2026,1,1,tzinfo=UTC),end=datetime(2026,6,1,tzinfo=UTC))
        new=add_memory(session,entity,"Python 3.12",context=context,start=start)
        result=ConflictIntegrationService(session, embeddings=Embeddings()).analyze(new)
        assert result.persisted_conflict_ids == [] and session.query(Conflict).count() == 0


def test_ingestion_replay_and_rollback_are_side_effect_safe(tmp_path):
    engine=create_engine(f"sqlite:///{(tmp_path/'ingest.db').as_posix()}"); Base.metadata.create_all(engine)
    with Session(engine) as session:
        service=IngestionService(session)
        args=("Server A uses Python 3.10 in production.", "record")
        one, replay, _=service.ingest(*args,idempotency_key="same"); two,replay2,_=service.ingest(*args,idempotency_key="same")
        assert one.id == two.id and not replay and replay2 and session.query(IngestionRequest).count() == 1
        failing=IngestionService(session, failure_hook=lambda: (_ for _ in ()).throw(RuntimeError("stop")))
        with pytest.raises(RuntimeError): failing.ingest("Server Z uses Python 3.10.","record")
        assert session.query(Memory).count() == 1 and session.query(Evidence).count() == 1 and session.query(MemoryVersion).count() == 1


def test_conflict_transaction_rolls_back_with_audit(tmp_path):
    engine=create_engine(f"sqlite:///{(tmp_path/'rollback.db').as_posix()}"); Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        entity=Entity(canonical_name="Server A",normalized_name="server a",entity_type="system");session.add(entity);session.commit()
        add_memory(session,entity,"Python 3.10",start=datetime(2026,1,1,tzinfo=UTC)); new=add_memory(session,entity,"Python 3.12",start=datetime(2026,1,1,tzinfo=UTC))
        service=ConflictIntegrationService(session, embeddings=Embeddings(), failure_hook=lambda: (_ for _ in ()).throw(RuntimeError("stop")))
        with pytest.raises(RuntimeError): service.analyze(new)
        assert session.query(Conflict).count() == 0 and session.query(AuditEvent).count() == 0 and session.get(Memory,new.id).status.value == "PENDING_VERIFICATION"

def test_unavailable_nli_is_explicitly_degraded_without_fabricated_scores(tmp_path):
    engine=create_engine(f"sqlite:///{(tmp_path/'unavailable.db').as_posix()}"); Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        entity=Entity(canonical_name="Server A",normalized_name="server a",entity_type="system");session.add(entity);session.commit()
        add_memory(session,entity,"Python 3.10",start=datetime(2026,1,1,tzinfo=UTC)); new=add_memory(session,entity,"Python 3.12",start=datetime(2026,1,1,tzinfo=UTC))
        result=ConflictIntegrationService(session, engine=ContradictionEngine(nli=UnavailableNli()), embeddings=Embeddings()).analyze(new)
        assert result.analysis_status.value == "DEGRADED" and result.comparisons[0].nli_predictions == [] and "NLI_UNAVAILABLE" in result.comparisons[0].reason_codes
