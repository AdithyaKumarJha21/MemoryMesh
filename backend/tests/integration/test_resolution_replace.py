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
from app.schemas.proposal import ExecutableProposal, TemporalExpectation
from app.schemas.temporal import BoundaryKind
from app.services.resolution.authorization import ApprovalProvider
from app.services.resolution.executor import ResolutionExecutor
from app.services.resolution.proposals import ProposalRepository
from app.services.temporal.intervals import contains, relation


JAN = datetime(2026, 1, 1, tzinfo=UTC)
JUN = datetime(2026, 6, 1, tzinfo=UTC)
JUL = datetime(2026, 7, 1, tzinfo=UTC)
DEC = datetime(2026, 12, 1, tzinfo=UTC)


def item(identifier, value, *, workspace="default", status=MemoryStatus.PENDING_VERIFICATION, start=JAN, end=None, context=None, metadata=None):
    return Memory(
        id=identifier, entity_id="entity", workspace_id=workspace, raw_statement=f"Server A uses {value}",
        predicate="runtime_version", object_value=value, context_json={"environment": "production"} if context is None else context,
        context_key="environment=production", status=status, valid_from=start, valid_until=end,
        additional_metadata=metadata if metadata is not None else {"valid_from_boundary": "KNOWN", "valid_until_boundary": "KNOWN" if end else "UNBOUNDED"},
    )


@pytest.fixture()
def database(tmp_path, monkeypatch):
    path = tmp_path / "replace.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path.as_posix()}")
    command.upgrade(Config(str(Path(__file__).parents[2] / "alembic.ini")), "head")
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    with Session(engine, expire_on_commit=False) as session:
        session.add_all([Entity(id="entity", canonical_name="Server A", normalized_name="server a", entity_type="system"), Source(id="source", name="synthetic succession evidence", source_type=SourceType.MANUAL_REVIEW)])
        session.commit()
        yield session, engine
    engine.dispose()


def prepare(session, old, successor, *, identifier="replace", reference=DEC, evidence=True):
    session.add_all([old, successor]); session.flush()
    if evidence:
        session.add_all([Evidence(id=f"old-evidence-{identifier}", memory_id=old.id, source_id="source", evidence_text="old evidence"), Evidence(id=f"new-evidence-{identifier}", memory_id=successor.id, source_id="source", evidence_text="verified synthetic migration evidence")])
    session.commit()
    proposal = ExecutableProposal(
        proposal_id=identifier, incoming_memory_id=successor.id, action=ResolutionAction.REPLACE, target_memory_ids=[old.id],
        expected_versions={old.id: old.version, successor.id: successor.version},
        expected_statuses={old.id: old.status.value, successor.id: successor.status.value},
        expected_temporal={
            old.id: TemporalExpectation(valid_from=old.valid_from, valid_until=old.valid_until, valid_from_boundary=BoundaryKind.KNOWN, valid_until_boundary=BoundaryKind.KNOWN if old.valid_until else BoundaryKind.UNBOUNDED),
            successor.id: TemporalExpectation(valid_from=successor.valid_from, valid_until=successor.valid_until, valid_from_boundary=BoundaryKind.KNOWN, valid_until_boundary=BoundaryKind.KNOWN if successor.valid_until else BoundaryKind.UNBOUNDED),
        },
        evidence_ids=[f"new-evidence-{identifier}"], effective_boundary=successor.valid_from, reference_at=reference,
    )
    row = ProposalRepository(session).save(proposal, "default"); session.flush()
    approval = ResolutionApproval(approval_id=f"approval-{identifier}", workspace_id="default", incoming_memory_id=successor.id, target_memory_ids=[old.id], authorized_action="REPLACE", origin="LOCAL_OPERATOR_REVIEW", trusted_actor="SYNTHETIC_FIXTURE", evidence_ids=[f"new-evidence-{identifier}"], rationale="Synthetic verified succession review.", proposal_fingerprint=row.fingerprint, approval_state="APPROVED")
    ApprovalProvider(session).create_local_review(approval); session.commit()
    return proposal, row, approval.approval_id


def execute(session, proposal, row, approval_id, execution_id="replace-execution"):
    return ResolutionExecutor(session).execute(ExecutionRequest(execution_id=execution_id, proposal_id=proposal.proposal_id, expected_proposal_fingerprint=row.fingerprint, approval_id=approval_id))


def test_current_replacement_preserves_history_and_half_open_boundary(database):
    session, engine = database
    old = item("old", "Python 3.10", status=MemoryStatus.ACTIVE, start=JAN)
    successor = item("successor", "Python 3.12", start=JUN)
    proposal, row, approval = prepare(session, old, successor)
    assert execute(session, proposal, row, approval).status == ExecutionStatus.APPLIED
    session.close()
    with Session(engine) as fresh:
        old, successor = fresh.get(Memory, "old"), fresh.get(Memory, "successor")
        assert old.raw_statement == "Server A uses Python 3.10" and old.valid_from == JAN and old.valid_until == JUN
        assert old.status == MemoryStatus.SUPERSEDED and old.additional_metadata["valid_until_boundary"] == "KNOWN" and old.version == 2
        assert successor.valid_from == JUN and successor.status == MemoryStatus.ACTIVE and successor.version == 2
        assert contains(old.valid_from, old.valid_until, datetime(2026, 5, 31, tzinfo=UTC), BoundaryKind.KNOWN, BoundaryKind.KNOWN)
        assert not contains(old.valid_from, old.valid_until, JUN, BoundaryKind.KNOWN, BoundaryKind.KNOWN)
        assert contains(successor.valid_from, successor.valid_until, JUN, BoundaryKind.KNOWN, BoundaryKind.UNBOUNDED)
        assert relation(old.valid_from, old.valid_until, successor.valid_from, successor.valid_until, BoundaryKind.KNOWN, BoundaryKind.KNOWN, BoundaryKind.KNOWN, BoundaryKind.UNBOUNDED).value == "ADJACENT"
        relationship = fresh.query(MemoryRelationship).one()
        assert (relationship.source_memory_id, relationship.target_memory_id, relationship.relationship_type) == ("successor", "old", RelationshipType.SUPERSEDES)
        assert fresh.query(MemoryVersion).count() == 2 and fresh.query(Evidence).count() == 2
        assert fresh.query(ResolutionDecision).one().structured_decision_trace["effective_boundary"] == JUN.isoformat()
        assert fresh.query(AuditEvent).one().action == "RESOLUTION_REPLACE" and fresh.query(ResolutionExecution).one().status == "APPLIED"


def test_unauthorized_missing_or_legacy_boundary_replacement_does_not_mutate(database):
    session, _ = database
    old = item("old", "Python 3.10", status=MemoryStatus.ACTIVE)
    successor = item("successor", "Python 3.12", start=JUN)
    proposal, row, approval = prepare(session, old, successor, identifier="unauthorized")
    assert execute(session, proposal, row, None, "no-approval").status == ExecutionStatus.UNAUTHORIZED
    session.get(Memory, "old").additional_metadata = {}
    session.commit()
    assert execute(session, proposal, row, approval, "legacy").reason_codes == ["LEGACY_TEMPORAL_BOUNDARY"]
    assert session.get(Memory, "old").status == MemoryStatus.ACTIVE and session.get(Memory, "old").valid_until is None


def test_missing_persisted_effective_boundary_is_rejected(database):
    session, _ = database
    old = item("old", "Python 3.10", status=MemoryStatus.ACTIVE)
    successor = item("successor", "Python 3.12", start=JUN)
    proposal, row, approval = prepare(session, old, successor, identifier="missing-boundary")
    stored = session.get(type(row), row.proposal_id)
    payload = dict(stored.payload_json); payload["effective_boundary"] = None; stored.payload_json = payload
    session.commit()
    result = execute(session, proposal, row, approval, "missing-boundary")
    assert result.reason_codes == ["PROPOSAL_INTEGRITY_FAILURE"]
    assert session.get(Memory, "old").valid_until is None


def test_stale_workspace_context_and_historical_replacements_are_refused(database):
    session, _ = database
    old = item("old", "Python 3.10", status=MemoryStatus.ACTIVE)
    successor = item("successor", "Python 3.12", start=JUN)
    proposal, row, approval = prepare(session, old, successor, identifier="stale")
    session.get(Memory, "old").version = 9; session.commit()
    assert execute(session, proposal, row, approval, "stale").reason_codes == ["STALE_MEMORY_VERSION"]
    session.get(Memory, "old").version = 1; session.get(Memory, "successor").context_json = {"environment": "development"}; session.commit()
    assert execute(session, proposal, row, approval, "context").reason_codes == ["REPLACEMENT_SCOPE_MISMATCH"]
    session.get(Memory, "successor").context_json = {"environment": "production"}; session.get(Memory, "successor").valid_until = JUL; session.get(Memory, "successor").additional_metadata = {"valid_from_boundary": "KNOWN", "valid_until_boundary": "KNOWN"}; session.commit()
    assert execute(session, proposal, row, approval, "historical").reason_codes == ["STALE_TEMPORAL_BOUNDARY"]
    assert session.get(Memory, "old").status == MemoryStatus.ACTIVE and session.get(Memory, "old").valid_until is None


def test_cross_workspace_target_is_rejected(database):
    session, _ = database
    old = item("old", "Python 3.10", workspace="other", status=MemoryStatus.ACTIVE)
    successor = item("successor", "Python 3.12", start=JUN)
    proposal, row, approval = prepare(session, old, successor, identifier="workspace")
    result = execute(session, proposal, row, approval)
    assert result.reason_codes == ["TARGET_WORKSPACE_MISMATCH"]


def test_future_replacement_schedules_successor_without_premature_supersession(database):
    session, engine = database
    old = item("old", "Python 3.10", status=MemoryStatus.ACTIVE)
    successor = item("successor", "Python 3.12", start=JUN)
    proposal, row, approval = prepare(session, old, successor, identifier="future", reference=JAN)
    assert execute(session, proposal, row, approval).status == ExecutionStatus.APPLIED
    session.close()
    with Session(engine) as fresh:
        assert fresh.get(Memory, "old").status == MemoryStatus.ACTIVE and fresh.get(Memory, "old").valid_until == JUN
        assert fresh.get(Memory, "successor").status == MemoryStatus.SCHEDULED and fresh.get(Memory, "successor").valid_from == JUN
        assert fresh.query(MemoryRelationship).one().relationship_type == RelationshipType.SUPERSEDES


def test_late_historical_and_new_authority_cannot_corrupt_current_timeline(database):
    session, _ = database
    old = item("old", "Python 3.10", status=MemoryStatus.ACTIVE)
    successor = item("successor", "Python 3.12", start=JUN, end=JUL, metadata={"valid_from_boundary": "KNOWN", "valid_until_boundary": "KNOWN"})
    proposal, row, approval = prepare(session, old, successor, identifier="late")
    assert execute(session, proposal, row, approval).reason_codes == ["HISTORICAL_REPLACEMENT_AMBIGUOUS"]
    assert session.get(Memory, "old").status == MemoryStatus.ACTIVE
    session.rollback()


def test_replacement_replay_rollback_conflicts_and_competing_attempts(database, monkeypatch):
    session, engine = database
    old = item("old", "Python 3.10", status=MemoryStatus.ACTIVE)
    successor = item("successor", "Python 3.12", start=JUN)
    proposal, row, approval = prepare(session, old, successor, identifier="replay")
    unrelated_a = item("a", "Python 3.9", status=MemoryStatus.ACTIVE, context={"environment": "development"})
    unrelated_b = item("b", "Python 3.8", status=MemoryStatus.ACTIVE, context={"environment": "staging"})
    session.add_all([unrelated_a, unrelated_b]); session.flush(); session.add(Conflict(memory_a_id="a", memory_b_id="b", conflict_type="fixture", conflict_status=ConflictStatus.OPEN)); session.commit()
    assert execute(session, proposal, row, approval).status == ExecutionStatus.APPLIED
    assert execute(session, proposal, row, approval).status == ExecutionStatus.ALREADY_APPLIED
    assert session.query(Conflict).one().conflict_status == ConflictStatus.OPEN
    second = item("second", "Python 3.13", start=JUN)
    session.add(second); session.flush(); session.add(Evidence(id="second-evidence", memory_id="second", source_id="source", evidence_text="evidence")); session.commit()
    competing = ExecutableProposal(proposal_id="competing", incoming_memory_id="second", action=ResolutionAction.REPLACE, target_memory_ids=["old"], expected_versions={"old": 1, "second": 1}, expected_statuses={"old": "ACTIVE", "second": "PENDING_VERIFICATION"}, expected_temporal={"old": TemporalExpectation(valid_from=JAN, valid_from_boundary=BoundaryKind.KNOWN, valid_until_boundary=BoundaryKind.UNBOUNDED), "second": TemporalExpectation(valid_from=JUN, valid_from_boundary=BoundaryKind.KNOWN, valid_until_boundary=BoundaryKind.UNBOUNDED)}, evidence_ids=["second-evidence"], effective_boundary=JUN, reference_at=DEC)
    row2 = ProposalRepository(session).save(competing, "default"); session.flush(); approval2 = ResolutionApproval(approval_id="approval-competing", workspace_id="default", incoming_memory_id="second", target_memory_ids=["old"], authorized_action="REPLACE", origin="LOCAL_OPERATOR_REVIEW", trusted_actor="SYNTHETIC_FIXTURE", evidence_ids=["second-evidence"], rationale="Synthetic succession.", proposal_fingerprint=row2.fingerprint, approval_state="APPROVED"); ApprovalProvider(session).create_local_review(approval2); session.commit()
    assert execute(session, competing, row2, approval2.approval_id, "competing").reason_codes == ["STALE_MEMORY_VERSION"]
    session.close()
    with Session(engine) as fresh:
        assert fresh.query(MemoryRelationship).count() == 1 and fresh.query(ResolutionExecution).count() == 1


def test_replacement_flush_failure_rolls_back_all_mutations(database, monkeypatch):
    session, engine = database
    old = item("old", "Python 3.10", status=MemoryStatus.ACTIVE)
    successor = item("successor", "Python 3.12", start=JUN)
    proposal, row, approval = prepare(session, old, successor, identifier="rollback")
    original = session.flush
    def fail_flush():
        raise RuntimeError("synthetic replacement failure")
    monkeypatch.setattr(session, "flush", fail_flush)
    with pytest.raises(RuntimeError, match="synthetic replacement failure"):
        execute(session, proposal, row, approval)
    monkeypatch.setattr(session, "flush", original)
    session.close()
    with Session(engine) as fresh:
        assert fresh.get(Memory, "old").status == MemoryStatus.ACTIVE and fresh.get(Memory, "old").valid_until is None
        assert fresh.get(Memory, "successor").status == MemoryStatus.PENDING_VERIFICATION
        assert fresh.query(MemoryVersion).count() == 0
        assert fresh.query(MemoryRelationship).count() == 0
        assert fresh.query(ResolutionDecision).count() == 0
        assert fresh.query(AuditEvent).count() == 0
        assert fresh.query(ResolutionExecution).count() == 0
