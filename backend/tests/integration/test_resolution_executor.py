from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.enums import MemoryStatus, ResolutionAction, SourceType
from app.models.records import AuditEvent, Entity, Evidence, Memory, ResolutionApproval, ResolutionDecision, ResolutionExecution, Source
from app.schemas.execution import ExecutionRequest, ExecutionStatus
from app.schemas.proposal import Change, ExecutableProposal, TemporalExpectation
from app.schemas.temporal import BoundaryKind
from app.services.resolution.authorization import ApprovalProvider
from app.services.resolution.executor import ResolutionExecutor
from app.services.resolution.proposals import ProposalRepository


NOW = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.fixture()
def database(tmp_path, monkeypatch):
    path = tmp_path / "executor.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path.as_posix()}")
    command.upgrade(Config(str(Path(__file__).parents[2] / "alembic.ini")), "head")
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    with Session(engine, expire_on_commit=False) as session:
        session.add_all(
            [
                Entity(id="entity", canonical_name="Server", normalized_name="server", entity_type="system"),
                Source(id="source", name="synthetic fixture", source_type=SourceType.MANUAL_REVIEW),
                Memory(
                    id="incoming", entity_id="entity", workspace_id="default", raw_statement="incoming",
                    status=MemoryStatus.PENDING_VERIFICATION, version=1,
                    valid_from=NOW, additional_metadata={"valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED"},
                ),
                Memory(
                    id="target", entity_id="entity", workspace_id="default", raw_statement="target",
                    status=MemoryStatus.ACTIVE, version=2,
                    valid_from=datetime(2025, 1, 1, tzinfo=UTC),
                    additional_metadata={"valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED"},
                ),
                Memory(id="other", entity_id="entity", workspace_id="other", raw_statement="other", status=MemoryStatus.ACTIVE),
            ]
        )
        session.flush()
        session.add(Evidence(id="evidence", memory_id="incoming", source_id="source", evidence_text="synthetic evidence"))
        session.commit()
        yield session, engine
    engine.dispose()


def proposal(action=ResolutionAction.DEFER_FOR_REVIEW, identifier="proposal", **changes):
    values = dict(
        proposal_id=identifier,
        incoming_memory_id="incoming",
        action=action,
        target_memory_ids=[],
        expected_versions={"incoming": 1},
        expected_statuses={"incoming": "PENDING_VERIFICATION"},
        evidence_ids=["evidence"],
        reference_at=NOW,
    )
    if action == ResolutionAction.REPLACE:
        values.update(
            target_memory_ids=["target"], expected_versions={"incoming": 1, "target": 2},
            expected_temporal={
                "incoming": TemporalExpectation(valid_from=NOW, valid_from_boundary=BoundaryKind.KNOWN, valid_until_boundary=BoundaryKind.UNBOUNDED),
                "target": TemporalExpectation(valid_from=datetime(2025, 1, 1, tzinfo=UTC), valid_from_boundary=BoundaryKind.KNOWN, valid_until_boundary=BoundaryKind.UNBOUNDED),
            },
            effective_boundary=NOW,
        )
    if action == ResolutionAction.MODIFY:
        values.update(target_memory_ids=["target"], changes=[Change(field="object_type", replacement="runtime")])
    values.update(changes)
    return ExecutableProposal(**values)


def persist(session, item, approval=False, approval_changes=None):
    row = ProposalRepository(session).save(item, "default")
    session.flush()
    approval_id = None
    if approval:
        values = dict(
            approval_id=f"approval-{item.proposal_id}", workspace_id="default", incoming_memory_id="incoming",
            target_memory_ids=item.target_memory_ids, authorized_action=item.action.value, origin="LOCAL_OPERATOR_REVIEW",
            trusted_actor="SYNTHETIC_FIXTURE", evidence_ids=["evidence"], rationale="synthetic explicit approval",
            proposal_fingerprint=row.fingerprint, approval_state="APPROVED",
        )
        values.update(approval_changes or {})
        record = ResolutionApproval(**values)
        if approval_changes:
            session.add(record)
        else:
            ApprovalProvider(session).create_local_review(record)
        approval_id = record.approval_id
    session.commit()
    return row, approval_id


def request(item, row, approval_id=None, execution_id="execution"):
    return ExecutionRequest(execution_id=execution_id, proposal_id=item.proposal_id, expected_proposal_fingerprint=row.fingerprint, approval_id=approval_id)


def counts(session):
    return tuple(session.query(table).count() for table in (ResolutionDecision, ResolutionExecution, AuditEvent))


def test_valid_persisted_deferred_proposal_executes_and_replays_after_reopen(database):
    session, engine = database
    item = proposal(); row, _ = persist(session, item)
    first = ResolutionExecutor(session).execute(request(item, row))
    assert first.status == ExecutionStatus.DEFERRED
    assert counts(session) == (1, 1, 1)
    assert ResolutionExecutor(session).execute(request(item, row)).status == ExecutionStatus.ALREADY_APPLIED
    assert counts(session) == (1, 1, 1)
    session.close()
    with Session(engine) as reopened:
        assert ResolutionExecutor(reopened).execute(request(item, row)).status == ExecutionStatus.ALREADY_APPLIED
        assert counts(reopened) == (1, 1, 1)


def test_missing_proposal_and_bad_fingerprint_are_rejected_without_records(database):
    session, _ = database
    absent = ExecutionRequest(execution_id="missing", proposal_id="missing", expected_proposal_fingerprint="x")
    assert ResolutionExecutor(session).execute(absent).reason_codes == ["PROPOSAL_NOT_FOUND"]
    item = proposal(); row, _ = persist(session, item)
    bad = request(item, row, execution_id="bad")
    bad.expected_proposal_fingerprint = "not-the-persisted-fingerprint"
    assert ResolutionExecutor(session).execute(bad).reason_codes == ["PROPOSAL_FINGERPRINT_MISMATCH"]
    assert counts(session) == (0, 0, 0)


@pytest.mark.parametrize(
    ("approval_changes", "expected"),
    [
        ({"approval_state": "REVOKED"}, "APPROVAL_INELIGIBLE"),
        ({"authorized_action": "REJECT"}, "APPROVAL_ACTION_MISMATCH"),
        ({"target_memory_ids": []}, "APPROVAL_TARGET_MISMATCH"),
        ({"workspace_id": "other"}, "APPROVAL_SCOPE_MISMATCH"),
        ({"evidence_ids": ["missing"]}, "APPROVAL_EVIDENCE_MISSING"),
    ],
)
def test_invalid_persisted_approval_is_rejected(database, approval_changes, expected):
    session, _ = database
    item = proposal(ResolutionAction.COEXIST, target_memory_ids=["target"]); row, approval_id = persist(session, item, approval=True, approval_changes=approval_changes)
    result = ResolutionExecutor(session).execute(request(item, row, approval_id))
    assert result.status == ExecutionStatus.UNAUTHORIZED and result.reason_codes == [expected]
    assert counts(session) == (0, 0, 0)


def test_ordinary_caller_cannot_bypass_persisted_approval(database):
    session, _ = database
    item = proposal(ResolutionAction.REJECT); row, _ = persist(session, item)
    result = ResolutionExecutor(session).execute(request(item, row))
    assert result.status == ExecutionStatus.UNAUTHORIZED and result.reason_codes == ["APPROVAL_REQUIRED"]
    assert counts(session) == (0, 0, 0)


def test_stale_version_temporal_and_status_are_rejected(database):
    session, _ = database
    item = proposal(identifier="stale-version"); row, _ = persist(session, item)
    session.get(Memory, "incoming").version = 9; session.commit()
    assert ResolutionExecutor(session).execute(request(item, row)).reason_codes == ["STALE_MEMORY_VERSION"]
    session.get(Memory, "incoming").version = 1; session.commit()
    item = proposal(identifier="stale-temporal", expected_temporal={"incoming": TemporalExpectation(valid_from=NOW, valid_from_boundary=BoundaryKind.KNOWN, valid_until_boundary=BoundaryKind.UNBOUNDED)})
    row, _ = persist(session, item)
    session.get(Memory, "incoming").valid_from = datetime(2027, 1, 1, tzinfo=UTC); session.commit()
    assert ResolutionExecutor(session).execute(request(item, row, execution_id="temporal")).reason_codes == ["STALE_TEMPORAL_BOUNDARY"]
    session.get(Memory, "incoming").valid_from = NOW; session.get(Memory, "incoming").version = 1; session.get(Memory, "incoming").status = MemoryStatus.ACTIVE; session.commit()
    assert ResolutionExecutor(session).execute(request(item, row, execution_id="status")).reason_codes == ["STALE_LIFECYCLE_STATUS"]


def test_legacy_temporal_replace_cannot_execute(database):
    session, _ = database
    session.get(Memory, "target").additional_metadata = {}
    session.commit()
    item = proposal(ResolutionAction.REPLACE); row, approval_id = persist(session, item, approval=True)
    result = ResolutionExecutor(session).execute(request(item, row, approval_id))
    assert result.reason_codes == ["LEGACY_TEMPORAL_BOUNDARY"]
    assert counts(session) == (0, 0, 0)


def test_invalid_authorized_modify_has_no_mutation(database):
    session, _ = database
    item = proposal(ResolutionAction.MODIFY)
    item.changes[0].expected = "unexpected"
    row, approval_id = persist(session, item, approval=True)
    result = ResolutionExecutor(session).execute(request(item, row, approval_id))
    assert result.status == ExecutionStatus.PRECONDITION_FAILED and result.reason_codes == ["INVALID_OBJECT_TYPE_REFINEMENT"]
    assert counts(session) == (0, 0, 0)
    assert session.get(Memory, "incoming").status == MemoryStatus.PENDING_VERIFICATION


def test_execution_identity_conflict_and_transaction_failure_rollback(database, monkeypatch):
    session, _ = database
    item = proposal(); row, _ = persist(session, item)
    assert ResolutionExecutor(session).execute(request(item, row)).status == ExecutionStatus.DEFERRED
    assert ResolutionExecutor(session).execute(request(item, row, execution_id="execution")).status == ExecutionStatus.ALREADY_APPLIED
    conflicting = request(item, row, execution_id="execution")
    conflicting.expected_proposal_fingerprint = "different"
    assert ResolutionExecutor(session).execute(conflicting).reason_codes == ["EXECUTION_ID_PAYLOAD_CONFLICT"]
    item = proposal(identifier="rollback"); row, _ = persist(session, item)
    original = session.flush
    def explode():
        raise RuntimeError("synthetic transaction failure")
    monkeypatch.setattr(session, "flush", explode)
    with pytest.raises(RuntimeError, match="synthetic transaction failure"):
        ResolutionExecutor(session).execute(request(item, row, execution_id="rollback"))
    monkeypatch.setattr(session, "flush", original)
    assert counts(session) == (1, 1, 1)
