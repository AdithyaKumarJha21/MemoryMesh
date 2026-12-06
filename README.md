# MemoryMesh

## Final MVP backend

The backend exposes a usable local API under `/api/v1` for ingestion, contextual retrieval, provenance/history, conflicts, graph, timeline, sources, dashboard statistics, and trusted local review. The React/TypeScript frontend is an interactive local operator console with Overview, Ingest Memory, Memory Explorer, Conflict Center, Knowledge Graph, Timeline, Query Playground, Sources, and Evaluation views. Initialize an isolated synthetic demo with `python scripts/seed_demo.py`; start the backend with `python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000`, then start the frontend with `Set-Location frontend; npm.cmd run dev`. See `docs/FRONTEND_API_CONTRACT.md` for request/response examples.

## Batch 08C-2 production pipeline

`MemoryPipeline.process(...)` is the reusable ingestion-to-resolution operation. It composes ingestion, embedding/candidate analysis, contradiction/conflict analysis, temporal assessment, planning, executable-proposal persistence, approval validation, and transactional execution. Its typed result distinguishes the proposed action from the action actually committed, exposes model availability/degradation, reason codes, conflict/candidate references, and review state.

Only persisted `VERIFIED_RECORD` evidence with `verification_status=VERIFIED` can support the narrow deterministic internal-policy actions: `INSERT_NEW`, `COEXIST`, `REPLACE`, and exact `MERGE_DUPLICATE`. Ordinary ingestion, similarity, and NLI output never self-authorize mutation; unsafe cases retain their proposal and receive a durable `DEFER_FOR_REVIEW` execution. `MODIFY` and `REJECT` require the existing internal local-review continuation with the exact persisted proposal fingerprint and approval ID. This is not full authentication or complete multi-tenant isolation.

## Batch 08B-P2 executor foundation

Resolution execution now accepts only an execution ID, persisted proposal ID, expected proposal fingerprint, and (for authoritative actions) persisted approval ID. The executor reloads and validates the durable proposal, approval, evidence, scope, versions, lifecycle state, and temporal preconditions. `DEFER_FOR_REVIEW` is the only implemented handler; the other six actions return `HANDLER_NOT_IMPLEMENTED` after validation and make no lifecycle changes.

## Batch 08B-P3 lifecycle handlers

`INSERT_NEW`, `COEXIST`, and `REJECT` now execute only from an approved persisted proposal. They append a memory version, resolution decision, affected-memory records, audit event, and durable execution record atomically. `REPLACE`, `MODIFY`, and `MERGE_DUPLICATE` remain intentionally unimplemented.

## Batch 08B-P4 temporal replacement

`REPLACE` now applies an approved half-open temporal succession: the successor points to the prior memory with `SUPERSEDES`; the predecessor gains the exact verified end boundary and becomes `SUPERSEDED` once effective. Future successors are `SCHEDULED` while the predecessor remains active. Ambiguous legacy, historical, stale, cross-workspace, contextual, or overlapping-incompatible transitions are refused.

## Batch 08B-P5 final handlers

`MODIFY` makes only approved contextual, metadata-note, or object-type refinements to a canonical memory. `MERGE_DUPLICATE` preserves both facts and their evidence, keeping the duplicate pending and adding a provenance `SUPPORTS` link to the canonical memory. All seven resolution actions now have executor handlers; no public approval API, confidence scoring, or automatic planner-to-executor resolution is introduced.

## Batch 08B-P6 validation

`scripts/check_resolution_execution.py` runs 24 persisted, synthetic-evidence executor scenarios on a disposable Alembic-head SQLite database. It passed 24/24 scenarios, including all seven actions, boundary safety, replay, rollback, reopen persistence, and a separate-session competing-replacement check. Planner-to-executable-proposal conversion remains manual and trusted-review mediated.

## Batch 08C-1 proposal construction

`ProposalBuilder` converts persisted planner output into deterministic, fingerprinted executable proposals without approval or execution. Missing targets, evidence, refinement details, replacement boundaries, or duplicate equivalence safely become `DEFER_FOR_REVIEW` proposals.

## Batch 08A validation

All seven resolution actions are non-mutating plans only; lifecycle execution is not implemented.

**Memory that evolves, reasons, and remembers responsibly.**

MemoryMesh is a proposed conflict-aware, long-term memory engine for AI agents. It will ingest claims as structured, time-bounded, sourced memories; detect duplicate or conflicting claims; preserve history; and retrieve the evidence appropriate to a context and point in time.

Built for SpectoV National Hackathon 2026 (SNH'26), Artificial Intelligence track, problem `SNH-AI-03`: Conflict-Aware Long-Term AI Memory. The primary demonstration uses fictional enterprise IT knowledge such as server runtimes and deployment environments. Target users are AI-agent developers, enterprise-assistant teams, knowledge-management teams, and IT operations.

The proposed architecture is a Python/FastAPI modular monolith with SQLite as the authoritative store, NetworkX as a reconstructable derived graph, lightweight semantic/NLI adapters, and a React/TypeScript dashboard. Planned features include source provenance, temporal intervals, explainable lifecycle decisions, context-aware retrieval, historical queries, conflict review, graph exploration, and evaluation against a conventional retrieval baseline.

## Current status

**Batch 03 persistence foundation is implemented.** SQLite migrations, SQLAlchemy records, repositories, and persistence tests are available. Ingestion, AI reasoning, automatic lifecycle decisions, graph traversal, and memory-management APIs remain unimplemented. NLI weight validation remains pending.

The current MVP includes the persisted ingestion-to-resolution pipeline and the complete frontend console. The demo UI is intentionally local and transparent: it shows degraded model/readiness state, proposal and review boundaries, provenance, temporal intervals, and persisted outcomes without pretending that local review is production authentication or that all tenants are isolated.

## Local development

From the project root, create/recreate the Python environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-ai.txt
.\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head
```

Start the backend at `http://127.0.0.1:8000` (OpenAPI: `/docs`):

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

Start the frontend at `http://localhost:5173`:

```powershell
Set-Location frontend
npm.cmd install
npm.cmd run dev
```

Run checks:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -q
.\.venv\Scripts\python.exe scripts\check_database.py
.\.venv\Scripts\python.exe scripts\check_models.py
Set-Location frontend; npm.cmd run typecheck; npm.cmd run build
```

The model diagnostic is opt-in and loads/downloads model artifacts into the configured Hugging Face cache; it is not part of automated tests. Read [PROJECT_SPEC.md](docs/PROJECT_SPEC.md), [ENVIRONMENT.md](docs/ENVIRONMENT.md), and [TASKS.md](docs/TASKS.md) for scope and current limitations.

## Batch 06B: read-only contradiction analysis

`backend/app/services/contradiction/` combines structured entity, predicate, context, half-open validity interval, and property-cardinality checks with optional local NLI evidence. It never writes memories or changes lifecycle state. Run the offline diagnostic from the project root with `HF_HOME=model_cache`, offline variables, and `PYTHONPATH=backend`: `\.venv\Scripts\python.exe scripts\check_contradiction.py`.

Batch 06C adds `ConflictIntegrationService.ingest_and_analyze(...)`, which keeps the original pending-verification ingestion policy, retrieves candidates, records only explainable open/review conflicts, and performs no automated resolution. `scripts/check_conflict_pipeline.py` exercises the disposable real-model pipeline.
