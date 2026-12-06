from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.enums import MemoryStatus, ResolutionAction, SourceType
from app.models.records import Entity, Evidence, Memory, ResolutionApproval, ResolutionDecision, Source
from app.schemas.proposal import Change, ExecutableProposal
from app.services.contradiction.engine import ContradictionEngine
from app.services.contradiction.nli import NliUnavailableError
from app.services.memory_pipeline import MemoryPipeline
from app.services.resolution.authorization import ApprovalProvider
from app.services.resolution.proposals import ProposalRepository


NOW = datetime(2026, 1, 1, tzinfo=UTC)


class FixtureEmbeddings:
    """Deterministic synthetic embedding service; no model claim is made."""
    model_name = "synthetic-fixture-embedding"

    def persist(self, session, memory):
        memory.embedding_vector = [1.0, 0.0]
        memory.embedding_model = self.model_name
        memory.embedding_dimension = 2
        session.commit()
        return memory

    def embed(self, _text):
        return [1.0, 0.0]


class UnavailableEmbeddings(FixtureEmbeddings):
    def embed(self, _text):
        raise RuntimeError("synthetic unavailable embedding model")


class UnavailableNli:
    def predict(self, *_args):
        raise NliUnavailableError("synthetic unavailable NLI model")


class FailingExecutor:
    def execute(self, _request):
        raise RuntimeError("synthetic execution failure")


@pytest.fixture()
def database(tmp_path, monkeypatch):
    path = tmp_path / "pipeline.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path.as_posix()}")
    command.upgrade(Config(str(Path(__file__).parents[2] / "alembic.ini")), "head")
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    with Session(engine, expire_on_commit=False) as session:
        session.add_all([
            Source(id="verified", name="verified fixture", source_type=SourceType.VERIFIED_RECORD, verification_status="VERIFIED"),
            Source(id="untrusted", name="ordinary fixture", source_type=SourceType.USER_INPUT, verification_status="UNKNOWN"),
            Entity(id="server", workspace_id="default", canonical_name="Server", normalized_name="server", entity_type="system"),
            Entity(id="other-server", workspace_id="other", canonical_name="Server", normalized_name="server", entity_type="system"),
        ])
        session.commit()
        yield session, engine
    engine.dispose()


def pipeline(session, **kwargs):
    return MemoryPipeline(
        session, embeddings=kwargs.pop("embeddings", FixtureEmbeddings()),
        contradiction=kwargs.pop("contradiction", ContradictionEngine(nli=UnavailableNli())), **kwargs,
    )


def existing(identifier, value="Python 3.10", *, workspace="default", context=None, start=datetime(2025, 1, 1, tzinfo=UTC), status=MemoryStatus.ACTIVE):
    return Memory(
        id=identifier, entity_id="server" if workspace == "default" else "other-server", workspace_id=workspace,
        raw_statement=f"Server uses {value}", predicate="runtime_version", object_value=value,
        context_json=context or {"environment": "production"}, context_key=f"environment={(context or {'environment': 'production'})['environment']}",
        status=status, valid_from=start,
        additional_metadata={"valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED"},
    )


def ingest_kwargs(value="Python 3.12", *, valid_from=NOW, context=None, boundary="KNOWN", intent="ASSERTION"):
    return dict(
        statement=f"Server uses {value}", structured={"entity_name": "Server", "entity_type": "system", "predicate": "runtime_version", "object_value": value,
        "context": context or {"environment": "production"}, "valid_from": valid_from,
        "valid_from_boundary": boundary, "valid_until_boundary": "UNBOUNDED", "intent": intent},
    )


def test_verified_new_fact_auto_executes_and_replay_is_idempotent(database):
    session, engine = database
    values = ingest_kwargs()
    first = pipeline(session).process(**values, source_name="verified fixture", idempotency_key="new", reference_at=NOW)
    assert first.proposed_action == ResolutionAction.INSERT_NEW
    assert first.executed_action == ResolutionAction.INSERT_NEW
    assert first.authorization_outcome == "INTERNAL_POLICY_APPROVED"
    assert session.get(Memory, first.incoming_memory_id).status == MemoryStatus.ACTIVE
    again = pipeline(session).process(**values, source_name="verified fixture", idempotency_key="new", reference_at=NOW)
    assert again.replayed and again.execution_status == "ALREADY_APPLIED"
    assert session.query(ResolutionDecision).count() == 1
    session.close()
    with Session(engine) as reopened:
        assert ProposalRepository(reopened).get(first.persisted_proposal_id).fingerprint()
        assert reopened.query(ResolutionApproval).count() == 1


def test_ordinary_new_fact_and_contradiction_defer_without_self_authorization(database):
    session, _ = database
    deferred = pipeline(session).process(**ingest_kwargs(), source_name="ordinary fixture", idempotency_key="ordinary", reference_at=NOW)
    assert deferred.proposed_action == ResolutionAction.DEFER_FOR_REVIEW
    assert deferred.authorization_outcome == "DEFERRED_PENDING_TRUSTED_REVIEW"
    session.add(existing("authoritative")); session.commit()
    conflict = pipeline(session).process(**ingest_kwargs("Python 3.9"), source_name="ordinary fixture", idempotency_key="conflict", reference_at=NOW)
    assert conflict.proposed_action == ResolutionAction.DEFER_FOR_REVIEW
    assert session.get(Memory, "authoritative").status == MemoryStatus.ACTIVE


def test_verified_compatible_and_replacement_actions_execute(database):
    session, _ = database
    session.add(existing("development", context={"environment": "development"}))
    session.commit()
    compatible = pipeline(session).process(**ingest_kwargs(context={"environment": "production"}), source_name="verified fixture", idempotency_key="coexist", reference_at=NOW)
    assert compatible.proposed_action == ResolutionAction.COEXIST and compatible.executed_action == ResolutionAction.COEXIST
    session.add(existing("replace-target", value="Python 3.10", context={"environment": "staging"}))
    session.commit()
    replaced = pipeline(session).process(
        **ingest_kwargs(context={"environment": "staging"}, intent="MIGRATION"),
        source_name="verified fixture", idempotency_key="replace", reference_at=NOW,
    )
    assert replaced.proposed_action == ResolutionAction.REPLACE and replaced.executed_action == ResolutionAction.REPLACE
    assert session.get(Memory, "replace-target").status == MemoryStatus.SUPERSEDED


def test_ambiguous_temporal_fact_and_model_unavailability_are_truthful(database):
    session, _ = database
    ambiguous = pipeline(session).process(**ingest_kwargs(valid_from=None, boundary="UNKNOWN"), source_name="verified fixture", idempotency_key="ambiguous", reference_at=NOW)
    assert ambiguous.processing_status.value == "EXECUTION_FAILED"
    assert session.get(Memory, ambiguous.incoming_memory_id).status == MemoryStatus.PENDING_VERIFICATION
    unavailable = pipeline(session, embeddings=UnavailableEmbeddings()).process(**ingest_kwargs(context={"environment": "development"}), source_name="ordinary fixture", idempotency_key="unavailable", reference_at=NOW)
    assert not unavailable.model_availability["embedding"]
    assert any("embedding unavailable" in warning for warning in unavailable.warnings)


def test_duplicate_incorporation_and_workspace_isolation(database):
    session, _ = database
    session.add_all([existing("duplicate"), existing("other", workspace="other", value="Python 2.7")]); session.commit()
    duplicate_start = datetime(2025, 1, 1, tzinfo=UTC)
    result = pipeline(session).process(**ingest_kwargs("Python 3.10", valid_from=duplicate_start), source_name="verified fixture", idempotency_key="duplicate", reference_at=NOW)
    assert result.proposed_action == ResolutionAction.MERGE_DUPLICATE and result.executed_action == ResolutionAction.MERGE_DUPLICATE
    repeated = pipeline(session).process(**ingest_kwargs("Python 3.10", valid_from=duplicate_start), source_name="verified fixture", idempotency_key="duplicate", reference_at=NOW)
    assert repeated.processing_status.value == "PROCESSED" and repeated.execution_status == "ALREADY_APPLIED"
    isolated = pipeline(session).process(**ingest_kwargs("Python 3.11", context={"environment": "testing"}), source_name="verified fixture", workspace_id="isolated", idempotency_key="isolated", reference_at=NOW)
    assert "other" not in isolated.affected_memory_ids


@pytest.mark.parametrize("action", [ResolutionAction.MODIFY, ResolutionAction.REJECT])
def test_local_review_continuation_executes_exact_persisted_proposal(database, action):
    session, _ = database
    target = existing("target", value="Python 3.12")
    incoming = existing("incoming", value="Python 3.12", status=MemoryStatus.PENDING_VERIFICATION)
    session.add_all([target, incoming]); session.flush()
    session.add(Evidence(id="review-evidence", memory_id="incoming", source_id="verified", evidence_text="synthetic trusted-review evidence")); session.commit()
    proposal = ExecutableProposal(
        proposal_id=f"review-{action.value}", incoming_memory_id="incoming", action=action,
        target_memory_ids=["target"] if action == ResolutionAction.MODIFY else [],
        expected_versions={"incoming": 1, **({"target": 1} if action == ResolutionAction.MODIFY else {})},
        expected_statuses={"incoming": "PENDING_VERIFICATION", **({"target": "ACTIVE"} if action == ResolutionAction.MODIFY else {})},
        evidence_ids=["review-evidence"], reference_at=NOW,
        changes=[Change(field="object_type", expected=None, replacement="runtime")] if action == ResolutionAction.MODIFY else [],
    )
    row = ProposalRepository(session).save(proposal, "default"); session.flush()
    approval = ResolutionApproval(approval_id=f"review-approval-{action.value}", workspace_id="default", incoming_memory_id="incoming", target_memory_ids=proposal.target_memory_ids, authorized_action=action.value, origin="LOCAL_OPERATOR_REVIEW", trusted_actor="SYNTHETIC_OPERATOR", evidence_ids=["review-evidence"], rationale="Synthetic local operator approval of this exact proposal.", proposal_fingerprint=row.fingerprint, approval_state="APPROVED")
    ApprovalProvider(session).create_local_review(approval); session.commit()
    outcome = pipeline(session).continue_local_review(proposal.proposal_id, approval.approval_id)
    assert outcome.status.value == "APPLIED"
    if action == ResolutionAction.MODIFY:
        assert session.get(Memory, "target").object_type == "runtime"
    else:
        assert session.get(Memory, "incoming").status == MemoryStatus.REJECTED


def test_stale_review_approval_and_execution_exception_do_not_claim_success(database):
    session, _ = database
    incoming = existing("stale-incoming", status=MemoryStatus.PENDING_VERIFICATION)
    session.add(incoming); session.flush()
    session.add(Evidence(id="stale-evidence", memory_id=incoming.id, source_id="verified", evidence_text="synthetic stale approval evidence"))
    proposal = ExecutableProposal(proposal_id="stale-proposal", incoming_memory_id=incoming.id, action=ResolutionAction.REJECT, expected_versions={incoming.id: 1}, expected_statuses={incoming.id: "PENDING_VERIFICATION"}, evidence_ids=["stale-evidence"], reference_at=NOW)
    row = ProposalRepository(session).save(proposal, "default"); session.flush()
    approval = ResolutionApproval(approval_id="stale-approval", workspace_id="default", incoming_memory_id=incoming.id, target_memory_ids=[], authorized_action="REJECT", origin="LOCAL_OPERATOR_REVIEW", trusted_actor="SYNTHETIC_OPERATOR", evidence_ids=["stale-evidence"], rationale="Synthetic stale approval.", proposal_fingerprint=row.fingerprint, approval_state="APPROVED")
    ApprovalProvider(session).create_local_review(approval); session.commit()
    approval.revoked_at = NOW; session.commit()
    refused = pipeline(session).continue_local_review(proposal.proposal_id, approval.approval_id, "new-review-execution")
    assert refused.status.value == "UNAUTHORIZED"


def test_execution_exception_never_claims_a_committed_action(database):
    session, _ = database
    result = pipeline(session, executor=FailingExecutor()).process(
        **ingest_kwargs(), source_name="verified fixture", idempotency_key="executor-failure", reference_at=NOW,
    )
    assert result.processing_status.value == "EXECUTION_FAILED"
    assert result.executed_action is None and result.execution_status == "FAILED"
    assert session.query(ResolutionDecision).count() == 0
