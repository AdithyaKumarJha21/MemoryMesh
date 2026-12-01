"""Run the Batch 06B read-only hybrid contradiction diagnostic offline."""
from __future__ import annotations

from datetime import UTC, datetime

from app.models.records import Memory
from app.services.contradiction.engine import ContradictionEngine
from app.services.contradiction.nli import NliUnavailableError


def fact(identifier, *, entity="server-a", predicate="runtime_version", value="Python 3.10", context=None, start=None, end=None, text=None):
    return Memory(id=identifier, entity_id=entity, workspace_id="default", raw_statement=text or f"{entity} {predicate} {value}", predicate=predicate, object_value=value, context_json=context or {}, valid_from=start, valid_until=end)


class UnavailableNli:
    def predict(self, premise, hypothesis):
        raise NliUnavailableError("diagnostic deliberately disables NLI")


def report(number, name, expected, result):
    raw = [prediction.model_dump() for prediction in result.nli_predictions]
    print({"case": number, "name": name, "expected": expected, "actual": result.classification.value, "matched": result.classification.value == expected, "nli": raw or "NOT_RUN", "reasons": result.reason_codes, "explanation": result.explanation, "warnings": result.warnings, "disagreement": result.model_rule_disagreement})


def main():
    engine = ContradictionEngine()
    production = {"environment": "production"}
    jan, june = datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 6, 1, tzinfo=UTC)
    old = fact("old", context=production, start=jan, end=june, text="Server A uses Python 3.10 in production.")
    cases = [
        ("Equivalent claims", "EQUIVALENT", fact("one", context=production, start=jan, end=june, text="Server A runs Python version 3.10 in production."), old),
        ("Direct contradiction", "CONTRADICTION", fact("two", value="Python 3.12", context=production, start=jan, text="Server A exclusively uses Python 3.12 as its active production Python runtime."), fact("base", context=production, start=jan, text="Server A exclusively uses Python 3.10 as its active production Python runtime.")),
        ("Different contexts", "CONTEXT_COMPATIBLE", fact("three", value="Python 3.12", context={"environment": "development"}, text="Server A uses Python 3.12 in development."), old),
        ("Historical transition", "TEMPORALLY_COMPATIBLE", fact("four", value="Python 3.12", context=production, start=june, text="Server A uses Python 3.12 in production from June 1, 2026."), old),
        ("Different entities", "UNRELATED", fact("five", entity="server-b", value="Python 3.12", text="Server B uses Python 3.12."), old),
        ("Different properties", "UNRELATED", fact("six", predicate="location", value="Bengaluru", text="Server A is located in Bengaluru."), old),
        ("Unrelated false-positive regression", "UNRELATED", fact("seven", predicate="opening_time", value="9 AM", text="The cafeteria opens at 9 AM."), fact("runtime", text="Server A runs Python 3.10.")),
        ("Multi-valued property", "MULTI_VALUE_COMPATIBLE", fact("eight", predicate="installed_software", value="Java", text="Server A has Java installed."), fact("installed", predicate="installed_software", value="Python", text="Server A has Python installed.")),
        ("Unknown context", "POTENTIAL_CONFLICT", fact("nine", value="Python 3.12", context=production), fact("unscoped")),
        ("Unknown temporal validity", "POTENTIAL_CONFLICT", fact("ten", value="Python 3.12", context=production), fact("unknown-time", context=production)),
        ("Unknown property cardinality", "UNCERTAIN", fact("eleven", predicate="arbitrary", value="two"), fact("arbitrary-old", predicate="arbitrary", value="one")),
    ]
    for number, (name, expected, incoming, existing) in enumerate(cases, start=1):
        report(number, name, expected, engine.compare(incoming, existing))
    unavailable = ContradictionEngine(nli=UnavailableNli()).compare(fact("twelve", value="Python 3.12", context=production, start=jan), fact("twelve-old", context=production, start=jan))
    report(12, "NLI unavailable", "CONTRADICTION", unavailable)
    raw = engine.nli.predict("Server A runs Python 3.10.", "The cafeteria opens at 9 AM.")
    print({"raw_false_positive_pair": raw.model_dump(), "note": "The hybrid result above is UNRELATED because structured predicates differ."})


if __name__ == "__main__":
    main()
