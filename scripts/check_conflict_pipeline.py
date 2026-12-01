"""Disposable real-model end-to-end conflict pipeline diagnostic."""
from __future__ import annotations
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.base import Base
from app.models.records import Conflict
from app.services.contradiction.integration import ConflictIntegrationService

def run(service, key, entity, value, context=None, start=None, end=None, predicate="runtime_version"):
    result=service.ingest_and_analyze(f"{entity} {predicate} {value}.", "diagnostic", idempotency_key=key, structured={"entity_name":entity,"entity_type":"system","predicate":predicate,"object_value":value,"context":context or {},"valid_from":start,"valid_until":end})
    print({"key":key,"memory":result.memory_id,"status":result.analysis_status.value,"candidates":result.candidate_count,"classifications":[item.classification.value for item in result.comparisons],"conflicts":result.persisted_conflict_ids,"warnings":result.warnings})
    return result

with tempfile.TemporaryDirectory() as directory:
    engine=create_engine(f"sqlite:///{(Path(directory)/'pipeline.db').as_posix()}"); Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        service=ConflictIntegrationService(session); production={"environment":"production"}; jan=datetime(2026,1,1,tzinfo=UTC); june=datetime(2026,6,1,tzinfo=UTC)
        first=run(service,"one","Server A","Python 3.10",production,jan)
        second=run(service,"two","Server A","Python 3.12",production,jan)
        run(service,"three","Server A","Python 3.10",{"environment":"development"},jan)
        run(service,"four-a","Server C","Python 3.10",production,jan,june); run(service,"four-b","Server C","Python 3.12",production,june)
        run(service,"five","Server B","Python 3.12",production,jan)
        run(service,"six","Cafeteria","9 AM",predicate="opening_time")
        run(service,"seven","Server A","Python 3.10",production,jan)
        run(service,"eight","Server A","Python 3.9",production)
        replay=run(service,"one","Server A","Python 3.10",production,jan)
        repeat=service.analyze(session.get(__import__('app.models.records',fromlist=['Memory']).Memory,second.memory_id)); print({"reanalysis_conflicts":repeat.persisted_conflict_ids})
        print({"persisted_conflicts":session.query(Conflict).count(),"replay":replay.replayed})
    with Session(engine) as reopened: print({"reopen_conflicts":reopened.query(Conflict).count()})
    engine.dispose()
