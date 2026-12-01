from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable

from app.models.records import Memory
from app.schemas.contradiction import ComparisonClassification as C, ComparisonResult, PropertySemantics as P, Relationship as R
from app.services.contradiction.nli import NliService, NliUnavailableError
from app.services.temporal.intervals import relation
from app.schemas.temporal import BoundaryKind, IntervalRelation


@dataclass(frozen=True)
class PropertyRegistry:
    single: frozenset[str] = frozenset({"runtime_version", "operating_system", "sole_manager", "configuration_parameter", "primary_deployment_region"})
    multi: frozenset[str] = frozenset({"installed_software", "supported_language", "enabled_feature", "service_dependency", "assigned_team_member"})

    def semantics(self, predicate: str | None) -> P:
        if predicate in self.single:
            return P.SINGLE_VALUED
        if predicate in self.multi:
            return P.MULTI_VALUED
        return P.UNKNOWN

    def key(self, memory: Memory) -> str:
        # Runtime versions are language-specific slots: Python and Java may coexist.
        if memory.predicate == "runtime_version" and memory.object_value:
            return f"runtime_version:{memory.object_value.split()[0].casefold()}"
        return memory.predicate or ""


def _context(left: dict, right: dict) -> R:
    if left == right:
        return R.MATCH
    shared = set(left) & set(right)
    if any(left[key] != right[key] for key in shared):
        return R.DISJOINT
    return R.UNKNOWN


def _temporal(left: Memory, right: Memory) -> R:
    meta_left, meta_right = left.additional_metadata or {}, right.additional_metadata or {}
    # Legacy rows predate boundary metadata and retain the prior open-ended comparison
    # behavior; explicit UNKNOWN metadata is still conservative.
    def kind(meta, key, value): return BoundaryKind(meta.get(key, "KNOWN" if value is not None else "UNBOUNDED"))
    try:
        result=relation(left.valid_from,left.valid_until,right.valid_from,right.valid_until,kind(meta_left,"valid_from_boundary",left.valid_from),kind(meta_left,"valid_until_boundary",left.valid_until),kind(meta_right,"valid_from_boundary",right.valid_from),kind(meta_right,"valid_until_boundary",right.valid_until))
    except ValueError: return R.UNKNOWN
    return R.DISJOINT if result in {IntervalRelation.DISJOINT_BEFORE,IntervalRelation.DISJOINT_AFTER,IntervalRelation.ADJACENT} else R.UNKNOWN if result==IntervalRelation.UNKNOWN else R.COMPATIBLE


class ContradictionEngine:
    def __init__(self, nli: NliService | None = None, properties: PropertyRegistry | None = None):
        self.nli, self.properties = nli or NliService(), properties or PropertyRegistry()

    def compare(self, incoming: Memory, existing: Memory, semantic_similarity: float | None = None) -> ComparisonResult:
        entity = R.MATCH if incoming.entity_id == existing.entity_id else R.DIFFERENT
        pred = R.MATCH if self.properties.key(incoming) == self.properties.key(existing) else R.DIFFERENT
        context, temporal = _context(incoming.context_json, existing.context_json), _temporal(incoming, existing)
        value = R.MATCH if incoming.object_value == existing.object_value else R.DIFFERENT
        semantics = self.properties.semantics(incoming.predicate) if pred == R.MATCH else P.UNKNOWN
        base = dict(incoming_memory_id=incoming.id, compared_memory_id=existing.id, entity_compatibility=entity, predicate_compatibility=pred, value_compatibility=value, context_relationship=context, temporal_relationship=temporal, property_semantics=semantics, semantic_similarity=semantic_similarity, structured_evidence={"incoming_property_key": self.properties.key(incoming), "existing_property_key": self.properties.key(existing), "incoming_context": incoming.context_json, "existing_context": existing.context_json})
        if entity == R.DIFFERENT:
            return ComparisonResult(classification=C.UNRELATED, reason_codes=["DIFFERENT_ENTITY"], explanation="Known entities differ; NLI is not run.", **base)
        if pred == R.DIFFERENT:
            return ComparisonResult(classification=C.UNRELATED, reason_codes=["INDEPENDENT_PROPERTY"], explanation="Properties are independent or runtime languages differ; NLI is not run.", **base)
        if context == R.DISJOINT:
            return ComparisonResult(classification=C.CONTEXT_COMPATIBLE, reason_codes=["DISJOINT_CONTEXT"], explanation="Explicit context values are disjoint.", **base)
        if temporal == R.DISJOINT:
            return ComparisonResult(classification=C.TEMPORALLY_COMPATIBLE, reason_codes=["DISJOINT_INTERVAL"], explanation="Half-open validity intervals do not overlap.", **base)
        if value == R.MATCH:
            return self._with_nli(C.EQUIVALENT, False, ["MATCHING_STRUCTURED_FACT"], "Values and structured scope match.", base, incoming, existing)
        if semantics == P.MULTI_VALUED:
            return ComparisonResult(classification=C.MULTI_VALUE_COMPATIBLE, reason_codes=["MULTI_VALUED_PROPERTY"], explanation="Different values may coexist for this property.", **base)
        if semantics == P.UNKNOWN:
            return ComparisonResult(classification=C.UNCERTAIN, requires_review=True, reason_codes=["UNKNOWN_PROPERTY_SEMANTICS"], explanation="Cardinality is unknown, so different values are not a definitive conflict.", **base)
        if context == R.UNKNOWN or temporal == R.UNKNOWN:
            return self._with_nli(C.POTENTIAL_CONFLICT, True, ["INCOMPLETE_CONTEXT_OR_TIME"], "Single-valued values differ but scope is incomplete.", base, incoming, existing)
        return self._with_nli(C.CONTRADICTION, False, ["SINGLE_VALUE_DIFFERENCE"], "Single-valued property differs in compatible context and time.", base, incoming, existing)

    def _with_nli(self, classification: C, review: bool, reasons: list[str], explanation: str, base: dict, incoming: Memory, existing: Memory) -> ComparisonResult:
        predictions, warnings, disagreement = [], [], False
        try:
            predictions.append(self.nli.predict(existing.raw_statement, incoming.raw_statement))
            if classification == C.EQUIVALENT:
                predictions.append(self.nli.predict(incoming.raw_statement, existing.raw_statement))
            labels = {prediction.predicted_label.value for prediction in predictions}
            disagreement = (classification == C.EQUIVALENT and "entailment" not in labels) or (classification == C.CONTRADICTION and "contradiction" not in labels)
            if disagreement:
                reasons.append("MODEL_RULE_DISAGREEMENT")
        except NliUnavailableError as error:
            warnings.append(str(error)); reasons.append("NLI_UNAVAILABLE")
        return ComparisonResult(classification=classification, requires_review=review or disagreement, reason_codes=reasons, explanation=explanation, nli_predictions=predictions, warnings=warnings, model_rule_disagreement=disagreement, **base)

    def analyze(self, incoming: Memory, existing: Iterable[Memory], semantic_scores: dict[str, float] | None = None) -> list[ComparisonResult]:
        scores = semantic_scores or {}
        return [self.compare(incoming, item, scores.get(item.id)) for item in existing]
