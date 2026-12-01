from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.enums import ConflictStatus, MemoryStatus, RelationshipType, ResolutionAction, SourceType
from app.models.records import AuditEvent, Conflict, Entity, Evidence, Memory, MemoryRelationship, MemoryVersion, ResolutionApproval, ResolutionDecision, ResolutionExecution, Source
from app.schemas.execution import ExecutionRequest, ExecutionStatus
from app.schemas.proposal import Change, ExecutableProposal
from app.services.resolution.authorization import ApprovalProvider
from app.services.resolution.executor import ResolutionExecutor
from app.services.resolution.proposals import ProposalRepository


NOW = datetime(2026, 1, 1, tzinfo=UTC)


def memory(identifier, value="Python 3.12", *, workspace="default", status=MemoryStatus.PENDING_VERIFICATION, context=None, start=NOW, end=None, object_type="runtime", metadata=None):
    return Memory(
        id=identifier, entity_id="entity", workspace_id=workspace, raw_statement=f"Server uses {value}",
        predicate="runtime_version", object_value=value, object_type=object_type,
        context_json={"environment": "production"} if context is None else context,
        context_key="environment=production", status=status, valid_from=start, valid_until=end,
        embedding_vector=[0.1, 0.2], embedding_model="synthetic-model", embedding_dimension=2,
        additional_metadata=metadata if metadata is not None else {"valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED"},
    )


@pytest.fixture()
def database(tmp_path, monkeypatch):
    path = tmp_path / "refinement.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path.as_posix()}")
    command.upgrade(Config(str(Path(__file__).parents[2] / "alembic.ini")), "head")
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    with Session(engine, expire_on_commit=False) as session:
        session.add_all([Entity(id="entity", canonical_name="Server", normalized_name="server", entity_type="system"), Source(id="source-a", name="synthetic source A", source_type=SourceType.MANUAL_REVIEW), Source(id="source-b", name="synthetic source B", source_type=SourceType.MANUAL_REVIEW)])
        session.commit()
        yield session, engine
    engine.dispose()


def prepare(session, action, incoming, canonical, *, changes=None, identifier="proposal", source_id="source-a"):
    session.add_all([incoming, canonical]); session.flush()
    evidence_id = f"evidence-{identifier}"
    session.add(Evidence(id=evidence_id, memory_id=incoming.id, source_id=source_id, evidence_text="synthetic supporting evidence")); session.commit()
    proposal = ExecutableProposal(
        proposal_id=identifier, incoming_memory_id=incoming.id, action=action, target_memory_ids=[canonical.id],
        expected_versions={incoming.id: incoming.version, canonical.id: canonical.version},
        expected_statuses={incoming.id: incoming.status.value, canonical.id: canonical.status.value},
        evidence_ids=[evidence_id], reference_at=NOW, changes=changes or [],
    )
    row = ProposalRepository(session).save(proposal, "default"); session.flush()
    approval = ResolutionApproval(approval_id=f"approval-{identifier}", workspace_id="default", incoming_memory_id=incoming.id, target_memory_ids=[canonical.id], authorized_action=action.value, origin="LOCAL_OPERATOR_REVIEW", trusted_actor="SYNTHETIC_FIXTURE", evidence_ids=[evidence_id], rationale="Synthetic explicit trusted review.", proposal_fingerprint=row.fingerprint, approval_state="APPROVED")
    ApprovalProvider(session).create_local_review(approval); session.commit()
    return proposal, row, approval.approval_id, evidence_id


def execute(session, proposal, row, approval, execution_id="execution"):
    return ResolutionExecutor(session).execute(ExecutionRequest(execution_id=execution_id, proposal_id=proposal.proposal_id, expected_proposal_fingerprint=row.fingerprint, approval_id=approval))


@pytest.mark.parametrize(
    ("change", "assertion"),
    [
        (lambda canonical: Change(field="context_json", expected=canonical.context_json, replacement={"environment": "production", "region": "us-east"}), lambda canonical: canonical.context_json == {"environment": "production", "region": "us-east"} and canonical.embedding_vector is None),
        (lambda canonical: Change(field="additional_metadata", expected=canonical.additional_metadata, replacement={"correction_note": "Validated spelling correction"}), lambda canonical: canonical.additional_metadata["correction_note"] == "Validated spelling correction"),
        (lambda canonical: Change(field="object_type", expected=canonical.object_type, replacement="runtime_version"), lambda canonical: canonical.object_type == "runtime_version" and canonical.embedding_vector is None),
    ],
)
def test_authorized_modify_refines_only_allowlisted_canonical_fields(database, change, assertion):
    session, engine = database
    canonical = memory("canonical", status=MemoryStatus.ACTIVE)
    incoming = memory("incoming")
    proposal, row, approval, evidence_id = prepare(session, ResolutionAction.MODIFY, incoming, canonical, changes=[change(canonical)], identifier=f"modify-{change.__name__}")
    assert execute(session, proposal, row, approval).status == ExecutionStatus.APPLIED
    session.close()
    with Session(engine) as fresh:
        saved = fresh.get(Memory, "canonical")
        assert assertion(saved) and saved.raw_statement == "Server uses Python 3.12" and saved.id == "canonical" and saved.version == 2
        assert fresh.get(Memory, "incoming").status == MemoryStatus.PENDING_VERIFICATION
        assert fresh.query(MemoryVersion).filter_by(memory_id="canonical", version=2).one()
        relationship = fresh.query(MemoryRelationship).one()
        assert (relationship.source_memory_id, relationship.target_memory_id, relationship.relationship_type) == ("incoming", "canonical", RelationshipType.REFINES)
        assert fresh.query(Evidence).filter_by(id=evidence_id).one().memory_id == "incoming"
        assert fresh.query(ResolutionDecision).one().resolution_action == ResolutionAction.MODIFY
        assert fresh.query(AuditEvent).one().action == "RESOLUTION_MODIFY"


@pytest.mark.parametrize(
    ("change", "code"),
    [
        (Change(field="additional_metadata", expected={"valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED"}, replacement={"valid_from_boundary": "UNKNOWN"}), "PROTECTED_METADATA_FIELD"),
        (Change(field="object_type", expected="runtime", replacement="Python 3.13"), "INVALID_OBJECT_TYPE_REFINEMENT"),
        (Change(field="context_json", expected={"environment": "production"}, replacement={"environment": "development"}), "UNSAFE_CONTEXT_REFINEMENT"),
    ],
)
def test_modify_rejects_protected_semantic_or_incompatible_changes(database, change, code):
    session, _ = database
    canonical = memory("canonical", status=MemoryStatus.ACTIVE)
    incoming = memory("incoming")
    proposal, row, approval, _ = prepare(session, ResolutionAction.MODIFY, incoming, canonical, changes=[change], identifier=f"blocked-{code}")
    result = execute(session, proposal, row, approval)
    assert result.reason_codes == [code]
    assert session.get(Memory, "canonical").version == 1 and session.query(MemoryVersion).count() == 0


def test_merge_duplicate_preserves_records_evidence_sources_and_same_source_safety(database):
    session, engine = database
    canonical = memory("canonical", status=MemoryStatus.ACTIVE)
    duplicate = memory("duplicate")
    proposal, row, approval, evidence_id = prepare(session, ResolutionAction.MERGE_DUPLICATE, duplicate, canonical, identifier="merge", source_id="source-a")
    session.add(Evidence(id="canonical-evidence", memory_id="canonical", source_id="source-a", evidence_text="canonical source evidence")); session.add(Evidence(id="distinct-evidence", memory_id="duplicate", source_id="source-b", evidence_text="distinct source evidence")); session.commit()
    assert execute(session, proposal, row, approval).status == ExecutionStatus.APPLIED
    session.close()
    with Session(engine) as fresh:
        canonical, duplicate = fresh.get(Memory, "canonical"), fresh.get(Memory, "duplicate")
        assert canonical.status == MemoryStatus.ACTIVE and canonical.version == 2
        assert duplicate.status == MemoryStatus.PENDING_VERIFICATION and duplicate.raw_statement == "Server uses Python 3.12"
        assert {(evidence.id, evidence.source_id, evidence.memory_id) for evidence in fresh.query(Evidence)} == {(evidence_id, "source-a", "duplicate"), ("canonical-evidence", "source-a", "canonical"), ("distinct-evidence", "source-b", "duplicate")}
        relationship = fresh.query(MemoryRelationship).one()
        assert relationship.relationship_type == RelationshipType.SUPPORTS and relationship.metadata_json["independent_corroboration"] is False and relationship.metadata_json["evidence_ids"] == [evidence_id]
        assert fresh.query(MemoryVersion).filter_by(memory_id="canonical", version=2).one()


@pytest.mark.parametrize(
    ("duplicate_value", "duplicate_context", "duplicate_start", "code"),
    [
        ("Python 3.13", {"environment": "production"}, NOW, "DUPLICATE_SCOPE_MISMATCH"),
        ("Python 3.12", {}, NOW, "EQUIVALENT_APPLICABILITY_NOT_ESTABLISHED"),
        ("Python 3.12", {"environment": "development"}, NOW, "EQUIVALENT_APPLICABILITY_NOT_ESTABLISHED"),
        ("Python 3.12", {"environment": "production"}, datetime(2027, 1, 1, tzinfo=UTC), "EQUIVALENT_APPLICABILITY_NOT_ESTABLISHED"),
    ],
)
def test_merge_refuses_non_equivalent_facts_context_or_time(database, duplicate_value, duplicate_context, duplicate_start, code):
    session, _ = database
    canonical = memory("canonical", status=MemoryStatus.ACTIVE)
    duplicate = memory("duplicate", duplicate_value, context=duplicate_context, start=duplicate_start)
    proposal, row, approval, _ = prepare(session, ResolutionAction.MERGE_DUPLICATE, duplicate, canonical, identifier=f"merge-{code}-{duplicate_value}-{duplicate_start.year}")
    assert execute(session, proposal, row, approval).reason_codes == [code]
    assert session.get(Memory, "canonical").version == 1 and session.query(MemoryRelationship).count() == 0


def test_merge_replay_authorization_stale_workspace_conflict_and_rollback(database, monkeypatch):
    session, engine = database
    canonical = memory("canonical", status=MemoryStatus.ACTIVE)
    duplicate = memory("duplicate")
    proposal, row, approval, _ = prepare(session, ResolutionAction.MERGE_DUPLICATE, duplicate, canonical, identifier="replay")
    assert execute(session, proposal, row, None, "unauthorized").status == ExecutionStatus.UNAUTHORIZED
    session.get(Memory, "canonical").version = 5; session.commit()
    assert execute(session, proposal, row, approval, "stale").reason_codes == ["STALE_MEMORY_VERSION"]
    session.get(Memory, "canonical").version = 1; session.commit()
    session.add_all([memory("a", "Python 3.9", status=MemoryStatus.ACTIVE, context={"environment": "development"}), memory("b", "Python 3.8", status=MemoryStatus.ACTIVE, context={"environment": "staging"})]); session.flush(); session.add(Conflict(memory_a_id="a", memory_b_id="b", conflict_type="fixture", conflict_status=ConflictStatus.OPEN)); session.commit()
    assert execute(session, proposal, row, approval, "replay").status == ExecutionStatus.APPLIED
    assert execute(session, proposal, row, approval, "replay").status == ExecutionStatus.ALREADY_APPLIED
    assert session.query(Conflict).one().conflict_status == ConflictStatus.OPEN
    original = session.flush
    fresh_canonical = memory("canonical-2", status=MemoryStatus.ACTIVE)
    fresh_duplicate = memory("duplicate-2")
    proposal2, row2, approval2, _ = prepare(session, ResolutionAction.MERGE_DUPLICATE, fresh_duplicate, fresh_canonical, identifier="rollback")
    def fail_flush():
        raise RuntimeError("synthetic merge failure")
    monkeypatch.setattr(session, "flush", fail_flush)
    with pytest.raises(RuntimeError, match="synthetic merge failure"):
        execute(session, proposal2, row2, approval2, "rollback")
    monkeypatch.setattr(session, "flush", original)
    session.close()
    with Session(engine) as fresh:
        assert fresh.get(Memory, "canonical").version == 2 and fresh.get(Memory, "duplicate").status == MemoryStatus.PENDING_VERIFICATION
        assert fresh.get(Memory, "canonical-2").version == 1 and fresh.query(ResolutionExecution).filter_by(execution_id="rollback").count() == 0
