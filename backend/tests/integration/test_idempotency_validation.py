import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.base import Base
from app.models.records import Memory
from app.services.ingestion import IngestionService
@pytest.mark.parametrize("changed",["statement","context","source","date","boundary"])
def test_key_payload_changes_reject(tmp_path,changed):
 engine=create_engine(f"sqlite:///{(tmp_path/'i.db').as_posix()}");Base.metadata.create_all(engine)
 with Session(engine) as s:
  service=IngestionService(s); structured={"entity_name":"A","predicate":"runtime_version","object_value":"Python 3.10","context":{"environment":"production"}}
  service.ingest("A uses Python 3.10.","source",idempotency_key="key",structured=structured)
  revised={**structured,"context":dict(structured["context"])}; statement="A uses Python 3.10."; source="source"
  if changed=="statement":statement="A uses Python 3.11."
  if changed=="context":revised["context"]={"environment":"development"}
  if changed=="source":source="other"
  if changed=="date":revised["valid_from"]=__import__('datetime').datetime(2026,1,1,tzinfo=__import__('datetime').UTC)
  if changed=="boundary":revised["valid_until_boundary"]="UNBOUNDED"
  with pytest.raises(ValueError):service.ingest(statement,source,idempotency_key="key",structured=revised)
def test_replay_reopens_and_workspace_isolated(tmp_path):
 database=tmp_path/'r.db';engine=create_engine(f"sqlite:///{database.as_posix()}");Base.metadata.create_all(engine)
 with Session(engine) as s: first,_,_=IngestionService(s).ingest("A uses Python 3.10.","source",workspace_id="one",idempotency_key="key"); first_id=first.id
 with Session(engine) as s: second,replay,_=IngestionService(s).ingest("A uses Python 3.10.","source",workspace_id="one",idempotency_key="key"); other,_,_=IngestionService(s).ingest("B uses Python 3.10.","source",workspace_id="two",idempotency_key="key");assert replay and first_id==second.id and other.workspace_id=="two"
