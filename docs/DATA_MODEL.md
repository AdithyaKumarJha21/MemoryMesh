# Conceptual Data Model and Lifecycle

Batch 08C-2 adds no database table. It uses `ingestion_requests` for ingestion replay, immutable `resolution_proposals` for both candidate and safe-defer proposals, `resolution_approvals` only for durable verified-policy or local-review authority, and `resolution_executions`/`resolution_decisions` for committed replay state. Pipeline outcomes are typed API/service data, not a new persistence model.

Temporal metadata distinguishes `KNOWN`, explicit `UNBOUNDED`, and `UNKNOWN` boundaries. Resolution proposals are transient and do not write decision rows.

Batch 08B-P1/P2 persists immutable executable proposal payloads in `resolution_proposals` with proposal ID, workspace, incoming memory, action, canonical JSON, SHA-256 fingerprint, policy version, and creation time. `resolution_approvals` binds trusted local/internal approval metadata to that exact fingerprint. `resolution_executions` provides durable replay identity only after a committed execution. These records are not a full authentication or multi-tenant isolation system.

Batch 08B-P3 uses existing tables only: lifecycle execution increments `memories.version`, appends a `memory_versions` snapshot, creates a `resolution_decisions` row and `decision_affected_memories` links, then writes one `audit_events` row and one `resolution_executions` row. Existing evidence, source provenance, memory identity, and unrelated conflict rows are retained.

For a successful Batch 08B-P4 replacement, the predecessor retains its UUID, statement, evidence, original `valid_from`, and history; only its `valid_until`, boundary metadata, status, and version change. The successor keeps its independently persisted bounds and receives a lifecycle status/version update. `memory_relationships` records `successor -> predecessor` as `SUPERSEDES`.

For Batch 08B-P5, `REFINES` records `incoming refinement -> canonical`, and `SUPPORTS` records `duplicate -> canonical`. The relationship metadata stores evidence IDs and explicitly records that duplicate evidence is not independent corroboration. Evidence foreign keys remain on their original memories, preserving source/evidence identity without copying or reattributing records.

Batch 08B-P6 confirms incorporated pending records are identifiable from `resolution_decisions`, `decision_affected_memories`, and their directed relationships. This is a retrieval/review eligibility convention for later batches, not a new lifecycle status.

`Entity(id, workspace_id, canonical_name, type)` has many `Memory`. `Memory(id, workspace_id, statement, normalized_statement, subject_entity_id, predicate, object_value, context_json, source_event_at, ingested_at, valid_from, valid_until, status, confidence, embedding_ref, model_version, version, decision_id)` references one primary entity and one decision. `Source(id, name, type, reliability_policy, external_ref)` has many `Evidence(id, memory_id, source_id, excerpt, observed_at, independence_key)`. `ResolutionDecision(id, action, rationale, policy_version, created_at)` has input/outcome memories. `Conflict(id, left_memory_id, right_memory_id, classification, status, decision_id)` records detected conflicts. `MemoryRelationship(id, from_memory_id, to_memory_id, type)` and `Dependency(id, upstream_memory_id, downstream_memory_id, impact_status)` form the derived graph. `LifecycleEvent` and `AuditEvent` append immutable change history.

Primary keys are UUIDs; foreign keys are enforced. Index `(workspace_id, subject_entity_id, predicate, status)`, validity bounds, source event time, and conflict pair; unique canonical entity per workspace/type and idempotency key per ingestion request. Validate nonblank bounded text, UTC timestamps, `valid_from < valid_until` if bound exists, score range 0–1, allowed enums, and no self relationship except explicitly configured types. Persist memory, evidence, decision, interval closure, conflict, relationships and audit in one transaction. Embeddings may be stored separately/serialized but are invalidated on model-version change.

Statuses: `ACTIVE` eligible now; `SUPERSEDED` historically preserved; `PENDING_VERIFICATION` insufficient evidence; `DISPUTED` unresolved overlap; `REJECTED` retained audit-only claim; `SCHEDULED` future effective; `EXPIRED` interval ended. Status is not action, relationship, or conflict status.

| Action/outcome | Result |
|---|---|
| INSERT_NEW | no related eligible memory |
| MERGE_DUPLICATE | equivalent claim adds evidence, no duplicate active fact |
| REPLACE | close old interval, mark superseded, activate supported successor |
| MODIFY | create linked refinement/version, preserve prior text |
| COEXIST | retain both due to context/time/multi-value distinction |
| REJECT | preserve incoming record/audit but do not trust active knowledge |
| DEFER_FOR_REVIEW | pending/disputed records and conflict |

Allowed: ACTIVE→SUPERSEDED/EXPIRED/DISPUTED; SCHEDULED→ACTIVE; PENDING→ACTIVE/REJECTED/DISPUTED; DISPUTED→ACTIVE/REJECTED after review. Prohibited: delete historical evidence to “replace”; activate future fact early; overwrite original source statement. Human review appends an event and new decision, reopening/adjusting intervals rather than erasing history.

## Batch 03 implementation

SQLite tables now implement `entities`, `sources`, `memories`, `memory_versions`, `evidence`, `memory_relationships`, `conflicts`, `resolution_decisions`, `decision_affected_memories`, and `audit_events`. IDs are UUID strings. JSON stores context/metadata; `context_key` supports stable lookup. Optional embedding JSON plus model/dimension fields establishes storage preparation only.

```mermaid
erDiagram
  ENTITY ||--o{ MEMORY : identifies
  MEMORY ||--o{ EVIDENCE : supported_by
  SOURCE ||--o{ EVIDENCE : provides
  MEMORY ||--o{ MEMORY_VERSION : preserves
  MEMORY ||--o{ MEMORY_RELATIONSHIP : source_or_target
  MEMORY ||--o{ CONFLICT : participant
  MEMORY ||--o{ RESOLUTION_DECISION : incoming
```
# Batch 06C conflict evidence

`conflicts.metadata_json` stores the typed comparison result serialized in JSON mode, including structured relationships, property semantics, NLI outputs or explicit `NOT_RUN`/`UNAVAILABLE`, reasons, explanation, policy version, and detection time. Canonical pair ordering plus `(memory_a_id, memory_b_id, conflict_status)` uniqueness prevents duplicate unresolved records.
