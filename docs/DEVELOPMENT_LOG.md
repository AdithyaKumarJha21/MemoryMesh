# Development Log

## 2026-12-06 — Final MVP backend vertical slice

Added typed FastAPI routes for ingestion, memory/history/provenance, contextual query, conflicts, proposals/local review, graph, timeline, sources, dashboard statistics, and explicit evaluation-unavailable status. Added read-only retrieval, provenance traversal, and graph projection services; readiness now checks the Alembic head schema. Added isolated `scripts/seed_demo.py` and `docs/FRONTEND_API_CONTRACT.md`. The existing runtime database is preserved; demo initialization targets `data/demo_memorymesh.db` only.

## 2026-12-02 — Batch 08C-2 production resolution pipeline

Added `MemoryPipeline` and its typed result contract. The pipeline uses existing ingestion, conflict integration, temporal reasoning, planner, proposal builder/repository, approval provider, and transactional executor. Internal policy accepts only persisted `VERIFIED_RECORD` evidence marked `VERIFIED` for narrow deterministic actions; ordinary or model-only evidence safely defers. Fixed two discovered integration defects: known boundary metadata was incorrectly treated as unknown by proposal/temporal conversion, and a replayed ingestion could otherwise build a fresh stale proposal after a completed decision. Added migrated-SQLite integration coverage with synthetic fixtures; no public approval route or external factual verification is claimed.

## 2026-12-01 — Batch 08C-1 proposal construction

Added a production `ProposalBuilder` that converts actual persisted planner output to deterministic executable proposals, records current state expectations through the existing repository, and safely emits deferred proposals for missing evidence, boundaries, canonical targets, refinement details, or equivalence. It neither approves nor executes. Smoke validation: 3 existing proposal tests passed.

## 2026-12-01 — Batch 08B-P6 final executor validation

Added and ran the disposable Alembic-head `check_resolution_execution.py` diagnostic. All 24 persisted execution scenarios passed using actual production repositories, approval provider, executor, temporal utilities, ingestion preview, and planner instantiation with synthetic evidence/reviews. It verified all handlers, temporal transitions, refusal safety, replay, rollback, reopen persistence, unrelated conflicts, and a two-session competing replacement attempt. No automatic planner-to-executor integration is claimed.

## 2026-12-01 — Batch 08B-P5 refinement and duplicate merge

Implemented the final executor handlers. MODIFY applies only approved context refinements, note metadata, or non-destructive object-type corrections to an active canonical memory; protected internal metadata and factual changes fail. Context/object-type changes invalidate stored embeddings. MERGE_DUPLICATE requires exact fact/context/temporal applicability and preserves both memory/evidence rows, linking duplicate to canonical through `SUPPORTS` metadata that explicitly rejects independent-corroboration inference. Both paths append decisions, affected records, audit events, durable executions, and required version snapshots atomically. Focused P5 executor/lifecycle suite: 44 passed, with only existing Alembic `path_separator` warnings.

## 2026-12-01 — Batch 08B-P4 temporal replacement

Implemented transactional authorized `REPLACE`. It requires one matching predecessor, explicit identical context/property scope, a verified successor start/effective boundary, and explicit known/unbounded predecessor bounds. Current succession closes the predecessor at the boundary and marks it `SUPERSEDED`; future succession records the boundary but leaves predecessor `ACTIVE` and successor `SCHEDULED`. Historical, stale, workspace/context mismatched, legacy, malformed, and incompatible authority paths fail without mutation. Each success persists both version snapshots, forward `SUPERSEDES`, decision/affected records, audit, and execution replay identity. Focused replacement/lifecycle/executor suite: 32 passed, with only existing Alembic `path_separator` warnings.

## 2026-12-01 — Batch 08B-P3 lifecycle execution

Implemented the approved persisted-proposal handlers for `INSERT_NEW`, `COEXIST`, and `REJECT`. Each execution atomically updates only the incoming memory, appends a version snapshot, records a decision and affected-memory links, writes an audit event, and records a replay identity. Insert/coexist derive `ACTIVE`, `SCHEDULED`, or `EXPIRED` from explicit shared temporal semantics; unknown applicability does not activate. Coexist rechecks context/interval/cardinality compatibility without mutating existing records. Rejection preserves statement, evidence, provenance, and unrelated conflicts. Migrated SQLite focused lifecycle and executor suite: 23 passed, with only existing Alembic `path_separator` warnings.

## 2026-12-01 — Batch 08B-P2 executor integration

Integrated `ResolutionExecutor` with persisted, fingerprint-validated executable proposals and durable trusted approvals. Requests are identity-only; the executor revalidates workspace, target/incoming identities, evidence applicability, versions, statuses, temporal expectations, conflicts, and approval eligibility before dispatch. `DEFER_FOR_REVIEW` remains the sole implemented handler. The other six actions return an explicit unimplemented result after validation and leave storage unchanged. Migrated disposable-SQLite integration coverage exercised all 18 requested scenarios; focused result: 14 passed with only the existing Alembic `path_separator` warning.

## 2026-12-01 — Batch 08A final validation

All twenty production-planner diagnostics passed. Shared temporal utilities, idempotency checks, and an Alembic-head fresh-session snapshot proof of non-mutation passed.

## 2026-12-01 — Batch 08A-FIX

Added trusted evidence authorization contracts and reachable non-mutating MODIFY/REJECT planner paths. Untrusted first facts now defer rather than becoming authoritative. Trusted fixtures are an internal service boundary only, not authentication or source-reliability scoring.

## 2026-12-01 — Batch 07

Added typed temporal contracts, UTC half-open interval utilities, read-only effective-state and transition assessment, timeline reconstruction, and as-of candidates. Explicit migrations make non-mutating successor-boundary proposals; late historical/future/unknown/overlap cases remain distinct. Null validity boundaries are deliberately conservative pending explicit schema semantics.

## 2026-12-01 — Batch 06C

Integrated persisted pending-memory ingestion, MiniLM candidate retrieval, hybrid comparison, and conflict persistence. Definite contradictions create `OPEN` records; potential conflicts create `UNDER_REVIEW` records; all others create none. Evidence is JSON-safe metadata. Re-analysis and idempotent ingestion are persistence-safe. Focused integration tests injected failures after conflict writes and during ingestion and verified fresh-session rollback integrity; no lifecycle state is changed.

## 2026-12-01 — Batch 06B

Implemented a lazy, thread-safe, local-only CPU NLI adapter with pinned revision, verified label map, finite-score validation, typed predictions, and explicit unavailable errors. Added a read-only hybrid engine with cardinality registry, language-qualified runtime slots, entity/property/context/half-open interval gates, bidirectional NLI for equivalent claims, and rule/model disagreement recording. `scripts/check_contradiction.py` executed twelve scenarios; all expected classifications matched. The real raw runtime/cafeteria model result was contradiction 0.9991632699966431, but the hybrid result was `UNRELATED` because the predicates are independent. No memory status, validity, conflict, or decision rows are written.

## 2026-12-01 — Batch 06A

Diagnosed the NLI failure as an incomplete local cache: the pinned snapshot had configuration/tokenizer metadata but no weight file. No active offline environment variables were present; Hugging Face Hub was 2.5.0 and 119,604,273,152 bytes were free before retrieval. Retrieved only required public model artifacts into ignored `model_cache/`, including `model.safetensors` (567,605,820 bytes), for revision `fa2804872c3b4bd748f38c0185cc85775361e735`. `scripts/check_nli.py` pins the revision and prohibits remote code and network lookup. Strict offline CPU inference succeeded with labels `{0: contradiction, 1: entailment, 2: neutral}`: entailment for the version paraphrase; contradiction for exclusive-version, unrelated cafeteria, competing sole-manager, explicit-negation, and same-server different-version/time fixtures; neutral for development versus production context. This validates only model availability/behavior; no contradiction engine or lifecycle change was added.

## 2026-12-01 — Batch 05

Added a lazy CPU MiniLM embedding adapter, finite-vector cosine validation, deterministic embedding text, persisted vector metadata, and hybrid structured/semantic candidate pooling. Real offline cached MiniLM diagnostic ran: dimension 384; paraphrase similarity 0.9317087783680394; different Python version 0.9637156473531915; unrelated cafeteria statement 0.03345661016435115. The high version similarity is recorded as a retrieval signal, not a duplicate or contradiction decision. Backend suite: 12 passed. NLI remains unavailable.

## 2026-12-01 — Batch 04

Implemented an internal deterministic runtime-version ingestion service and preview. Supported claims preserve raw text, normalize entity keys, retain version strings, extract supported environment/date metadata, link source/evidence/history/audit records, and persist only pending-verification candidates. Unsupported and negated claims require review without writes. Exact idempotency-key replay was validated. Full backend suite: 11 passed. No NLI, semantic retrieval, duplicate merge, contradiction detection, or automatic resolution was implemented.

## 2026-12-01 — Batch 03

Verified the clean Batch 02 repository and seven existing tests. Added Alembic 1.20.1, SQLAlchemy persistence models, SQLite engine/session configuration, an initial migration, Pydantic persistence contracts, repositories, readiness database connectivity reporting, and an ignored database diagnostic. Ran the complete backend suite: 10 passed. Exercised initial migration, current revision check, downgrade, and re-upgrade on a disposable SQLite database. The Server A scenario was a manual persistence fixture; no AI lifecycle or contradiction inference was implemented. NLI artifact status remains pending.

## 2026-12-01 — Batch 02

Initialized local Git (identity was already configured) and created an initial Batch 02 commit, added ignore and environment templates, created `.venv` with Python 3.14, and installed core/development/AI dependency groups. `pip check` passed. Created the FastAPI health/readiness scaffold, local React/Vite/Tailwind shell, diagnostics, and startup scripts. Backend test run: 7 passed in 2.58s on the final run. Frontend TypeScript check and production build passed after adding standard React type declarations. Local backend `/api/v1/health`, `/api/v1/ready`, and `/openapi.json` were HTTP-verified. Browser inspection at `http://localhost:5173` verified frontend-to-backend connection and truthful capability labels; servers were stopped after validation.

The embedding model loaded on CPU, produced 384-dimensional vectors, and reported cosine similarities 0.9208 (paraphrase), 0.9721 (version change), and 0.0446 (unrelated). The selected NLI model metadata downloaded but its weights were unavailable in the local cache; no NLI inference result is claimed. This leaves Batch 02 partially complete.

## 2026-12-01 — Batch 01 Validation

Final document checks confirmed all 20 required documents, official-output mapping, P0 requirement-to-test mapping, and no application directories beyond `docs`.

## 2026-12-01 — Batch 01

Created the master specification documents and persistent agent guidance. Inspected workspace and development commands without installation, model download, or application scaffolding. Observed Python 3.14.0, Node 24.11.1, npm 11.18.0 via `npm.cmd`, Git 2.52.0, VS Code command availability, and Windows 10 Home Single Language. WMI/system memory/GPU inspection was permission-restricted; record is incomplete. Batch 01 completion is contingent on final consistency review recorded below.
