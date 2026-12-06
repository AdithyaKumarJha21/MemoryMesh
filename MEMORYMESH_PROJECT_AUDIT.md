# MemoryMesh Project Audit and MVP Gap Analysis

Audit date: 2026-12-06. This is a read-only technical audit of commit `c6adb29`.
No implementation files were changed and no commit was created.

## A. Executive status

MemoryMesh has a substantial, tested backend engine through Batch 08C-2:
SQLite persistence, deterministic ingestion, semantic candidate retrieval, hybrid
contradiction analysis, temporal utilities, resolution planning, persisted
proposals/approvals, and transactional lifecycle handlers.

It is **not submission-ready as a demonstrable application**. FastAPI exposes
only health/readiness and the React application is an intentionally disabled
Batch-02 overview. A judge cannot ingest, inspect, query, review, graph, or
timeline a memory through the shipped API/UI.

The critical path is API/UI/retrieval integration, not another planner or
executor redesign.

## B. Current repository state

| Item | Actual state |
|---|---|
| Branch / commit | `main` at `c6adb29 Integrate automatic contradiction-aware memory resolution pipeline` |
| Recent commits | `40d6716` (08C-1), `e68fee3` (08B-P6), `892d851` (08B-P5), `9b39155` (08B-P4), `5cafc9d` (08B-P3), `7da30c9` (08B-P2), `a0af8c5` (08B-P1) |
| Recorded regression | 101 passed, 54 warnings in 106.63 seconds. Fresh audit collection: 101 tests; targeted system tests: 4 passed. |
| Warnings | Existing Alembic `path_separator` deprecation in migrated-DB tests. |
| Working tree | No tracked modifications. Pre-existing untracked `backend/alembic/MemoryMesh_migration_repair/`, `migration_review/`, `migration_review.zip`, and `tatus --short`. Git cannot read `.pytest_p2_manual_validation/`. |
| Runtime DB | `data/memorymesh.db` exists (4 KiB), but `alembic current` emitted no revision. The API does not migrate automatically. |
| Git hygiene | No model cache, virtual environment, node modules, or runtime database is tracked. |
| AI cache | 34 local cache files are present, including the pinned NLI cache; weights remain ignored/untracked and are not part of submission. |

Relevant layout, excluding virtual environments, weights, node modules and
temporary/review folders:

```text
backend/
  app/{api,core,db,models,repositories,schemas,services}/
  alembic/{env.py,versions/0001..0005}
  tests/{unit,integration}/
  requirements*.txt
frontend/
  src/{App.tsx,main.tsx,styles.css,services/api.ts}
  package.json / Vite configuration
scripts/
  check_{environment,database,models,nli,semantic,contradiction,
         conflict_pipeline,temporal,resolution_policy,resolution_execution}.py
docs/  README.md  AGENTS.md  .env.example
```

Installed/imported backend dependencies: FastAPI 0.165.0, SQLAlchemy 2.1.9,
Alembic 1.20.1, NumPy 2.5.5, NetworkX 3.7. Frontend packages: React 19.3.1,
TypeScript 7.0.2, Vite 8.4.0, Tailwind 4.3.5. Cytoscape, charting, router, and
HTTP-client packages are not installed.

## C. Actual architecture and memory pipeline

| Area | Actual implementation | Production workflow | Evidence |
|---|---|---|---|
| Ingestion | `services/ingestion.py` | Called by `MemoryPipeline`; no route | ingestion/idempotency tests |
| Embeddings/candidates | `services/semantic.py` | Called by conflict integration/pipeline | semantic tests/diagnostics |
| Contradiction | `services/contradiction/*` | Called by pipeline; persists conflicts | contradiction/conflict tests |
| Temporal | `services/temporal/*` | Called by pipeline/planner/executor | temporal/boundary tests |
| Planning | `services/resolution/planner.py` | Called by pipeline | 20-scenario policy diagnostic |
| Proposals/approval | builder/repository/provider | Called by pipeline/executor | persistence/approval tests |
| Execution | `executor.py` | Called by pipeline/review continuation | lifecycle/replay/rollback tests |
| Retrieval | repository + temporal helpers | Not exposed as a service/API/UI | persistence/temporal tests |
| Graph | persisted relationships | No graph projection/query/UI | no graph implementation |

`MemoryPipeline.process()` composes:

1. `IngestionService.ingest` (pending memory, evidence, version/audit and
   idempotency record).
2. `ConflictIntegrationService.analyze` (embedding, candidates, hybrid
   contradiction analysis, explainable conflict persistence).
3. `TemporalEngine.assess`.
4. `ResolutionPlanner`, `ProposalBuilder`, and `ProposalRepository`.
5. `ApprovalProvider` for narrow policy approval, or a separate durable
   `DEFER_FOR_REVIEW` proposal.
6. `ResolutionExecutor`.

`MemoryPipelineResult` distinguishes proposed from executed action and returns
IDs, candidate/conflict references, temporal/contradiction evidence, approval
and execution state, reasons/warnings, replay status, and model availability.
Model work precedes executor writes. Exact ingestion replay returns a completed
decision rather than replanning against mutated state.

This is a reusable backend service, **not an API or UI workflow**.

### Trust and automatic authorization

Automatic policy only permits `INSERT_NEW`, `COEXIST`, `REPLACE`, and
exact `MERGE_DUPLICATE` when evidence belongs to a persisted source with both
`source_type=VERIFIED_RECORD` and `verification_status=VERIFIED`. Similarity,
NLI, and extraction success are not authority. `MODIFY` and `REJECT` require
an exact persisted proposal plus local trusted-review approval through
`continue_local_review(proposal_id, approval_id)`.

This is not authentication or external fact verification. The ingestion service
looks up a source solely by name. A code-level caller can name a pre-existing
verified source and thereby attach its evidence to a new memory. No public
ingestion endpoint currently exposes this, but a future request DTO must not
allow arbitrary verified source selection. Use fixed local fictional verified
sources seeded through an operator-only path.

| Action | Handler | Automatic policy | Local review | API/UI today |
|---|---|---|---|---|
| INSERT_NEW | Yes | Eligible verified deterministic case | Yes | No |
| COEXIST | Yes | Eligible verified scope case | Yes | No |
| REPLACE | Yes | Verified source + explicit boundary | Yes | No |
| MERGE_DUPLICATE | Yes | Eligible exact duplicate | Yes | No |
| MODIFY | Yes | No | Required | No |
| REJECT | Yes | No | Required | No |
| DEFER_FOR_REVIEW | Yes | Non-authoritative | Not needed | No |

## D. Requirement matrix

| Requirement | Status | Actual evidence and remaining work |
|---|---|---|
| FR-001 validated claim/source/context/time ingestion | PARTIAL | Narrow runtime parser and structured input persist source/evidence; no HTTP contract; source lookup is name-only. |
| FR-002 structured normalization | PARTIAL | Deterministic runtime-version grammar only; no broad extractor. |
| FR-003 persistence/audit/restart | COMPLETE | ORM, Alembic 0001–0005, transactions, evidence/version/conflict/decision/audit tests. |
| FR-004 semantic plus structured candidates | COMPLETE (service) | Hybrid candidate service is invoked by pipeline; no user API/UI. |
| FR-005 duplicate/contradiction classification | COMPLETE (service) | Hybrid rules/NLI and persisted conflicts; degraded model handling tested. |
| FR-006 explainable lifecycle actions | COMPLETE (engine), PARTIAL (MVP) | Seven handlers exist but are not exposed through app. |
| FR-007 intervals/current/history/future | PARTIAL | Strong executor temporal checks; unsafe/incomplete retrieval utilities and no endpoint. |
| FR-008 provenance/reliability/independence | PARTIAL | Fields/evidence links and duplicate metadata exist; no reliability/confidence policy or display. |
| FR-009 contextual retrieval | PARTIAL | Basic helper methods only; no read-only retrieval service/API/UI. |
| FR-010 graph | NOT IMPLEMENTED | Relationships persist; no NetworkX projection, endpoint, or visualization. |
| FR-011 human review | PARTIAL | Internal exact-proposal path only; no operator API/UI. |
| FR-012 dashboard/timeline/conflict explanation | NOT IMPLEMENTED | Frontend is a scaffold. |
| NFR-001 local CPU/degradation | COMPLETE | Lazy local adapters and unavailable-model tests. |
| NFR-002 typed/safe/configurable | PARTIAL | Typed ORM/Pydantic exists; no public request safety/pagination/write surface. |
| NFR-003 reproducible policy/audit | PARTIAL | Fingerprints/versions/audit exist; no user-facing explanation/replay export. |
| NFR-004 modular monolith | COMPLETE | Service boundaries are present. |

## E. Batch audit

| Batch | Status | Evidence |
|---|---|---|
| 01 specification | COMPLETE | Project/requirements/architecture/compliance docs. |
| 02 initialization | COMPLETE | FastAPI/Vite/config/startup scripts/dependency locks. |
| 03 persistence | COMPLETE | SQLite records/repositories/Alembic/tests. |
| 04 ingestion | PARTIAL | Deterministic parser and idempotency; no public request path. |
| 05 semantic | PARTIAL | MiniLM candidate service; no query ranking endpoint/UI. |
| 06 contradiction | COMPLETE service / PARTIAL demo | Hybrid engine and conflict persistence; no presentation/review UI. |
| 07 temporal | PARTIAL | Interval/timeline utilities and executor protections; no integrated retrieval API. |
| 08A planning | COMPLETE | Planner, 20-scenario diagnostic, non-mutation tests. |
| 08B execution | COMPLETE | All handlers, durable proposals/approvals/replay, rollback/reopen diagnostics. |
| 08C automatic pipeline | PARTIAL | 08C-1/2 code/tests exist; no API/UI and no 08C-3 acceptance. |
| 09 provenance/confidence | PARTIAL | Fields and relationship metadata exist; no traversal/confidence feature. |
| 10 retrieval/graph | NOT IMPLEMENTED | Helpers only; no production retrieval/graph. |
| 11 backend API | NOT IMPLEMENTED | Health/readiness only. |
| 12 frontend | NOT IMPLEMENTED | Health overview only. |
| 13 advanced capability | NOT IMPLEMENTED | No dependency impact/bitemporal/advanced extraction. |
| 14 evaluation | NOT IMPLEMENTED | Plan only; no data/baseline/metrics runner. |
| 15 deployment/submission | PARTIAL | Local setup/disclosures exist; no runnable demo/release verification. |

## F. Provenance, retrieval, and graph

Persisted provenance includes source identity/type/reference/declared reliability
(nullable)/verification status; evidence timestamps/text/reference/extraction
confidence; optional memory/decision confidence fields; semantic similarity/NLI
prediction fields in comparisons; conflicts; decision traces; and audit events.
`MERGE_DUPLICATE` writes a `SUPPORTS` relation with evidence IDs and
`independent_corroboration: false`; `MODIFY` writes `REFINES`; `REPLACE`
writes `SUPERSEDES`. Evidence stays with its original memory.

Missing: reliability aggregation, calculated/displayed confidence, evidence
traversal service, source UI, and provenance API. Minimum demonstrable feature:
a memory-detail/provenance DTO that returns source/evidence, decision trace,
audit, and relationships. Present declared reliability, extraction confidence,
semantic similarity, and NLI values separately; do not fabricate a single
probability.

`TemporalEngine.candidates_at` and `timeline`, plus
`MemoryRepository.valid_at`, are useful starting points but are not safe final
retrieval. `valid_at` and `candidates_at` use null/default logic rather than
consistently applying stored `KNOWN`/`UNBOUNDED`/`UNKNOWN` metadata. They
can treat legacy/unknown null bounds as applicable. They also do not consistently
filter lifecycle state or suppress incorporated duplicates/refinements.
`candidates_at` has current/review/unknown groups but no explicit future group.

The retrieval MVP must use the shared interval utility plus persisted boundary
kinds; return CURRENT/HISTORICAL/FUTURE/UNKNOWN; exclude REJECTED; and suppress
a pending record only if both its committed decision and `SUPPORTS`/`REFINES`
link establish incorporation. Do not use status alone.

The relationship enum permits `SUPERSEDES`, `CONTRADICTS`, `SUPPORTS`,
`REFINES`, `DEPENDS_ON`, `DERIVED_FROM`, and `RELATED_TO`. Executor code
actually writes only SUPERSEDES/SUPPORTS/REFINES. Contradictions are `conflicts`
rows, not relationship rows. No graph builder uses NetworkX; no graph endpoint
exists. NetworkX is installed; Cytoscape.js is not. The simplest graph MVP is a
bounded read-only node/edge DTO from memories, relationships, and conflict edges,
rendered as a small SVG/textual relationship panel in React.

## G. API and frontend audit

Actual FastAPI routes:

| Method | Route | Schema | Actual behavior |
|---|---|---|---|
| GET | `/api/v1/health` | none -> `HealthResponse` | Functional process-health route. |
| GET | `/api/v1/ready` | none -> `ReadinessResponse` | Configuration/database probe; misleadingly says engine is not implemented. |

`test_system.py` passed health/readiness/OpenAPI/CORS checks, proving app
creation/test-client behavior, not a manually started server. Direct route
inspection found only `GET /api/v1/health` and `GET /api/v1/ready` (plus FastAPI
docs routes). CORS permits only GET, so POST ingestion/review needs an explicit
method update. The frontend production build also succeeded with Vite/TypeScript;
that validates the scaffold build, not product workflow integration.

Minimum endpoints: `POST /memories:ingest`, `GET /memories`,
`GET /memories/{id}`, `GET /queries`, `GET /conflicts`,
`POST /proposals/{id}:review` (local-only), `GET /timeline`, and
`GET /graph`. Put provenance in the memory-detail response. Dashboard counts
can use list/conflict results; do not create an evaluation endpoint before
metrics exist.

Frontend is a single `App.tsx` health/readiness screen. It has disabled buttons
for Memory Explorer, Conflict Center, Graph, Timeline, Query Playground, and
Sources. `api.ts` defines only two GET calls. No router/form/graph/timeline/
review/provenance functionality exists. Fastest UI: retain one page and use
local-state tabs for ingest, query, detail/provenance, conflicts/review, and
timeline; use Tailwind cards/tables and a small SVG relationship view.

## H. Diagnostics, evaluation, and local run

Actual diagnostics: environment, database, model/NLI, semantic, contradiction,
conflict pipeline, temporal, resolution policy, and resolution execution. Strong
correctness evidence includes the 20 planner scenarios and 24 persisted-executor
scenarios, plus the 101 tests. These are correctness diagnostics, not
statistical model evaluation.

No evaluation data, `evaluation/` directory, baseline runner, or generated
precision/recall/F1/latency output was found. Minimum honest evaluation is a
small versioned fictional scenario fixture plus a script comparing labelled
outcomes with an append-only same-entity/predicate baseline. Report raw scenario
counts, actual latencies, and any unavailable model failures; do not fabricate
metrics.

Local setup after a clone:

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-ai.txt
.\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
Set-Location frontend; npm.cmd install; npm.cmd run dev
```

The app can be localhost-only; no paid cloud is needed. Model cache is ignored,
so a fresh clone must either document model preparation or demonstrate the
safe-degraded path. Documentation is inconsistent: README/MEMORY_ENGINE retain
historical paragraphs claiming handlers/engine are unimplemented, and
THIRD_PARTY both reports NLI availability and later says weights are unavailable.

## I. Critical blockers

| Priority | Problem | Location / correction | Demo impact |
|---|---|---|---|
| P0 | No product API | `main.py`, `api/routes/system.py`: bind existing pipeline/retrieval/models to typed routes. | Blocks user demo. |
| P0 | Frontend is scaffold | `frontend/src/App.tsx`, `api.ts`: implement workflow screens. | Blocks user demo. |
| P0 | Retrieval semantic inconsistency | `persistence.py:valid_at`, `temporal/engine.py:candidates_at`: use shared boundary helper and authoritative filtering. | Blocks honest history/current demo. |
| P1 | Verified-source spoofing by name | `ingestion.py`: restrict fixed verified source selection to local operator path. | Trust limitation; manageable for fictional local demo. |
| P1 | Stale readiness/UI/docs | `system.py`, frontend, README, THIRD_PARTY. | Misleads judges. |
| P1 | No graph projection | no service/API/UI. | Official output gap. |
| P1 | No evaluation fixture/results | no data/baseline runner. | Weak judging evidence. |

No observed blocker needs a new architecture, paid service, or model redesign.

## J. Why iterations were repeated

Observed causes: highly restrictive micro-batches forbade the next necessary
integration (08A forbade execution; 08B initially forbade automatic integration;
08C implemented a service but not API/UI), historical migration repair consumed
time, model-backed tests are slow (latest full run about 107 seconds), Windows
temporary-directory permissions produced warnings, and stale documentation
survived later commits. There is no evidence that a local coding sandbox blocked
the core work. The project now needs one authorised vertical-slice task, not
another isolated foundation/diagnostic task.

## K. Fastest MVP plan

1. **API + trust-safe ingestion, 3–5 h.** Add typed session-backed ingest,
   list/detail/conflict routes. Wire `MemoryPipeline`; allow POST CORS. Seed
   only fixed, clearly fictional local verified sources. Acceptance: ordinary
   claim defers; verified claim executes an eligible action; response separates
   proposed/executed.
2. **Boundary-safe retrieval/provenance, 3–5 h.** Add a read-only retrieval
   service using shared intervals and stored kinds; return current/history/
   future/unknown plus source/evidence/decision/relationship explanation.
   Acceptance: no writes; scheduled replacement and unknown bound behave safely.
3. **Frontend demo workflow, 4–7 h.** Replace disabled overview with ingest,
   query, memory detail/provenance, conflict/review, and timeline local tabs.
   Acceptance: a localhost user completes the fictional demo end-to-end.
4. **Graph/review polish, 2–4 h.** Add bounded graph endpoint and simple SVG or
   textual relationship view; expose local-only exact review for MODIFY/REJECT.
5. **Evaluation/docs/rehearsal, 2–4 h.** Add a small labelled fictional fixture,
   capture real output, reconcile stale docs, verify migrations, build UI, and
   rehearse the demo.

Critical path: 1 -> 2 -> 3. Cut bitemporal querying, dependency impact, LLM
extraction, authentication/multitenancy, cloud deployment, animation, and
large-scale benchmark work before cutting that path.

## L. Information needed and recommended next prompt

No missing information is needed to start the MVP vertical slice. The only
helpful product choice is the two or three fictional scenarios to feature:
recommended ordinary conflict -> defer, verified timed migration -> replace, and
context-separated coexistence. Confirm the local MVP may use fixed seeded
fictional verified sources and an explicitly labelled local operator review path,
without claims of authentication or external verification.

Do not ask for another planner/executor foundation, migration reconstruction, or
documentation-only gate before the demo works. The existing batch restrictions
should be superseded by a vertical-slice request.

Recommended next Codex prompt:

> Implement the local MemoryMesh MVP vertical slice. Wire the existing
> MemoryPipeline into typed FastAPI ingestion/list/detail/query/conflict routes;
> implement boundary-safe contextual retrieval and provenance; replace the
> frontend scaffold with functional ingest/query/detail/timeline UI; use only
> clearly labelled fictional local verified sources; add targeted tests and
> update docs. Do not redesign planner/executor/authentication or add cloud
> services.

## M. Submission readiness

**Backend engine:** strong hackathon prototype with real transactional evidence.
**Application/demo:** not ready until API, retrieval, and frontend vertical slice
are complete. The best honest submission narrative is: ingest fictional
conflicting/timed/contextual claims, show execute versus defer, query a time and
context, inspect source/evidence/version/relationship reasoning, and show a
minimal timeline/graph.

## Audit verification

No second full regression was run for this audit. Targeted checks were:

```text
python -m pytest backend/tests --collect-only -q  # 101 collected
python -m alembic -c backend/alembic.ini current  # no revision on untouched runtime DB
frontend: npm.cmd run build                       # succeeded
```

The recorded full-suite evidence remains `101 passed, 54 warnings in 106.63s`.

