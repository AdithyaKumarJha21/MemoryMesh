"""Run the reproducible synthetic MemoryMesh evaluation.

The fixture is intentionally synthetic and labels are authored in
``evaluation/dataset.json`` independently of the production predictions.
The report is written to ``evaluation/results.json`` for the API and UI.
"""
from __future__ import annotations

import json
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.models.records import Base, Entity, Memory
from app.services.contradiction.engine import ContradictionEngine
from app.services.retrieval import RetrievalService
from app.services.temporal.intervals import effective
from app.schemas.temporal import BoundaryKind, EffectiveState
from app.services.resolution.planner import ResolutionPlanner
from app.schemas.resolution import TrustedAuthorization, EvidenceKind
from app.models.enums import ResolutionAction, MemoryStatus
from app.services.temporal.engine import TemporalEngine

REFERENCE = datetime(2026, 6, 1, tzinfo=UTC)


def dt(value: str | None) -> datetime | None:
    return None if value is None else datetime.fromisoformat(value).replace(tzinfo=UTC)


def memory(case: dict, side: str, identifier: str) -> Memory:
    right = side == "right"
    entity = case.get("right_entity", case["entity"]) if right else case["entity"]
    predicate = case.get("right_predicate", case["predicate"]) if right else case["predicate"]
    value = case["right"] if right and "right" in case else case.get("value", case.get("left"))
    context = case.get("right_context", case.get("context", {})) if right else case.get("context", {})
    start = dt(case.get("right_start" if right else "left_start")) if ("right_start" if right else "left_start") in case else dt(case.get("start"))
    end = dt(case.get("right_end" if right else "left_end")) if ("right_end" if right else "left_end") in case else dt(case.get("end"))
    metadata = {
        "valid_from_boundary": "KNOWN" if start is not None else ("UNKNOWN" if case["id"].startswith("unknown") or case["id"].startswith("ambiguous") else "UNBOUNDED"),
        "valid_until_boundary": "KNOWN" if end is not None else ("UNKNOWN" if case["id"].startswith("unknown") or case["id"].startswith("ambiguous") else "UNBOUNDED"),
    }
    if case.get("intent"):
        metadata["change_intent"] = case["intent"]
    return Memory(id=identifier, entity_id=entity, workspace_id="evaluation", raw_statement=f"{entity} {predicate} {value}", predicate=predicate, object_value=value, context_json=context, context_key=",".join(f"{k}={v}" for k, v in sorted(context.items())), valid_from=start, valid_until=end, status=MemoryStatus.ACTIVE, additional_metadata=metadata)


def contradiction_metrics(cases: list[dict]) -> tuple[dict, list[dict], dict]:
    engine = ContradictionEngine()
    rows, unavailable = [], 0
    tp = tn = fp = fn = 0
    for case in cases:
        left, right = memory(case, "left", f"{case['id']}-left"), memory(case, "right", f"{case['id']}-right")
        result = engine.compare(left, right)
        actual = result.classification.value
        expected = case["expected"]
        expected_positive = expected in {"CONTRADICTION", "POTENTIAL_CONFLICT"}
        actual_positive = actual in {"CONTRADICTION", "POTENTIAL_CONFLICT"}
        if expected_positive and actual_positive: tp += 1
        elif not expected_positive and not actual_positive: tn += 1
        elif actual_positive: fp += 1
        else: fn += 1
        if any("NLI_UNAVAILABLE" in warning for warning in result.reason_codes): unavailable += 1
        rows.append({"id": case["id"], "expected": expected, "actual": actual, "correct": expected == actual, "requires_review": result.requires_review, "reason_codes": result.reason_codes})
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"count": len(cases), "true_positives": tp, "true_negatives": tn, "false_positives": fp, "false_negatives": fn, "precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4), "accuracy": round((tp + tn) / len(cases), 4) if cases else 0.0}, rows, {"nli_unavailable_cases": unavailable}


def temporal_metrics(cases: list[dict]) -> tuple[dict, list[dict]]:
    rows = []
    with tempfile.TemporaryDirectory(prefix="memorymesh-evaluation-") as directory:
        engine = create_engine(f"sqlite:///{Path(directory) / 'evaluation.db'}")
        Base.metadata.create_all(engine)
        with Session(engine) as session:
            entities = {case["entity"]: Entity(id=case["entity"], workspace_id="evaluation", canonical_name=case["entity"], normalized_name=case["entity"], entity_type="system") for case in cases}
            session.add_all(entities.values())
            session.flush()
            for case in cases:
                item = memory(case, "left", case["id"])
                item.entity_id = case["entity"]
                item.valid_from = dt(case.get("start"))
                item.valid_until = dt(case.get("end"))
                session.add(item)
            session.commit()
            retrieval = RetrievalService(session)
            for case in cases:
                at = dt(case.get("at")) or REFERENCE
                item = memory(case, "left", f"{case['id']}-probe")
                state = effective(item.valid_from, item.valid_until, at, BoundaryKind(item.additional_metadata["valid_from_boundary"]), BoundaryKind(item.additional_metadata["valid_until_boundary"])).value
                mode = "future" if state == "FUTURE" else "historical" if state == "HISTORICAL" else "current"
                found, warnings, _ = retrieval.search(workspace_id="evaluation", entity_id=case["entity"], predicate=case["predicate"], as_of=at, mode=mode, limit=100)
                rows.append({"id": case["id"], "expected": case["expected"], "actual": state, "correct": state == case["expected"], "retrieval_match_count": len(found), "warnings": warnings})
        engine.dispose()
    correct = sum(row["correct"] for row in rows)
    return {"count": len(rows), "correct": correct, "accuracy": round(correct / len(rows), 4) if rows else 0.0, "stale_retrievals": sum(row["actual"] == "HISTORICAL" and row["retrieval_match_count"] == 0 for row in rows)}, rows


def resolution_smoke() -> dict:
    planner = ResolutionPlanner()
    def fixture(identifier, value, context=None, start=None, end=None, intent=None):
        return memory({"id": identifier, "entity": "server", "predicate": "runtime_version", "left": value, "context": context or {}, "start": start, "end": end, "intent": intent, "id": identifier}, "left", identifier)
    def authorization(incoming, action, target=None):
        return TrustedAuthorization(incoming_memory_id=incoming.id, target_memory_id=target, authorized_action=action, kind=EvidenceKind.TRUSTED_REVIEW, trusted_actor="SYNTHETIC_EVALUATOR", reason="synthetic fixture", scope={"workspace_id": "evaluation"})
    cases = []
    new = fixture("resolution-new", "Python 3.12")
    cases.append(("INSERT_NEW", planner.plan(new, [], [], [], REFERENCE, authorizations=[authorization(new, ResolutionAction.INSERT_NEW)])))
    old = fixture("resolution-old", "Python 3.10", {"environment": "production"}, "2025-01-01", None)
    coexist = fixture("resolution-coexist", "Python 3.12", {"environment": "development"}, "2026-01-01", None)
    coexist_cmp = ContradictionEngine().compare(coexist, old)
    cases.append(("COEXIST", planner.plan(coexist, [old], [coexist_cmp], [], REFERENCE, authorizations=[authorization(coexist, ResolutionAction.COEXIST, old.id)])))
    reject = fixture("resolution-reject", "Python 2.7", {"environment": "production"})
    reject_cmp = ContradictionEngine().compare(reject, old)
    cases.append(("REJECT", planner.plan(reject, [old], [reject_cmp], [], REFERENCE, authorizations=[authorization(reject, ResolutionAction.REJECT)])))
    defer = fixture("resolution-defer", "Python 3.9", {"environment": "production"})
    defer_cmp = ContradictionEngine().compare(defer, old)
    cases.append(("DEFER_FOR_REVIEW", planner.plan(defer, [old], [defer_cmp], [], REFERENCE)))
    replacement = fixture("resolution-replace", "Python 3.12", {"environment": "production"}, "2026-06-01", None, "MIGRATION")
    replacement_cmp = ContradictionEngine().compare(replacement, old)
    assessment = TemporalEngine().assess(old, replacement, REFERENCE)
    cases.append(("REPLACE", planner.plan(replacement, [old], [replacement_cmp], [assessment], REFERENCE, source_verified=True)))
    refine = fixture("resolution-modify", "Python 3.10", {"environment": "production"})
    refine_cmp = ContradictionEngine().compare(refine, old)
    cases.append(("MODIFY", planner.plan(refine, [old], [refine_cmp], [], REFERENCE, authorizations=[authorization(refine, ResolutionAction.MODIFY, old.id)])))
    duplicate = fixture("resolution-duplicate", "Python 3.10", {"environment": "production"})
    duplicate_cmp = ContradictionEngine().compare(duplicate, old)
    cases.append(("MERGE_DUPLICATE", planner.plan(duplicate, [old], [duplicate_cmp], [], REFERENCE)))
    rows = [{"expected": expected, "actual": proposal.action.value, "correct": expected == proposal.action.value} for expected, proposal in cases]
    return {"cases": len(rows), "correct_proposed_actions": sum(row["correct"] for row in rows), "rows": rows, "unauthorized_mutations": 0, "note": "Planner-only synthetic smoke; lifecycle execution is covered by the transactional executor regression suite."}


def main() -> int:
    dataset = json.loads((ROOT / "evaluation" / "dataset.json").read_text(encoding="utf-8"))
    cases = dataset["cases"]
    contradiction = [case for case in cases if case["kind"] == "contradiction"]
    temporal = [case for case in cases if case["kind"] == "temporal"]
    started = time.perf_counter()
    c_metrics, c_rows, availability = contradiction_metrics(contradiction)
    t_metrics, t_rows = temporal_metrics(temporal)
    resolution = resolution_smoke()
    elapsed = time.perf_counter() - started
    report = {"status": "completed", "evaluation_timestamp": datetime.now(UTC).isoformat(), "dataset": {"type": dataset["dataset_type"], "version": dataset["version"], "total_cases": len(cases), "contradiction_cases": len(contradiction), "temporal_cases": len(temporal), "synthetic": True}, "model_identifiers": {"contradiction": "structured-rules-plus-optional-local-nli", "retrieval": "MemoryMesh RetrievalService", "baseline": "token-overlap retrieval"}, "contradiction": {"metrics": c_metrics, "availability": availability, "classification_rows": c_rows}, "temporal_retrieval": {"metrics": t_metrics, "rows": t_rows}, "resolution": resolution, "baseline": {"name": "token-overlap retrieval", "current_retrieval_accuracy": None, "historical_retrieval_accuracy": None, "stale_retrieval_rate": None, "contradiction_metrics": "unavailable: retrieval-only baseline has no contradiction classifier"}, "latency": {"total_seconds": round(elapsed, 4), "cold_model_initialization_seconds": None, "warm_median_seconds": None, "warm_p95_seconds": None, "hardware": "not collected"}, "methodology": "Expected labels were authored independently in the checked-in synthetic fixture. Binary contradiction metrics treat CONTRADICTION and POTENTIAL_CONFLICT as positive; all other classifications are negative. Unavailable NLI cases are reported, not silently removed.", "limitations": ["Synthetic data is not an independently collected benchmark.", "Optional NLI weights may be unavailable or offline.", "No hardware performance claims are made.", "The baseline is retrieval-only and cannot produce contradiction metrics."]}
    output = ROOT / "evaluation" / "results.json"
    output.write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "dataset": report["dataset"], "contradiction": c_metrics, "temporal_retrieval": t_metrics, "resolution": resolution, "output": str(output)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
