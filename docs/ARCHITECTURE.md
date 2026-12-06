# Architecture

The MVP API is a thin FastAPI adapter over existing services. SQLite remains authoritative; graph responses are rebuilt from persisted entities, memories, evidence, conflicts, and directed relationships. No graph database, authentication service, or new AI model was introduced.

Batch 08C-2 connects the existing components without adding a public mutation route: `MemoryPipeline -> IngestionService -> ConflictIntegrationService (embedding/candidates/contradiction/conflicts) -> TemporalEngine -> ResolutionPlanner -> ProposalBuilder/Repository -> ApprovalProvider -> ResolutionExecutor`. Analysis model calls occur before executor transactions. The pipeline persists the original proposed action and, when it lacks authority, separately persists/executes a `DEFER_FOR_REVIEW` proposal so review state is auditable without treating a proposed mutation as successful.

Batch 08A adds a pure typed resolution planner after temporal/conflict analysis. It returns planned changes only; execution is a future boundary.

Batch 08B-P2 adds a narrow transactional execution boundary: persisted proposal -> integrity/fingerprint validation -> trusted approval and stale-state validation -> handler dispatch. The planner and ordinary ingestion cannot invoke a caller-defined mutation path. Only `DEFER_FOR_REVIEW` is currently dispatched to a handler; lifecycle handlers are intentionally pending.

Batch 08B-P3 fills three handlers within that same boundary. Lifecycle state, immutable version snapshot, decision, affected-memory links, audit entry, and durable execution identity are written atomically after all persisted-proposal checks. It adds no public approval endpoint or extra authorization layer.

Batch 08B-P4 adds a temporal replacement handler inside the same transaction. It refreshes the mutable predecessor/successor before mutation, rechecks expected version/status, then records both version snapshots, the directed relationship, decision/audit, and replay identity together.

Batch 08B-P5 completes executor handler dispatch. Refinement and duplicate merge remain narrow operations inside the existing transaction: proposal allowlists and equivalence checks run before mutation; provenance is represented by existing directed relationships and JSON evidence IDs rather than a new evidence-copying store.

Batch 08B-P6 validates the complete executor with a disposable migrated database. The diagnostic deliberately stops at persisted approved proposals: automatic planner conversion and asynchronous execution remain future work.

Modular monolith: FastAPI exposes typed contracts; services own distinct rules; SQLite is the source of truth; adapters isolate models. Ingestion writes, query reads only. NetworkX is recreated from persistent entities and relationships, never independently authoritative.

```mermaid
flowchart LR
 I[Input API]-->V[Validation & extraction]
 V-->C[Candidate retrieval]
 C-->A[Semantic/NLI analysis]
 A-->T[Temporal + context]
 T-->P[Provenance]
 P-->R[Resolution]
 R-->D[(SQLite)]
 D-->G[Derived NetworkX graph]
 R-->E[Decision/audit explanation]
```

```mermaid
flowchart LR
 Q[Query API]-->QI[Interpret time/context/entity]
 QI-->D[(SQLite candidates)]-->F[Validity/context/conflict filters]
 F-->K[Rank evidence]-->O[Answer with provenance]
```

Components: input/API validates boundaries; ingestion orchestrates writes; extraction produces candidate facts; semantic adapter embeds and ranks; contradiction adapter produces NLI evidence; temporal service evaluates interval overlap; provenance scores source/evidence; resolution applies deterministic policy; repositories transact persistence; graph service derives traversal views; retrieval ranks eligible memories; audit service explains every material decision; frontend renders dashboard. Service interfaces exchange typed schemas, not ORM objects.

Batch 06B adds `services/contradiction/nli.py` (lazy, locked CPU model adapter) and `services/contradiction/engine.py` (pure read-only policy). `schemas/contradiction.py` holds inspectable typed predictions and comparison results. The adapter uses the ignored project `model_cache/hub` cache, pinned revision, `trust_remote_code=False`, and local-only inference by default.

Batch 06C adds a synchronous application service between committed ingestion and conflict persistence. It uses the existing candidate service, then writes conflict/evidence/audit rows in one short transaction after model inference completes.

Target layout is deliberately deferred until Batch 02: `backend/app/{api,core,db,models,schemas,services,adapters,repositories}`, `frontend/src`, `data/{demo,evaluation}`, `evaluation`, `scripts`, `docs`. Mermaid source is documentation, not a deployed graph.
