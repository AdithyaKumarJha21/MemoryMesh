"""Database-level proof that Batch 08A planning only returns proposals."""
from datetime import UTC, datetime
from pathlib import Path
import os
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from app.models.enums import AuditEventType, ConflictStatus, MemoryStatus, RelationshipType, ResolutionAction, SourceType
from app.models.records import AuditEvent, Conflict, Entity, Evidence, IngestionRequest, Memory, MemoryRelationship, MemoryVersion, ResolutionDecision, Source
from app.schemas.contradiction import ComparisonClassification as C, ComparisonResult, PropertySemantics as P, Relationship as R
from app.schemas.resolution import EvidenceKind, TrustedAuthorization
from app.schemas.temporal import EffectiveState as ES, IntervalRelation as IR, TemporalAssessment, TransitionProposal, TransitionType as TT
from app.services.resolution.planner import ResolutionPlanner

NOW=datetime(2026,12,1,tzinfo=UTC)
def snapshot(session):
 tables=[Entity,Source,Memory,MemoryVersion,Evidence,MemoryRelationship,Conflict,ResolutionDecision,AuditEvent,IngestionRequest]
 return {table.__tablename__: [tuple(sorted((key,str(value)) for key,value in row.__dict__.items() if not key.startswith("_"))) for row in session.scalars(select(table).order_by(table.id))] for table in tables}
def comparison(kind): return ComparisonResult(incoming_memory_id="new",compared_memory_id="old",classification=kind,entity_compatibility=R.MATCH,predicate_compatibility=R.MATCH,value_compatibility=R.DIFFERENT,context_relationship=R.MATCH,temporal_relationship=R.COMPATIBLE,property_semantics=P.SINGLE_VALUED,explanation="fixture")
def authorization(action,target=None,kind=EvidenceKind.TRUSTED_REVIEW): return TrustedAuthorization(incoming_memory_id="new",target_memory_id=target,authorized_action=action,kind=kind,trusted_actor="fixture",reason="fixture",scope={"workspace_id":"default"})
def test_all_plans_leave_migrated_database_unchanged(tmp_path, monkeypatch):
 database=tmp_path/"head.db"; monkeypatch.setenv("DATABASE_URL",f"sqlite:///{database.as_posix()}")
 config=Config(str(Path(__file__).parents[2]/"alembic.ini")); command.upgrade(config,"head")
 engine=create_engine(f"sqlite:///{database.as_posix()}")
 with Session(engine,expire_on_commit=False) as s:
  entity=Entity(id="entity",canonical_name="Server",normalized_name="server",entity_type="system"); source=Source(id="source",name="fixture",source_type=SourceType.VERIFIED_RECORD)
  old=Memory(id="old",entity_id="entity",workspace_id="default",raw_statement="old",predicate="runtime_version",object_value="Python 3.10",context_json={"environment":"production"},context_key="environment=production",status=MemoryStatus.ACTIVE,valid_from=datetime(2026,1,1,tzinfo=UTC),additional_metadata={"valid_from_boundary":"KNOWN","valid_until_boundary":"UNBOUNDED"})
  new=Memory(id="new",entity_id="entity",workspace_id="default",raw_statement="new",predicate="runtime_version",object_value="Python 3.12",context_json={"environment":"production"},context_key="environment=production",status=MemoryStatus.PENDING_VERIFICATION,valid_from=datetime(2026,6,1,tzinfo=UTC))
  s.add_all([entity,source,old,new]);s.flush();s.add_all([MemoryVersion(memory_id="old",version=1,status=MemoryStatus.ACTIVE,snapshot={"value":"Python 3.10"}),Evidence(memory_id="old",source_id="source",evidence_text="old"),MemoryRelationship(source_memory_id="new",target_memory_id="old",relationship_type=RelationshipType.RELATED_TO),Conflict(memory_a_id="new",memory_b_id="old",conflict_type="fixture",conflict_status=ConflictStatus.OPEN),ResolutionDecision(incoming_memory_id="new",resolution_action=ResolutionAction.DEFER_FOR_REVIEW),AuditEvent(event_type=AuditEventType.DECISION_RECORDED,entity_type="memory",entity_id="new",action="fixture"),IngestionRequest(workspace_id="default",idempotency_key="fixture",payload_hash="0"*64,memory_id="new")]);s.commit(); before=snapshot(s)
  proposal=TransitionProposal(existing_memory_id="old",incoming_memory_id="new",effective_boundary=datetime(2026,6,1,tzinfo=UTC),proposed_existing_valid_until=datetime(2026,6,1,tzinfo=UTC),proposed_incoming_valid_from=datetime(2026,6,1,tzinfo=UTC),transition=TT.EXPLICIT_SUCCESSION)
  assessment=TemporalAssessment(existing_memory_id="old",incoming_memory_id="new",reference_at=NOW,interval_relation=IR.ADJACENT,existing_state=ES.HISTORICAL,incoming_state=ES.CURRENT,transition=TT.EXPLICIT_SUCCESSION,proposal=proposal,explanation="fixture")
  planner=ResolutionPlanner(); cases=[([],[],[],[authorization(ResolutionAction.INSERT_NEW)]),([old],[comparison(C.CONTRADICTION)],[assessment],[]),([old],[comparison(C.CONTRADICTION)],[],[authorization(ResolutionAction.MODIFY,"old",EvidenceKind.REFINEMENT)]),([old],[comparison(C.CONTEXT_COMPATIBLE)],[],[authorization(ResolutionAction.COEXIST)]),([old],[comparison(C.CONTRADICTION)],[],[authorization(ResolutionAction.REJECT,kind=EvidenceKind.REJECTION)]),([old],[comparison(C.EQUIVALENT)],[],[]),([old],[comparison(C.CONTRADICTION)],[],[])]
  for candidates,comparisons,assessments,auth in cases: planner.plan(new,candidates,comparisons,assessments,NOW,source_verified=bool(assessments),authorizations=auth)
  s.commit()
 with Session(engine) as fresh: assert snapshot(fresh)==before
 engine.dispose()
