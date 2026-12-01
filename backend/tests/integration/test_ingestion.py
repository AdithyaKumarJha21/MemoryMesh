from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.base import Base
from app.services.ingestion import IngestionService
def test_ingestion_preview_persistence_and_idempotency(tmp_path):
 e=create_engine(f"sqlite:///{(tmp_path/'ingest.db').as_posix()}"); Base.metadata.create_all(e)
 with Session(e) as s:
  service=IngestionService(s); preview=service.preview("Server A uses Python 3.10 in production."); assert preview.entity_name=="Server A" and preview.context["environment"]=="production"
  one,replay,_=service.ingest("Server A migrated to Python 3.12 in production on June 1, 2026.","Deployment record",idempotency_key="request-1"); two,replay2,_=service.ingest("Server A migrated to Python 3.12 in production on June 1, 2026.","Deployment record",idempotency_key="request-1"); assert one.id==two.id and not replay and replay2
  assert service.ingest("Something changed on one of our servers recently.","User")[0] is None
  assert service.ingest("Server A does not use Python 3.12.","User")[0] is None
  structured,_,_=service.ingest("Alice manages Payment Service.","Directory",structured={"entity_name":"Payment Service","entity_type":"service","predicate":"manager","object_value":"Alice","context":{"environment":"production"}}); assert structured.predicate=="manager" and structured.status.value=="PENDING_VERIFICATION"
  with __import__('pytest').raises(ValueError): service.ingest("Different", "Directory", idempotency_key="request-1")
