from datetime import UTC, datetime
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db.base import Base
from app.models.enums import ConflictStatus, MemoryStatus, RelationshipType, SourceType
from app.models.records import Conflict, Entity, Evidence, Memory, MemoryRelationship, MemoryVersion, Source
from app.repositories.persistence import MemoryRepository

@pytest.fixture()
def session(tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'memorymesh.db').as_posix()}")
    @event.listens_for(engine, "connect")
    def foreign_keys(connection, _): connection.execute("PRAGMA foreign_keys=ON")
    Base.metadata.create_all(engine)
    with Session(engine) as session: yield session
    engine.dispose()

def make_memory(entity, text, status, start=None, end=None, context_key="environment=production"):
    return Memory(entity_id=entity.id, raw_statement=text, predicate="runtime_version", object_value=text.split()[-1].rstrip("."), context_json={"environment": context_key.split("=")[1]}, context_key=context_key, status=status, valid_from=start, valid_until=end)

def test_server_a_persistence_demonstration_and_temporal_queries(session):
    jan, jun = datetime(2026,1,1,tzinfo=UTC), datetime(2026,6,1,tzinfo=UTC)
    entity = Entity(canonical_name="Server A", normalized_name="server a", entity_type="server")
    deployment = Source(name="Deployment record", source_type=SourceType.VERIFIED_RECORD, declared_reliability=0.9)
    report = Source(name="Unverified user report", source_type=SourceType.USER_INPUT)
    session.add_all([entity, deployment, report]); session.flush()
    old = make_memory(entity, "Server A uses Python 3.10 in production.", MemoryStatus.SUPERSEDED, jan, jun)
    current = make_memory(entity, "Server A uses Python 3.12 in production.", MemoryStatus.ACTIVE, jun)
    dev = make_memory(entity, "Server A uses Python 3.10 in development.", MemoryStatus.ACTIVE, jan, context_key="environment=development")
    disputed = make_memory(entity, "Server A uses Python 3.9 in production.", MemoryStatus.DISPUTED)
    session.add_all([old,current,dev,disputed]); session.flush()
    session.add_all([Evidence(memory_id=old.id,source_id=deployment.id,evidence_text=old.raw_statement), Evidence(memory_id=current.id,source_id=deployment.id,evidence_text=current.raw_statement), Evidence(memory_id=disputed.id,source_id=report.id,evidence_text=disputed.raw_statement), MemoryVersion(memory_id=old.id,version=1,status=MemoryStatus.SUPERSEDED,snapshot={"statement":old.raw_statement}), MemoryRelationship(source_memory_id=current.id,target_memory_id=old.id,relationship_type=RelationshipType.SUPERSEDES), Conflict(memory_a_id=min(current.id,disputed.id),memory_b_id=max(current.id,disputed.id),conflict_type="MANUAL_FIXTURE",conflict_status=ConflictStatus.OPEN)])
    session.commit(); session.expire_all()
    # The disputed fixture has unknown bounds, so it remains returned for later policy handling.
    assert len(MemoryRepository(session).valid_at(datetime(2026,5,1,tzinfo=UTC), entity.id)) == 3
    assert {m.context_key for m in MemoryRepository(session).valid_at(datetime(2026,7,1,tzinfo=UTC), entity.id)} == {"environment=production", "environment=development"}
    assert session.query(Evidence).filter_by(memory_id=current.id).one().source.name == "Deployment record"
    assert session.query(MemoryRelationship).one().source_memory_id == current.id
    assert session.query(Conflict).one().conflict_status == ConflictStatus.OPEN

def test_constraints_foreign_keys_and_rollback(session):
    entity = Entity(canonical_name="A", normalized_name="a", entity_type="server"); session.add(entity); session.flush()
    session.add(Memory(entity_id=entity.id, raw_statement="bad", valid_from=datetime(2026,2,1,tzinfo=UTC), valid_until=datetime(2026,1,1,tzinfo=UTC)))
    with pytest.raises(IntegrityError): session.commit()
    session.rollback(); assert session.query(Memory).count() == 0
    with pytest.raises(IntegrityError):
        session.add(Evidence(memory_id="missing", source_id="missing")); session.commit()
    session.rollback()

def test_relationship_and_conflict_duplicate_constraints(session):
    entity=Entity(canonical_name="A",normalized_name="a",entity_type="server"); session.add(entity); session.flush()
    first, second = make_memory(entity,"A uses 1.",MemoryStatus.ACTIVE), make_memory(entity,"A uses 2.",MemoryStatus.DISPUTED); session.add_all([first,second]);session.flush()
    session.add(MemoryRelationship(source_memory_id=first.id,target_memory_id=first.id,relationship_type=RelationshipType.RELATED_TO))
    with pytest.raises(IntegrityError): session.commit()
    session.rollback()
