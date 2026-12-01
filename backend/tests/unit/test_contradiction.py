from __future__ import annotations

from datetime import UTC, datetime

import numpy as np
import pytest

from app.models.records import Memory
from app.schemas.contradiction import ComparisonClassification as C
from app.services.contradiction.engine import ContradictionEngine
from app.services.contradiction.nli import NliService, NliUnavailableError


def memory(identifier: str, entity: str = "server-a", predicate: str = "runtime_version", value: str = "Python 3.10", context: dict | None = None, start: datetime | None = None, end: datetime | None = None, text: str | None = None) -> Memory:
    return Memory(id=identifier, entity_id=entity, workspace_id="default", raw_statement=text or f"{entity} {predicate} {value}", predicate=predicate, object_value=value, context_json=context or {}, valid_from=start, valid_until=end)


class FakeModel:
    class Config:
        id2label = {0: "contradiction", 1: "entailment", 2: "neutral"}
    model = type("Model", (), {"config": Config()})()
    def predict(self, pairs, apply_softmax=True): return np.asarray([[0.1, 0.8, 0.1] for _ in pairs])


class MissingNli:
    def predict(self, premise, hypothesis): raise NliUnavailableError("deliberately unavailable")


def engine(): return ContradictionEngine(nli=NliService(loader=FakeModel))


def test_nli_is_lazy_reused_and_validates_output():
    calls = []
    service = NliService(loader=lambda: calls.append(1) or FakeModel())
    assert calls == []
    prediction = service.predict("A", "B")
    assert prediction.inference_occurred and prediction.predicted_label.value == "entailment"
    service.predict("C", "D")
    assert len(calls) == 1


def test_nli_missing_model_is_explicit():
    service = NliService(loader=lambda: (_ for _ in ()).throw(OSError("cache missing")))
    with pytest.raises(NliUnavailableError, match="cache missing"):
        service.predict("A", "B")


def test_equivalent_and_single_value_conflict():
    current = memory("old", context={"environment": "production"}, start=datetime(2026, 1, 1, tzinfo=UTC))
    same = memory("same", context={"environment": "production"}, start=datetime(2026, 1, 1, tzinfo=UTC))
    changed = memory("new", value="Python 3.12", context={"environment": "production"}, start=datetime(2026, 1, 1, tzinfo=UTC))
    assert engine().compare(same, current).classification == C.EQUIVALENT
    assert engine().compare(changed, current).classification == C.CONTRADICTION


def test_context_time_entity_and_property_boundaries():
    old = memory("old", context={"environment": "production"}, start=datetime(2026, 1, 1, tzinfo=UTC), end=datetime(2026, 6, 1, tzinfo=UTC))
    development = memory("dev", value="Python 3.12", context={"environment": "development"}, start=datetime(2026, 1, 1, tzinfo=UTC))
    next_version = memory("next", value="Python 3.12", context={"environment": "production"}, start=datetime(2026, 6, 1, tzinfo=UTC))
    other_entity = memory("other", entity="server-b", value="Python 3.12")
    java = memory("java", value="Java 21")
    assert engine().compare(development, old).classification == C.CONTEXT_COMPATIBLE
    assert engine().compare(next_version, old).classification == C.TEMPORALLY_COMPATIBLE
    assert engine().compare(other_entity, old).classification == C.UNRELATED
    assert engine().compare(java, old).classification == C.UNRELATED


def test_unknown_scope_multivalue_and_unknown_semantics_are_conservative():
    old = memory("old")
    unknown_context = memory("unknown", value="Python 3.12", context={"environment": "production"})
    installed_python = memory("p", predicate="installed_software", value="Python")
    installed_java = memory("j", predicate="installed_software", value="Java")
    arbitrary_a = memory("a", predicate="arbitrary_property", value="one")
    arbitrary_b = memory("b", predicate="arbitrary_property", value="two")
    assert engine().compare(unknown_context, old).classification == C.POTENTIAL_CONFLICT
    assert engine().compare(installed_java, installed_python).classification == C.MULTI_VALUE_COMPATIBLE
    assert engine().compare(arbitrary_b, arbitrary_a).classification == C.UNCERTAIN


def test_unrelated_nli_false_positive_is_never_run_or_a_conflict():
    cafe = memory("cafe", predicate="opening_time", value="9 AM", text="The cafeteria opens at 9 AM.")
    runtime = memory("runtime", text="Server A runs Python 3.10.")
    result = engine().compare(cafe, runtime)
    assert result.classification == C.UNRELATED
    assert result.nli_predictions == []


def test_nli_unavailable_preserves_structured_result_without_scores():
    old = memory("old", context={"environment": "production"}, start=datetime(2026, 1, 1, tzinfo=UTC))
    new = memory("new", value="Python 3.12", context={"environment": "production"}, start=datetime(2026, 1, 1, tzinfo=UTC))
    result = ContradictionEngine(nli=MissingNli()).compare(new, old)
    assert result.classification == C.CONTRADICTION
    assert result.nli_predictions == []
    assert "NLI_UNAVAILABLE" in result.reason_codes


def test_real_cached_nli_adapter_inference():
    service = NliService(cache_folder="model_cache", local_files_only=True)
    result = service.predict("Server A uses Python 3.10.", "Server A runs Python version 3.10.")
    assert result.inference_occurred and result.entailment_score > result.contradiction_score
