# Memory Engine

## Backend MVP integration

The HTTP surface delegates to `MemoryPipeline`, `RetrievalService`, `ProvenanceService`, `GraphService`, and the existing temporal utilities. Retrieval filters by workspace/context/property and evaluates persisted boundary kinds with the shared half-open interval utility. It excludes rejected and incorporated SUPPORTS/REFINES records from ordinary authoritative results while retaining them in provenance/history. Confidence is qualitative (`VERIFIED`, `SUPPORTED`, or `UNKNOWN`); no probability is fabricated.

## Batch 08C-2 production pipeline

`MemoryPipeline` is the production orchestration boundary: it ingests first, performs embedding/candidate/contradiction work outside lifecycle writes, assesses temporal state, plans, persists a typed executable proposal, then either obtains a bounded persisted internal-policy approval or defers. It does not grant authority from an embedding, NLI score, or ordinary source. Its idempotent ingestion replay returns the prior committed decision rather than rebuilding a proposal against post-execution state. A stale or failed execution reports failure and does not claim a committed action.

Internal policy is intentionally limited to verified-record evidence and deterministic `INSERT_NEW`, `COEXIST`, `REPLACE`, and exact `MERGE_DUPLICATE` conditions. `MODIFY` and `REJECT` remain local trusted-review actions through `continue_local_review(proposal_id, approval_id)`. Missing verification, incomplete candidates, unknown/legacy temporal boundaries, or unsupported conditions become durable `DEFER_FOR_REVIEW` proposals. `KNOWN`, explicitly `UNBOUNDED`, and `UNKNOWN` boundaries are passed to the shared temporal interval utility; a null/unknown endpoint is never inferred to be indefinite.

## Batch 08A validation

`INSERT_NEW`, `REPLACE`, `MODIFY`, `COEXIST`, `REJECT`, `MERGE_DUPLICATE`, and `DEFER_FOR_REVIEW` are proposal paths. Trusted authorization is an internal testable service boundary; ordinary ingestion cannot self-authorize. Explicit unbounded validity differs from unknown validity, and no planner proposal mutates storage.

## Batch 08B-P2 persisted execution boundary

`ResolutionExecutor` accepts an identity-only `ExecutionRequest`: `execution_id`, `proposal_id`, `expected_proposal_fingerprint`, and optional `approval_id`. It reloads the immutable typed `ExecutableProposal` from `resolution_proposals` and recomputes its canonical fingerprint. The request cannot supply action, target records, patches, versions, or lifecycle instructions.

All non-defer actions require an eligible persisted trusted approval matching the proposal action, workspace, incoming/target memories, evidence references, and fingerprint. `DEFER_FOR_REVIEW` is permitted without approval because it is non-authoritative. The executor checks current memory versions, statuses, persisted temporal metadata, evidence applicability, and conflict state immediately before dispatch. Legacy null boundary metadata blocks a `REPLACE`; it is never inferred as open-ended validity. Only defer creates a decision, audit event, and durable execution replay record. The other six validated actions remain explicitly unimplemented and do not mutate storage.

## Batch 08B-P3 executed actions

`INSERT_NEW` promotes an approved pending memory to `ACTIVE`, `SCHEDULED`, or `EXPIRED` only after explicit temporal evaluation at the proposal reference time. Unknown temporal applicability is rejected. It also rejects a stale insertion when a same-slot active single-value fact is incompatible.

`COEXIST` requires approved target records and re-establishes compatibility from persisted context, half-open interval relation, or a declared multi-value property. Missing context is not treated as distinct context; overlapping incompatible single-value facts are refused. It does not create a `SUPERSEDES` relationship or mutate compatible targets.

`REJECT` requires approved supporting evidence and a nonblank trusted rationale, then retains the incoming fact and provenance with `REJECTED` status. All three handlers append a `MemoryVersion`, `ResolutionDecision`, `DecisionAffectedMemory` rows, an audit event, and an execution record in the same transaction. `REPLACE`, `MODIFY`, and `MERGE_DUPLICATE` still report `HANDLER_NOT_IMPLEMENTED`.

## Batch 08B-P4 temporal replacement

`REPLACE` accepts exactly one approved predecessor and requires matching entity, property slot, and explicit context; a different context is coexistence, not succession. Its effective boundary must exactly equal the successor's explicit `KNOWN valid_from`, and the predecessor must have explicit known start plus explicitly unbounded end. It then closes the predecessor at that boundary, records `KNOWN valid_until`, adds a version snapshot for each changed memory, and creates `successor -> predecessor` `SUPERSEDES`.

At a current boundary, the predecessor becomes `SUPERSEDED` and successor `ACTIVE`. For an approved future boundary, predecessor stays `ACTIVE`, receives the supported future end, and successor is `SCHEDULED`; no scheduler or future retrieval API is claimed. A successor already historical, legacy/unknown metadata, a stale version, incompatible new authority, or any unsafe interval fails without partial mutation. Existing evidence, original statements, unrelated conflicts, and earlier versions remain unchanged.

## Batch 08B-P5 refinement and duplicate consolidation

`MODIFY` requires one active canonical target, a matching incoming fact identity, and trusted persisted evidence. It allows only: complete approved `context_json` refinements that retain established keys and do not introduce an active conflict; `object_type` token corrections; and metadata additions for `correction_note`, `context_note`, or `operator_note`. Temporal-boundary, verification, confidence, policy, source, embedding, identity, factual-value, status, and version fields are protected. Context/object-type changes clear embedding fields; every successful change appends a target version and adds `incoming -> canonical` `REFINES`. The incoming refinement remains `PENDING_VERIFICATION`, retaining its statement and evidence.

`MERGE_DUPLICATE` requires exact entity/property/value, explicit equal nonempty context, and equal explicit temporal endpoints/boundary kinds. It preserves both memory rows and every evidence row; it does not transfer evidence ownership, manufacture confidence, or mark the duplicate rejected. It appends a canonical version and adds `duplicate -> canonical` `SUPPORTS` metadata containing the approved evidence IDs and `independent_corroboration: false`. This records provenance without treating repeated same-source copies as independent corroboration.

## Batch 08B-P6 validation boundary

All seven executor actions have been exercised through persisted proposals and synthetic trusted reviews. Incorporated `PENDING_VERIFICATION` records are distinguishable from unresolved pending records through committed `REFINES`/`SUPPORTS` relationships and resolution decisions. Batch 09 provenance traversal should follow those directed links to original evidence/source rows; Batch 10 retrieval/review queues must avoid treating incorporated pending rows as independently authoritative. Future temporal retrieval must evaluate actual half-open intervals; `SCHEDULED` is not background promotion.

## Batch 08C-1 planner conversion

`ProposalBuilder` captures current persisted versions, statuses, explicit boundary metadata, conflicts, and incoming evidence when it converts a planner result. It derives deterministic proposal IDs from material state and reuses the existing proposal repository. It cannot approve or execute proposals. Already incorporated refinements/duplicates are suppressed only when both their committed decision and directed relationship exist; underspecified plans defer.

## Batch 06B contradiction analysis

The read-only `ContradictionEngine` first gates comparisons on entity identity, a property key, explicit context, and half-open validity interval overlap. `runtime_version` is qualified by the language token in its value, so Python and Java occupy different runtime slots. Known single-valued properties can conflict only in compatible context/time; declared multi-valued properties coexist; unknown semantics or missing scope remain conservative. NLI supports the rules but cannot override these boundaries. Equivalent claims receive bidirectional NLI; a single relevant direction is used otherwise. Different entities/properties, disjoint contexts, and disjoint intervals skip NLI. No comparison changes status, validity, or persistence.

## Batch 06C pipeline

`ConflictIntegrationService` persists a pending memory first, then embeds/retrieves/analyzes it, and finally writes only `CONTRADICTION` (`OPEN`) and `POTENTIAL_CONFLICT` (`UNDER_REVIEW`) records with JSON-safe comparison evidence. Re-analysis reuses an unresolved canonical pair. Model failure is explicit degradation, never proof of no conflict. Ingestion and analysis use separate commits so model inference is outside the conflict-write transaction; each write phase rolls back its own artifacts and audit events on failure.

## Batch 07 temporal reasoning

Temporal reasoning is read-only and uses `[valid_from, valid_until)`: the end boundary is excluded. Null bounds are conservatively `UNKNOWN` because the current schema does not distinguish an omitted date from an explicitly unbounded endpoint. Effective state is evaluated only at a supplied reference time. Transition proposals are evidence for Batch 08, never interval/status mutations.

## Batch 08A-FIX resolution planning

Resolution proposals are non-mutating. `INSERT_NEW`, `MODIFY`, and `REJECT` require a `TrustedAuthorization` created at an internal trusted-service boundary; ordinary input cannot self-authorize. `REPLACE` needs verified explicit succession; compatible claims may `COEXIST`, established equivalents may `MERGE_DUPLICATE`, and ambiguity is `DEFER_FOR_REVIEW`.

Embeddings retrieve top-k semantically related candidates with cosine similarity; structured entity/predicate filters are unioned in. Similarity is a retrieval signal, not equivalence. A replaceable embedding adapter exposes `embed(text)->vector`, records model/version, caches model initialization, validates empty input, and returns an explicit unavailable state on failure. Regenerate embeddings after normalizer/model changes.

The hybrid classifier compares normalized facts, contexts, and validity overlap before optional NLI. NLI returns entailment/contradiction/neutral with direction recorded; it cannot decide lifecycle alone. Different environments, nonoverlapping intervals, multi-valued predicates, and historical transitions are coexistence candidates—not contradictions.

All timestamps normalize to UTC. Validity is `[valid_from, valid_until)`: a fact is eligible at `t` when `from <= t < until` (unbounded ends allowed). `source_event_at` means reported/observed time; `ingested_at` means system knowledge time. A late older event cannot displace a newer active interval. A future fact is SCHEDULED until its start. Missing effective date is conservative: no automatic replacement without policy-supported evidence.

Resolution pseudocode:

```text
validate -> extract/normalize -> candidates(entity,predicate,semantic top-k)
for candidate: compare fact/context/interval; add NLI and provenance evidence
if equivalent: MERGE_DUPLICATE
elif conflict + same context + overlap + reliable temporal transition: REPLACE/MODIFY
elif conflict + distinguishable context/time/multi-value: COEXIST
elif reliable contrary evidence defeats incoming claim: REJECT
elif conflict unresolved: DEFER_FOR_REVIEW
else: INSERT_NEW
transactionally persist outcome, evidence/conflict/events; return explanation
```

Source reliability is a configurable ordinal/policy signal based on declared source type, corroboration, recency relevance, and review—not a truth probability. Memory confidence is transparent support strength; show factors and policy version. Retrieval filters workspace, requested time, context and status, penalizes unresolved conflict, then ranks relevance/evidence. It never mutates records.

## Batch 04 extraction

`RuleBasedFactExtractor` supports deterministic runtime-version claims such as “Server A uses Python 3.10”, “runs”, “migrated to”, “upgraded to”, and “will use”. It extracts production/development/staging/testing context and ISO or English dates introduced by `on` or `starting`. Versions remain strings. Migration/upgrade/future language is stored as change-intent metadata, never as a lifecycle action. Negated, unsupported, uncertain, multi-claim, or conflicting-context text returns review-required output and is not persisted. Extraction quality is a transparent category, not factual confidence.
