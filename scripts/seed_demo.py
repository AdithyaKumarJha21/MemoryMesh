"""Create an isolated, clearly synthetic MemoryMesh demonstration database.

Usage: python scripts/seed_demo.py [--reset]
The script never touches data/memorymesh.db; it uses data/demo_memorymesh.db.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.models.enums import MemoryStatus, ResolutionAction, SourceType
from app.models.records import Entity, Evidence, Memory, ResolutionApproval, Source
from app.schemas.execution import ExecutionRequest
from app.schemas.proposal import Change, ExecutableProposal
from app.services.resolution.authorization import ApprovalProvider
from app.services.resolution.executor import ResolutionExecutor
from app.services.resolution.proposals import ProposalRepository
from app.services.memory_pipeline import MemoryPipeline

DB = ROOT / "data" / "demo_memorymesh.db"
NOW = datetime(2026, 6, 1, tzinfo=UTC)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="delete only the dedicated demo database")
    args = parser.parse_args()
    DB.parent.mkdir(exist_ok=True)
    if DB.exists() and not args.reset:
        raise SystemExit(f"{DB} already exists; pass --reset to recreate this dedicated demo database")
    if args.reset and DB.exists(): DB.unlink()
    url = f"sqlite:///{DB.as_posix()}"
    os.environ["DATABASE_URL"] = url
    alembic = Config(str(ROOT / "backend" / "alembic.ini"))
    command.upgrade(alembic, "head")
    engine = create_engine(url)
    with Session(engine) as session:
        session.add(Entity(id="demo-server", workspace_id="demo", canonical_name="Server A", normalized_name="server a", entity_type="system"))
        session.add_all([
            Source(id="demo-verified", name="DEMO_VERIFIED_RECORD", source_type=SourceType.VERIFIED_RECORD, verification_status="VERIFIED", declared_reliability=.9, reference="synthetic fixture"),
            Source(id="demo-user", name="DEMO_USER_ASSERTION", source_type=SourceType.USER_INPUT, verification_status="UNKNOWN", reference="synthetic fixture"),
        ])
        session.commit()
        pipeline = MemoryPipeline(session)
        base = pipeline.process("Server A uses Python 3.10 in production", "DEMO_VERIFIED_RECORD", workspace_id="demo", idempotency_key="demo-base", structured={"entity_name": "Server A", "entity_type": "system", "predicate": "runtime_version", "object_value": "Python 3.10", "context": {"environment": "production"}, "valid_from": datetime(2025, 1, 1, tzinfo=UTC), "valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED"}, reference_at=NOW)
        replacement = pipeline.process("Server A migrated to Python 3.12 on 2026-06-01 in production", "DEMO_VERIFIED_RECORD", workspace_id="demo", idempotency_key="demo-replacement", structured={"entity_name": "Server A", "entity_type": "system", "predicate": "runtime_version", "object_value": "Python 3.12", "context": {"environment": "production"}, "valid_from": NOW, "valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED", "intent": "MIGRATION"}, reference_at=NOW)
        coexist = pipeline.process("Server A uses Python 3.12 in development", "DEMO_VERIFIED_RECORD", workspace_id="demo", idempotency_key="demo-development", structured={"entity_name": "Server A", "entity_type": "system", "predicate": "runtime_version", "object_value": "Python 3.12", "context": {"environment": "development"}, "valid_from": NOW, "valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED"}, reference_at=NOW)
        future = pipeline.process("Server A enables feature 2.0 starting 2027-01-01", "DEMO_VERIFIED_RECORD", workspace_id="demo", idempotency_key="demo-future", structured={"entity_name": "Server A", "entity_type": "system", "predicate": "enabled_feature", "object_value": "feature 2.0", "context": {"environment": "production"}, "valid_from": datetime(2027, 1, 1, tzinfo=UTC), "valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED"}, reference_at=NOW)
        duplicate = pipeline.process("Server A uses Python 3.12 in production", "DEMO_VERIFIED_RECORD", workspace_id="demo", idempotency_key="demo-duplicate", structured={"entity_name": "Server A", "entity_type": "system", "predicate": "runtime_version", "object_value": "Python 3.12", "context": {"environment": "production"}, "valid_from": NOW, "valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED"}, reference_at=NOW)
        conflict = pipeline.process("Server A uses Python 3.9 in production", "DEMO_USER_ASSERTION", workspace_id="demo", idempotency_key="demo-conflict", structured={"entity_name": "Server A", "entity_type": "system", "predicate": "runtime_version", "object_value": "Python 3.9", "context": {"environment": "production"}, "valid_from": NOW, "valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED"}, reference_at=NOW)
        current_id = replacement.incoming_memory_id
        review = Memory(id="demo-review", entity_id="demo-server", workspace_id="demo", raw_statement="Server A uses Python 3.12 (review refinement)", predicate="runtime_version", object_value="Python 3.12", context_json={"environment": "production"}, context_key="environment=production", status=MemoryStatus.PENDING_VERIFICATION, valid_from=NOW, additional_metadata={"valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED"})
        rejected = Memory(id="demo-rejected", entity_id="demo-server", workspace_id="demo", raw_statement="Server A uses Python 2.7", predicate="runtime_version", object_value="Python 2.7", context_json={"environment": "production"}, context_key="environment=production", status=MemoryStatus.PENDING_VERIFICATION, valid_from=NOW, additional_metadata={"valid_from_boundary": "KNOWN", "valid_until_boundary": "UNBOUNDED"})
        session.add_all([review, rejected]); session.flush(); session.add_all([Evidence(id="demo-review-evidence", memory_id=review.id, source_id="demo-verified", evidence_text="SYNTHETIC TRUSTED REVIEW evidence"), Evidence(id="demo-reject-evidence", memory_id=rejected.id, source_id="demo-verified", evidence_text="SYNTHETIC TRUSTED REJECTION evidence")]); session.commit()
        def reviewed(incoming, action, target_ids, changes, evidence_id, name):
            proposal = ExecutableProposal(proposal_id=f"demo-{name}", incoming_memory_id=incoming, action=action, target_memory_ids=target_ids, expected_versions={incoming: 1, **({target_ids[0]: session.get(Memory, target_ids[0]).version} if target_ids else {})}, expected_statuses={incoming: "PENDING_VERIFICATION", **({target_ids[0]: session.get(Memory, target_ids[0]).status.value} if target_ids else {})}, evidence_ids=[evidence_id], reference_at=NOW, changes=changes)
            row = ProposalRepository(session).save(proposal, "demo"); session.flush(); approval = ResolutionApproval(approval_id=f"approval-{name}", workspace_id="demo", incoming_memory_id=incoming, target_memory_ids=target_ids, authorized_action=action.value, origin="LOCAL_OPERATOR_REVIEW", trusted_actor="DEMO_LOCAL_OPERATOR", evidence_ids=[evidence_id], rationale="SYNTHETIC TRUSTED REVIEW: exact proposal approved for demo.", proposal_fingerprint=row.fingerprint, approval_state="APPROVED"); ApprovalProvider(session).create_local_review(approval); session.commit(); return ResolutionExecutor(session).execute(ExecutionRequest(execution_id=f"execution-{name}", proposal_id=proposal.proposal_id, expected_proposal_fingerprint=row.fingerprint, approval_id=approval.approval_id)).model_dump(mode="json")
        modify = reviewed(review.id, ResolutionAction.MODIFY, [current_id], [Change(field="object_type", expected=None, replacement="runtime")], "demo-review-evidence", "modify")
        reject = reviewed(rejected.id, ResolutionAction.REJECT, [], [], "demo-reject-evidence", "reject")
        duplicate_memory = session.get(Memory, duplicate.incoming_memory_id)
        duplicate_evidence = session.scalar(select(Evidence).where(Evidence.memory_id == duplicate_memory.id))
        merge = reviewed(duplicate_memory.id, ResolutionAction.MERGE_DUPLICATE, [current_id], [], duplicate_evidence.id, "merge")
        print({"database": str(DB), "base": base.model_dump(mode="json"), "replacement": replacement.model_dump(mode="json"), "coexist": coexist.model_dump(mode="json"), "future": future.model_dump(mode="json"), "duplicate": duplicate.model_dump(mode="json"), "merge": merge, "untrusted_conflict": conflict.model_dump(mode="json"), "modify": modify, "reject": reject})
    engine.dispose()


if __name__ == "__main__": main()
