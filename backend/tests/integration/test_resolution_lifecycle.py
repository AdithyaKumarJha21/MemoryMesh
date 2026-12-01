from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.enums import ConflictStatus, MemoryStatus, ResolutionAction, SourceType
from app.models.records import AuditEvent, Conflict, DecisionAffectedMemory, Entity, Evidence, Memory, MemoryVersion, ResolutionApproval, ResolutionDecision, ResolutionExecution, Source
from app.schemas.execution import ExecutionRequest, ExecutionStatus
from app.schemas.proposal import ExecutableProposal
from app.services.resolution.authorization import ApprovalProvider
from app.services.resolution.executor import ResolutionExecutor
from app.services.resolution.proposals import ProposalRepository


NOW = datetime(2026, 1, 1, tzinfo=UTC)
PAST = datetime(2025, 1, 1, tzinfo=UTC)
FUTURE = datetime(2027, 1, 1, tzinfo=UTC)


def memory(identifier, value, *, context=None, status=MemoryStatus.PENDING_VERIFICATION, start=NOW, end=None, predicate="runtime_version", metadata=None):
    return Memory(
        id=identifier, entity_id="entity", workspace_id="default", raw_statement=f"Server uses {value}",
        predicate=predicate, object_value=value, context_json={} if context is None else context,
        context_key=";".join(f"{key}={value}" for key, value in sorted((context or {}).items())), status=status,
        valid_from=start, valid_until=end,
        additional_metadata=metadata if metadata is not None else {"valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED" if end is None else "KNOWN"},
    )


@pytest.fixture()
def database(tmp_path, monkeypatch):
    path = tmp_path / "lifecycle.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path.as_posix()}")
    command.upgrade(Config(str(Path(__file__).parents[2] / "alembic.ini")), "head")
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    with Session(engine, expire_on_commit=False) as session:
        session.add_all([
            Entity(id="entity", canonical_name="Server", normalized_name="server", entity_type="system"),
            Source(id="source", name="synthetic lifecycle evidence", source_type=SourceType.MANUAL_REVIEW),
        ])
        session.commit()
        yield session, engine
    engine.dispose()


def prepare(session, action, incoming, targets=(), identifier="proposal", *, evidence=True):
    session.add_all([incoming, *targets])
    session.flush()
    if evidence:
        session.add(Evidence(id=f"evidence-{identifier}", memory_id=incoming.id, source_id="source", evidence_text="synthetic supporting evidence"))
    session.commit()
    evidence_ids = [f"evidence-{identifier}"] if evidence else []
    proposal = ExecutableProposal(
        proposal_id=identifier, incoming_memory_id=incoming.id, action=action,
        target_memory_ids=[target.id for target in targets],
        expected_versions={memory.id: memory.version for memory in [incoming, *targets]},
        expected_statuses={memory.id: memory.status.value for memory in [incoming, *targets]},
        evidence_ids=evidence_ids, reference_at=NOW,
    )
    row = ProposalRepository(session).save(proposal, "default")
    session.flush()
    approval = ResolutionApproval(
        approval_id=f"approval-{identifier}", workspace_id="default", incoming_memory_id=incoming.id,
        target_memory_ids=proposal.target_memory_ids, authorized_action=action.value, origin="LOCAL_OPERATOR_REVIEW",
        trusted_actor="SYNTHETIC_FIXTURE", evidence_ids=evidence_ids, rationale="Synthetic explicit approval for this exact proposal.",
        proposal_fingerprint=row.fingerprint, approval_state="APPROVED",
    )
    ApprovalProvider(session).create_local_review(approval)
    session.commit()
    return proposal, row, approval.approval_id


def execute(session, proposal, row, approval_id, execution_id="execution"):
    return ResolutionExecutor(session).execute(ExecutionRequest(
        execution_id=execution_id, proposal_id=proposal.proposal_id,
        expected_proposal_fingerprint=row.fingerprint, approval_id=approval_id,
    ))


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [(NOW, None, MemoryStatus.ACTIVE), (FUTURE, None, MemoryStatus.SCHEDULED), (PAST, datetime(2025, 6, 1, tzinfo=UTC), MemoryStatus.EXPIRED)],
)
def test_insert_new_applies_current_future_and_historical_lifecycle(database, start, end, expected):
    session, engine = database
    incoming = memory("incoming", "Python 3.12", context={"environment": "production"}, start=start, end=end)
    proposal, row, approval_id = prepare(session, ResolutionAction.INSERT_NEW, incoming, identifier=f"insert-{expected.value}")
    result = execute(session, proposal, row, approval_id)
    assert result.status == ExecutionStatus.APPLIED
    session.close()
    with Session(engine) as fresh:
        saved = fresh.get(Memory, "incoming")
        assert saved.status == expected and saved.version == 2
        assert fresh.query(MemoryVersion).filter_by(memory_id="incoming", version=2).one().status == expected
        assert fresh.query(ResolutionDecision).one().resolution_action == ResolutionAction.INSERT_NEW
        assert fresh.query(DecisionAffectedMemory).filter_by(memory_id="incoming", role="INCOMING").count() == 1
        assert fresh.query(AuditEvent).one().action == "RESOLUTION_INSERT_NEW"
        assert fresh.query(ResolutionExecution).one().status == "APPLIED"


def test_insert_new_rejects_ambiguous_time_and_new_incompatible_authoritative_fact(database):
    session, _ = database
    ambiguous = memory("incoming", "Python 3.12", context={"environment": "production"}, start=None, metadata={"valid_from_boundary": "UNKNOWN", "valid_until_boundary": "UNBOUNDED"})
    proposal, row, approval_id = prepare(session, ResolutionAction.INSERT_NEW, ambiguous, identifier="ambiguous")
    assert execute(session, proposal, row, approval_id).reason_codes == ["TEMPORAL_AMBIGUITY"]
    assert session.get(Memory, "incoming").status == MemoryStatus.PENDING_VERIFICATION
    incoming = memory("incoming-2", "Python 3.12", context={"environment": "production"})
    existing = memory("existing", "Python 3.10", context={"environment": "production"}, status=MemoryStatus.ACTIVE)
    proposal, row, approval_id = prepare(session, ResolutionAction.INSERT_NEW, incoming, [existing], "stale-insert")
    assert execute(session, proposal, row, approval_id, "stale").reason_codes == ["NEW_INCOMPATIBLE_AUTHORITATIVE_FACT"]
    assert session.get(Memory, "incoming-2").status == MemoryStatus.PENDING_VERIFICATION


@pytest.mark.parametrize(
    ("predicate", "incoming_context", "target_context", "incoming_start", "incoming_end", "target_start", "target_end"),
    [
        ("runtime_version", {"environment": "development"}, {"environment": "production"}, NOW, None, NOW, None),
        ("runtime_version", {"environment": "production"}, {"environment": "production"}, PAST, datetime(2025, 6, 1, tzinfo=UTC), NOW, None),
        ("installed_software", {"environment": "production"}, {"environment": "production"}, NOW, None, NOW, None),
    ],
)
def test_coexist_preserves_compatible_memories(database, predicate, incoming_context, target_context, incoming_start, incoming_end, target_start, target_end):
    session, engine = database
    incoming = memory("incoming", "Python 3.12", predicate=predicate, context=incoming_context, start=incoming_start, end=incoming_end)
    target = memory("target", "Python 3.10", predicate=predicate, context=target_context, start=target_start, end=target_end, status=MemoryStatus.ACTIVE)
    proposal, row, approval_id = prepare(session, ResolutionAction.COEXIST, incoming, [target], f"coexist-{predicate}-{incoming_context}")
    assert execute(session, proposal, row, approval_id).status == ExecutionStatus.APPLIED
    session.close()
    with Session(engine) as fresh:
        assert fresh.get(Memory, "incoming").status in {MemoryStatus.ACTIVE, MemoryStatus.EXPIRED}
        assert fresh.get(Memory, "target").status == MemoryStatus.ACTIVE
        assert fresh.query(ResolutionDecision).one().resolution_action == ResolutionAction.COEXIST
        assert fresh.query(DecisionAffectedMemory).count() == 2
        assert fresh.query(AuditEvent).one().action == "RESOLUTION_COEXIST"


@pytest.mark.parametrize(
    ("incoming_context", "target_context"),
    [({}, {"environment": "production"}), ({"environment": "production"}, {"environment": "production"})],
)
def test_coexist_refuses_missing_context_or_overlapping_single_value(database, incoming_context, target_context):
    session, _ = database
    incoming = memory("incoming", "Python 3.12", context=incoming_context)
    target = memory("target", "Python 3.10", context=target_context, status=MemoryStatus.ACTIVE)
    proposal, row, approval_id = prepare(session, ResolutionAction.COEXIST, incoming, [target], f"bad-coexist-{bool(incoming_context)}")
    result = execute(session, proposal, row, approval_id)
    assert result.reason_codes == ["COEXISTENCE_NOT_ESTABLISHED"]
    assert session.get(Memory, "incoming").status == MemoryStatus.PENDING_VERIFICATION
    assert session.query(ResolutionDecision).count() == 0


def test_reject_preserves_statement_evidence_authoritative_memory_and_unrelated_conflict(database):
    session, engine = database
    incoming = memory("incoming", "Python 3.9", context={"environment": "production"})
    authoritative = memory("authoritative", "Python 3.12", context={"environment": "production"}, status=MemoryStatus.ACTIVE)
    unrelated = memory("unrelated", "Python 3.11", context={"environment": "development"}, status=MemoryStatus.ACTIVE)
    proposal, row, approval_id = prepare(session, ResolutionAction.REJECT, incoming, [authoritative, unrelated], "reject")
    session.add(Conflict(memory_a_id="authoritative", memory_b_id="unrelated", conflict_type="fixture", conflict_status=ConflictStatus.OPEN))
    session.commit()
    original = incoming.raw_statement
    assert execute(session, proposal, row, approval_id).status == ExecutionStatus.APPLIED
    session.close()
    with Session(engine) as fresh:
        rejected = fresh.get(Memory, "incoming")
        assert rejected.status == MemoryStatus.REJECTED and rejected.raw_statement == original and rejected.version == 2
        assert fresh.query(Evidence).filter_by(memory_id="incoming").one().evidence_text == "synthetic supporting evidence"
        assert fresh.get(Memory, "authoritative").status == MemoryStatus.ACTIVE
        assert fresh.query(Conflict).one().conflict_status == ConflictStatus.OPEN
        assert fresh.query(MemoryVersion).filter_by(memory_id="incoming", version=2).one().status == MemoryStatus.REJECTED
        assert fresh.query(ResolutionDecision).one().decision_reason.startswith("Synthetic explicit approval")
        assert fresh.query(AuditEvent).one().action == "RESOLUTION_REJECT"


def test_lifecycle_authorization_staleness_replay_and_rollback(database, monkeypatch):
    session, engine = database
    incoming = memory("incoming", "Python 3.12", context={"environment": "production"})
    proposal, row, approval_id = prepare(session, ResolutionAction.INSERT_NEW, incoming, identifier="replay")
    assert execute(session, proposal, row, None, "unauthorized").status == ExecutionStatus.UNAUTHORIZED
    session.get(Memory, "incoming").version = 9; session.commit()
    assert execute(session, proposal, row, approval_id, "stale").reason_codes == ["STALE_MEMORY_VERSION"]
    session.get(Memory, "incoming").version = 1; session.commit()
    assert execute(session, proposal, row, approval_id, "replay").status == ExecutionStatus.APPLIED
    assert execute(session, proposal, row, approval_id, "replay").status == ExecutionStatus.ALREADY_APPLIED
    original = session.flush
    second = memory("second", "Python 3.13", context={"environment": "development"})
    second_proposal, second_row, second_approval = prepare(session, ResolutionAction.INSERT_NEW, second, identifier="rollback")
    def fail_flush():
        raise RuntimeError("synthetic lifecycle rollback")
    monkeypatch.setattr(session, "flush", fail_flush)
    with pytest.raises(RuntimeError, match="synthetic lifecycle rollback"):
        execute(session, second_proposal, second_row, second_approval, "rollback")
    monkeypatch.setattr(session, "flush", original)
    session.close()
    with Session(engine) as fresh:
        assert fresh.get(Memory, "incoming").status == MemoryStatus.ACTIVE
        assert fresh.get(Memory, "second").status == MemoryStatus.PENDING_VERIFICATION
        assert fresh.query(ResolutionExecution).filter_by(execution_id="rollback").count() == 0
        assert fresh.query(ResolutionDecision).count() == 1
