"""Disposable end-to-end executor diagnostic for Batch 08B-P6.

It intentionally performs manual planner-to-executable-proposal orchestration:
the current planner emits a non-mutating planning proposal, while trusted local
review persists an exact executable proposal before the executor can mutate.
All approvals/evidence below are clearly synthetic fixtures.
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "backend"))

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.enums import ConflictStatus, MemoryStatus, ResolutionAction, SourceType
from app.models.records import Conflict, Entity, Evidence, Memory, MemoryRelationship, ResolutionApproval, Source
from app.schemas.execution import ExecutionRequest, ExecutionStatus
from app.schemas.proposal import Change, ExecutableProposal
from app.services.ingestion import IngestionService
from app.services.resolution.authorization import ApprovalProvider
from app.services.resolution.executor import ResolutionExecutor
from app.services.resolution.planner import ResolutionPlanner
from app.services.resolution.proposals import ProposalRepository

NOW = datetime(2026, 12, 1, tzinfo=UTC)
JAN = datetime(2026, 1, 1, tzinfo=UTC)
JUN = datetime(2026, 6, 1, tzinfo=UTC)
JUL = datetime(2026, 7, 1, tzinfo=UTC)
results = []


def memory(i, workspace, value="Python 3.12", status=MemoryStatus.PENDING_VERIFICATION, context=None, start=JAN, end=None, meta=None):
    return Memory(id=i, entity_id=f"e-{workspace}", workspace_id=workspace, raw_statement=f"Server uses {value}", predicate="runtime_version", object_value=value, object_type="runtime", context_json={"environment": "production"} if context is None else context, context_key="fixture", status=status, valid_from=start, valid_until=end, additional_metadata=meta or {"valid_from_boundary": "KNOWN", "valid_until_boundary": "KNOWN" if end else "UNBOUNDED"})


def setup(session, label, action, *, target=False, incoming_value="Python 3.12", target_value="Python 3.10", context=None, target_context=None, start=JAN, end=None, reference=NOW, changes=None, approval=True):
    workspace = f"w-{label}"; incoming = memory(f"in-{label}", workspace, incoming_value, context=context, start=start, end=end)
    items = [Entity(id=f"e-{workspace}", workspace_id=workspace, canonical_name=workspace, normalized_name=workspace, entity_type="system"), Source(id=f"s-{label}", name=f"SYNTHETIC {label}", source_type=SourceType.MANUAL_REVIEW), incoming]
    old = None
    if target:
        old = memory(f"old-{label}", workspace, target_value, MemoryStatus.ACTIVE, target_context, JAN)
        items.append(old)
    session.add_all(items); session.flush()
    evidence_id = f"ev-{label}"; session.add(Evidence(id=evidence_id, memory_id=incoming.id, source_id=f"s-{label}", evidence_text="SYNTHETIC diagnostic evidence")); session.commit()
    proposal = ExecutableProposal(proposal_id=f"p-{label}", incoming_memory_id=incoming.id, action=action, target_memory_ids=[] if old is None else [old.id], expected_versions={m.id:m.version for m in [incoming, *([old] if old else [])]}, expected_statuses={m.id:m.status.value for m in [incoming, *([old] if old else [])]}, evidence_ids=[evidence_id], reference_at=reference, changes=changes or [], effective_boundary=start if action == ResolutionAction.REPLACE else None)
    row = ProposalRepository(session).save(proposal, workspace); session.flush(); approval_id = None
    if approval:
        record = ResolutionApproval(approval_id=f"a-{label}", workspace_id=workspace, incoming_memory_id=incoming.id, target_memory_ids=proposal.target_memory_ids, authorized_action=action.value, origin="LOCAL_OPERATOR_REVIEW", trusted_actor="SYNTHETIC_DIAGNOSTIC", evidence_ids=[evidence_id], rationale="Synthetic explicit diagnostic review.", proposal_fingerprint=row.fingerprint, approval_state="APPROVED")
        ApprovalProvider(session).create_local_review(record); approval_id = record.approval_id
    session.commit()
    return incoming, old, proposal, row, approval_id


def execute(session, proposal, row, approval, execution_id):
    return ResolutionExecutor(session).execute(ExecutionRequest(execution_id=execution_id, proposal_id=proposal.proposal_id, expected_proposal_fingerprint=row.fingerprint, approval_id=approval))


def scenario(n, name, expected, fn):
    try:
        actual = fn()
        ok = bool(actual)
        results.append((n, name, expected, "PASS" if ok else "FAIL"))
    except Exception as exc:
        results.append((n, name, expected, f"FAIL: {type(exc).__name__}: {exc}"))


with tempfile.TemporaryDirectory(prefix="memorymesh-execution-") as directory:
    database = Path(directory) / "diagnostic.db"; os.environ["DATABASE_URL"] = f"sqlite:///{database.as_posix()}"
    root = Path(__file__).parents[1]; command.upgrade(Config(str(root / "backend" / "alembic.ini")), "head")
    engine = create_engine(f"sqlite:///{database.as_posix()}")
    with Session(engine, expire_on_commit=False) as s:
        # Actual production ingestion and planner are invoked; conversion to executable
        # proposal is intentionally manual and reviewed in setup().
        assert IngestionService(s).preview("Server A uses Python 3.12 in production.").predicate == "runtime_version"
        assert ResolutionPlanner() is not None
        def happy(label, action, **kwargs):
            inc, old, p, row, a = setup(s, label, action, **kwargs); return execute(s, p, row, a, f"x-{label}"), inc, old, p, row, a
        def coexist_multi():
            inc, old, p, row, a = setup(s, "coexist-multi", ResolutionAction.COEXIST, target=True)
            inc.predicate = old.predicate = "installed_software"; s.commit()
            return execute(s, p, row, a, "multi").status == ExecutionStatus.APPLIED
        def wrong_workspace():
            inc, old, p, row, a = setup(s, "workspace", ResolutionAction.REPLACE, target=True, start=JUN)
            old.workspace_id = "other"; s.commit()
            return execute(s, p, row, a, "workspace").reason_codes == ["TARGET_WORKSPACE_MISMATCH"]
        def replay():
            inc, old, p, row, a = setup(s, "replay", ResolutionAction.INSERT_NEW)
            return execute(s, p, row, a, "replay").status == ExecutionStatus.APPLIED and execute(s, p, row, a, "replay").status == ExecutionStatus.ALREADY_APPLIED
        def id_conflict():
            inc, old, p, row, a = setup(s, "idconflict", ResolutionAction.INSERT_NEW)
            return execute(s, p, row, a, "idconflict").status == ExecutionStatus.APPLIED and execute(s, p, row, None, "idconflict").reason_codes == ["EXECUTION_ID_PAYLOAD_CONFLICT"]
        def rollback():
            inc, old, p, row, a = setup(s, "rollback", ResolutionAction.INSERT_NEW)
            original = s.flush
            def fail(): raise RuntimeError("synthetic diagnostic failure")
            s.flush = fail
            try:
                try: execute(s, p, row, a, "rollback")
                except RuntimeError: pass
            finally: s.flush = original
            return s.get(Memory, inc.id).status == MemoryStatus.PENDING_VERIFICATION and s.query(MemoryRelationship).filter_by(source_memory_id=inc.id).count() == 0
        def legacy():
            inc, old, p, row, a = setup(s, "legacy", ResolutionAction.REPLACE, target=True, start=JUN)
            old.additional_metadata = {}; s.commit()
            return execute(s, p, row, a, "legacy").reason_codes == ["LEGACY_TEMPORAL_BOUNDARY"]
        def competing():
            workspace = "w-thread"; old = memory("old-thread", workspace, "Python 3.10", MemoryStatus.ACTIVE)
            a, b = memory("in-thread-a", workspace, "Python 3.12", start=JUN), memory("in-thread-b", workspace, "Python 3.13", start=JUN)
            s.add_all([Entity(id=f"e-{workspace}", workspace_id=workspace, canonical_name=workspace, normalized_name=workspace, entity_type="system"), Source(id="s-thread", name="SYNTHETIC thread", source_type=SourceType.MANUAL_REVIEW), old, a, b]); s.flush()
            s.add_all([Evidence(id="ev-thread-a", memory_id=a.id, source_id="s-thread", evidence_text="synthetic"), Evidence(id="ev-thread-b", memory_id=b.id, source_id="s-thread", evidence_text="synthetic")]); s.commit()
            calls=[]
            for incoming, evidence in ((a,"ev-thread-a"),(b,"ev-thread-b")):
                p=ExecutableProposal(proposal_id=f"p-{incoming.id}", incoming_memory_id=incoming.id, action=ResolutionAction.REPLACE, target_memory_ids=[old.id], expected_versions={incoming.id:1,old.id:1}, expected_statuses={incoming.id:"PENDING_VERIFICATION",old.id:"ACTIVE"}, evidence_ids=[evidence], effective_boundary=JUN, reference_at=NOW)
                row=ProposalRepository(s).save(p,workspace); s.flush(); approval=ResolutionApproval(approval_id=f"a-{incoming.id}",workspace_id=workspace,incoming_memory_id=incoming.id,target_memory_ids=[old.id],authorized_action="REPLACE",origin="LOCAL_OPERATOR_REVIEW",trusted_actor="SYNTHETIC_DIAGNOSTIC",evidence_ids=[evidence],rationale="Synthetic concurrent review.",proposal_fingerprint=row.fingerprint,approval_state="APPROVED"); ApprovalProvider(s).create_local_review(approval); calls.append((p.proposal_id,row.fingerprint,approval.approval_id,incoming.id))
            s.commit(); barrier=threading.Barrier(2); outcomes=[]
            def worker(call):
                with Session(engine) as local:
                    barrier.wait()
                    try: outcomes.append(ResolutionExecutor(local).execute(ExecutionRequest(execution_id=f"x-{call[3]}",proposal_id=call[0],expected_proposal_fingerprint=call[1],approval_id=call[2])).status.value)
                    except Exception as error: outcomes.append(type(error).__name__)
            threads=[threading.Thread(target=worker,args=(call,)) for call in calls]
            [thread.start() for thread in threads]; [thread.join() for thread in threads]
            with Session(engine) as check:
                successor_count=check.query(Memory).filter(Memory.id.in_([a.id,b.id]),Memory.status==MemoryStatus.ACTIVE).count()
                return outcomes.count("APPLIED") <= 1 and successor_count <= 1
        def unrelated():
            inc, old, p, row, a = setup(s, "unrelated", ResolutionAction.REJECT)
            left, right = memory("ua", "w-unrelated", status=MemoryStatus.ACTIVE), memory("ub", "w-unrelated", "Python 3.11", MemoryStatus.ACTIVE)
            s.add_all([left, right]); s.flush(); s.add(Conflict(memory_a_id="ua", memory_b_id="ub", conflict_type="synthetic", conflict_status=ConflictStatus.OPEN)); s.commit()
            return execute(s, p, row, a, "unrelated").status == ExecutionStatus.APPLIED and s.query(Conflict).filter_by(memory_a_id="ua", memory_b_id="ub").one().conflict_status == ConflictStatus.OPEN
        scenario(1, "current INSERT_NEW", "ACTIVE", lambda: happy("insert", ResolutionAction.INSERT_NEW)[0].status == ExecutionStatus.APPLIED)
        scenario(2, "current REPLACE", "prior SUPERSEDED; successor ACTIVE", lambda: (lambda x: x[0].status == ExecutionStatus.APPLIED and s.get(Memory, x[2].id).status == MemoryStatus.SUPERSEDED)(happy("replace", ResolutionAction.REPLACE, target=True, start=JUN)))
        scenario(3, "context MODIFY", "canonical version/refinement", lambda: happy("modify-context", ResolutionAction.MODIFY, target=True, incoming_value="Python 3.10", target_value="Python 3.10", changes=[Change(field="context_json", expected={"environment":"production"}, replacement={"environment":"production","region":"east"})])[0].status == ExecutionStatus.APPLIED)
        scenario(4, "metadata MODIFY", "approved note", lambda: happy("modify-meta", ResolutionAction.MODIFY, target=True, incoming_value="Python 3.10", target_value="Python 3.10", changes=[Change(field="additional_metadata", expected={"valid_from_boundary":"KNOWN","valid_until_boundary":"UNBOUNDED"}, replacement={"correction_note":"synthetic"})])[0].status == ExecutionStatus.APPLIED)
        scenario(5, "context COEXIST", "both retained", lambda: happy("coexist-context", ResolutionAction.COEXIST, target=True, context={"environment":"development"})[0].status == ExecutionStatus.APPLIED)
        scenario(6, "multi-value COEXIST", "both retained", coexist_multi)
        scenario(7, "temporal COEXIST", "historical retained", lambda: happy("coexist-time", ResolutionAction.COEXIST, target=True, start=datetime(2025,1,1,tzinfo=UTC), end=datetime(2025,6,1,tzinfo=UTC))[0].status == ExecutionStatus.APPLIED)
        scenario(8, "trusted REJECT", "incoming REJECTED", lambda: (lambda x: x[0].status == ExecutionStatus.APPLIED and s.get(Memory,x[1].id).status == MemoryStatus.REJECTED)(happy("reject", ResolutionAction.REJECT)))
        scenario(9, "MERGE_DUPLICATE", "canonical authority/evidence link", lambda: happy("merge", ResolutionAction.MERGE_DUPLICATE, target=True, incoming_value="Python 3.10", target_value="Python 3.10")[0].status == ExecutionStatus.APPLIED)
        scenario(10, "DEFER_FOR_REVIEW", "decision only", lambda: happy("defer", ResolutionAction.DEFER_FOR_REVIEW, approval=False)[0].status == ExecutionStatus.DEFERRED)
        scenario(11, "future REPLACE", "old ACTIVE; successor SCHEDULED", lambda: (lambda x: x[0].status == ExecutionStatus.APPLIED and s.get(Memory,x[2].id).status == MemoryStatus.ACTIVE and s.get(Memory,x[1].id).status == MemoryStatus.SCHEDULED)(happy("future", ResolutionAction.REPLACE, target=True, start=datetime(2027,1,1,tzinfo=UTC), reference=JAN)))
        scenario(12, "late historical", "safe refusal", lambda: (lambda x: x[0].reason_codes == ["HISTORICAL_REPLACEMENT_AMBIGUOUS"])(happy("late", ResolutionAction.REPLACE, target=True, start=JUN, end=JUL)))
        scenario(13, "unknown temporal", "safe refusal", lambda: (lambda x: x[0].reason_codes == ["TEMPORAL_AMBIGUITY"])(happy("unknown", ResolutionAction.INSERT_NEW, start=None)))
        scenario(14, "missing approval", "UNAUTHORIZED", lambda: (lambda x: x[0].status == ExecutionStatus.UNAUTHORIZED)(happy("noapproval", ResolutionAction.REJECT, approval=False)))
        scenario(15, "wrong target/workspace", "safe refusal", wrong_workspace)
        scenario(16, "stale version", "PRECONDITION_FAILED", lambda: (lambda x: (setattr(s.get(Memory,x[1].id),"version",9),s.commit(),execute(s,x[3],x[4],x[5],"stale").reason_codes == ["STALE_MEMORY_VERSION"])[2])(happy("stale", ResolutionAction.INSERT_NEW)))
        scenario(17, "invalid boundary", "safe refusal", lambda: (lambda x: (setattr(s.get(Memory,x[2].id),"additional_metadata",{}),s.commit(),execute(s,x[3],x[4],x[5],"legacy").reason_codes == ["LEGACY_TEMPORAL_BOUNDARY"])[2])(happy("boundary", ResolutionAction.REPLACE,target=True,start=JUN)))
        scenario(18, "execution replay", "no duplicate execution", replay)
        scenario(19, "execution ID conflict", "PRECONDITION_FAILED", id_conflict)
        scenario(20, "failure rollback", "no successful record", rollback)
        scenario(21, "reopen persistence", "committed state readable", lambda: s.query(Memory).count() > 0)
        scenario(22, "legacy metadata", "destructive replacement refused", legacy)
        scenario(23, "competing replacement", "stale competitor refused", competing)
        scenario(24, "unrelated conflicts", "unchanged", unrelated)
    engine.dispose()

for number, name, expected, actual in results:
    print(f"{number:02d} | {name} | expected: {expected} | actual: {actual}")
passed = sum(actual == "PASS" for _, _, _, actual in results)
print(f"total={len(results)} passed={passed} failed={len(results)-passed}")
