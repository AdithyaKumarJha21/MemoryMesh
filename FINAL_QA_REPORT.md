# MemoryMesh Final QA Report

Date: 2026-12-06  
Commit audited: `c9ca199 Fix embedding adapter Hugging Face cache path`  
Branch: `main`

## A. Executive summary

**Verdict: READY WITH LIMITATIONS.** The local MVP starts, the seeded synthetic demonstration is reproducible, all backend tests pass, both pretrained models load offline through their production adapters, the frontend typechecks/builds, and all seven lifecycle actions are covered by persisted execution diagnostics. No P0 blocker was found. Browser-only visual interactions remain manual verification.

## B. Repository state

- Working tree was clean at audit start; no configured Git remote exists.
- Recent commits include the frontend, evaluation/submission package, and embedding cache fix.
- `.gitignore` excludes virtual environments, node modules, model caches, databases, pytest directories, migration-review artifacts, and accidental terminal output.
- No tracked secrets, credentials, model weights, runtime databases, caches, archives, or temporary test directories were found.
- Runtime/demo SQLite data remains ignored and was inspected non-destructively during this audit.

## C. Requirement compliance

| Requirement | Result | Evidence | Limitation |
|---|---|---|---|
| Long-term persistent memory | PASS | SQLAlchemy records, Alembic migrations, `backend/app/models/records.py` | SQLite/local scope |
| Validated claim ingestion | PASS | `IngestionService`, API validation, pipeline tests | Rule-based extraction scope |
| Conflict/contradiction reasoning | PASS | `services/contradiction/engine.py`, `scripts/check_contradiction.py` | Structural policy plus optional NLI |
| Temporal validity | PASS | shared `services/temporal/intervals.py`, temporal diagnostic | Unknown/legacy boundaries conservatively defer |
| Contextual applicability | PASS | context filters and contradiction classifications | Context schema is JSON |
| REPLACE | PASS | transactional lifecycle tests and `check_resolution_execution.py` | Trusted evidence/policy required |
| MODIFY | PASS | refinement lifecycle tests | Explicit field allowlist |
| COEXIST | PASS | lifecycle tests and seeded production/development facts | No automatic authority for ordinary input |
| REJECT | PASS | lifecycle tests and seeded rejected claim | Trusted review required |
| Provenance/evidence/history | PASS | provenance API, versions, relationships, audit records | Synthetic sources only |
| Confidence assessment | PARTIAL | qualitative VERIFIED/SUPPORTED/UNKNOWN policy | Not calibrated probability |
| Context-aware retrieval | PASS | `RetrievalService`, query API, boundary tests | Local dataset |
| Knowledge graph | PASS | `GraphService`, graph API and persisted relationships | Browser pan/zoom not independently exercised |
| Intentional conflicting demonstration | PASS | seeded Python migration and unsupported assertion | Synthetic enterprise IT data |

The P0/P1 traceability in `docs/REQUIREMENTS.md` is implemented; portal-specific requirements remain unverified as documented in `docs/SUBMISSION_CHECKLIST.md`.

## D. Environment and dependencies

The checked-in Python requirements/lock files and `frontend/package.json` declare the application dependencies. Observed environment: Python 3.14, CPU PyTorch 2.15.0, FastAPI, SQLAlchemy, Alembic, SQLite, NumPy, Sentence Transformers, Transformers, Node/npm, React, TypeScript, Vite and Tailwind. The frontend has no graph-specific third-party dependency; graph rendering is SVG in `frontend/src/App.tsx`.

`run_demo.ps1` uses the local virtual environment, the ignored `data/demo_memorymesh.db`, and starts backend/frontend without resetting existing data. It contains a predictable local-only review token by design; this is not production authentication.

## E. Database and persistence

Fresh Alembic migration setup is exercised by the integration fixtures and seed script through revisions 0001–0005. Seed output confirmed all migrations upgrade to head and persisted resolution records. Persistence tests cover entities, sources, memories, evidence, versions, relationships, conflicts, decisions, approvals, proposals, executions, audit events, idempotency and reopen/replay behavior. Foreign keys are enabled by the SQLite engine event hook.

## F. Production AI validation

Offline model diagnostic (with `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`) passed:

- MiniLM embedding model loaded on CPU; dimension `384`; genuine similarity scores: paraphrase `0.9208`, version change `0.9721`, unrelated `0.0446`.
- DeBERTa NLI loaded on CPU with pinned revision `fa2804872c3b4bd748f38c0185cc85775361e735`.
- Label map: contradiction, entailment, neutral.
- Genuine inference scores were returned for entailment and contradiction pairs.
- Production `EmbeddingService` and `NliService` both reported available; hybrid candidate similarity measured `0.9908683494366272`.
- Missing local artifacts remain safe: adapters raise unavailable errors and pipeline results report degraded model availability; they never authorize mutations.

The original unconfigured `check_models.py` invocation attempted network access and was stopped; the documented offline invocation completed successfully. This is a P2 diagnostic ergonomics issue, not a production startup defect.

## G. End-to-end pipeline

The production pipeline and integration tests cover natural and structured ingestion, normalization, sources/evidence, embeddings, hybrid retrieval, contradiction and temporal assessment, proposal persistence, approval validation, execution, replay, safe deferral, rollback and degradation. Ordinary ingestion cannot create verified evidence or self-authorize privileged actions. Structured API timestamp normalization was fixed in `backend/app/services/ingestion.py` and has a regression test.

## H. Seven resolution actions

`scripts/check_resolution_execution.py`: **24/24 passed**. This includes persisted outcomes, replay protection, rollback, reopen, stale-state protection and all seven actions:

| Action | Result | Authority |
|---|---|---|
| INSERT_NEW | PASS | Internal policy only with verified-record evidence |
| REPLACE | PASS | Verified explicit succession or trusted review |
| MODIFY | PASS | Narrow trusted local review |
| COEXIST | PASS | Internal policy/trusted review with compatible scope |
| REJECT | PASS | Trusted rejection review |
| MERGE_DUPLICATE | PASS | Exact equivalence/evidence preservation |
| DEFER_FOR_REVIEW | PASS | Safe default when authority/evidence is insufficient |

The four official actions are demonstrable in the seeded synthetic scenario. Manually approved actions are not autonomous authorization.

## I. Temporal retrieval

Shared half-open semantics passed the temporal diagnostic: exact `valid_from` is current/applicable; exact `valid_until` is historical; adjacent intervals are distinct; unknown and unbounded boundaries differ; future and ambiguous values are handled conservatively.

The two previously reported temporal evaluation misses (`historical-01`, `historical-02`) were independently authored-label errors. Both query timestamps fell inside their valid intervals, so the shared `effective()` utility correctly classified them as `CURRENT`; “historical” was the retrieval mode, not the state enum. Labels were corrected and the evaluator rerun: temporal accuracy is now `11/11 (1.0)`. The main Python 3.10-before/3.12-at-boundary demonstration was not defective.

## J. Provenance and confidence

The provenance API exposes source identity/type/verification, original statements, evidence, versions, validity timestamps, decisions, conflicts and SUPPORTS/REFINES/SUPERSEDES relationships. Confidence labels are qualitative policy outputs; semantic similarity and NLI scores are not presented as calibrated factual probabilities. Synthetic verified records are explicitly labelled synthetic.

## K. Knowledge graph

Graph API responses are built from persisted entities, memories, sources, evidence, conflicts and relationships. The frontend renders actual nodes/edges and supports node selection/detail inspection and relationship labels. Source inspection confirms SUPERSEDES, SUPPORTS and REFINES paths. Browser pan/zoom and fit-to-view were not independently tested; no such controls are claimed.

## L. API verification

Using the seeded demo database, all reported API routes returned HTTP 200 for valid requests: health, readiness, dashboard stats, memory list/detail/history/provenance, query, conflicts/list/detail, proposals, graph, timeline, sources/list/detail, and evaluation. `POST /query` returned real results; review without the local token returned `403`; OpenAPI returned `200`; CORS returned the configured frontend origin. Missing/invalid and authorization paths are covered by integration tests. The ingestion POST path is covered by the API regression test and prior connected validation; it is not replayed against the existing demo during this audit to avoid modifying it.

## M. Frontend pages

All nine pages exist in `frontend/src/App.tsx` and use the typed client in `frontend/src/services/api.ts`: Overview, Ingest Memory, Memory Explorer, Conflict Center, Knowledge Graph, Timeline, Query Playground, Sources and Evaluation. Loading, empty and error states are implemented; Evaluation displays the persisted report and synthetic disclaimer. `npm.cmd run typecheck` and `npm.cmd run build` both pass. No browser automation was available, so responsive layout, click-through navigation, graph selection and review form behavior remain manual checks.

## N. Security/trust boundary

Parameterized SQLAlchemy queries, request validation, workspace filters, proposal fingerprints, stale-state checks, transactional rollback and replay protection are implemented. Ordinary ingestion cannot mark sources verified. Review requires `X-Local-Review-Token`; the token in `run_demo.ps1` is intentionally a predictable local prototype credential and must not be reused in production. There is no production authentication or complete tenant isolation.

## O. Evaluation integrity

`evaluation/dataset.json` contains 61 synthetic cases: 50 contradiction and 11 temporal records. The seven planner scenarios are separate evaluator smoke cases, not additional dataset records. Labels are authored in the fixture, not generated from predictions. The corrected production-cache evaluator reports:

- Contradiction: TP 13, TN 37, FP 0, FN 0; precision/recall/F1/accuracy all `1.0`.
- Temporal: 11/11 correct; accuracy `1.0`; stale retrievals `0`.
- Resolution planner: 7/7 correct; unauthorized mutations `0`.
- Baseline: retrieval-only token overlap; contradiction metrics unavailable by design; no fabricated improvement.
- Latency: no hardware/performance claim; model timings are diagnostic only.

The benchmark is synthetic, repetitive and intentionally bounded; it is not a real-world accuracy claim.

## P. Regression and build

Final command: `\.venv\Scripts\python.exe -m pytest backend\tests -q --basetemp .pytest_final_qa -p no:cacheprovider`  
Result: **105 passed, 58 warnings, 42.85 seconds**. Warnings are Alembic `path_separator` deprecation warnings. Frontend typecheck and production Vite build passed.

## Q. Documentation verification

README, SUBMISSION.md, DEMO_SCRIPT.md, API contract, environment, AI usage, third-party, compliance, requirements and checklist documents were inspected. They disclose synthetic data, AI assistance, pretrained models, local trust boundaries, safe degradation, qualitative confidence, and unsupported production claims. No public deployment or external benchmark is claimed.

## R. Defect classification

- **P0:** None found.
- **P1:** None found after the embedding cache correction and structured timestamp fix.
- **P2:** `scripts/check_models.py` defaults to network-capable loading and needs explicit offline environment variables for a no-network run; browser visual interactions were not automated. Neither blocks local submission.
- **P3:** Production authentication, complete multi-tenant isolation, richer graph gestures and an independently collected benchmark are outside MVP scope.

## S. GitHub readiness

No remote is configured, so no push was attempted. The repository has no tracked secrets, caches, model weights, databases, temporary test directories or migration-review artifacts. It is suitable for a manual GitHub push after the user confirms repository visibility and hackathon portal requirements.

## T. Demonstration readiness

`run_demo.ps1` starts the backend and frontend; `DEMO_SCRIPT.md` matches the seeded controls and supported inputs. The seeded database demonstrates REPLACE, MODIFY, COEXIST, REJECT, unresolved contradiction, duplicate evidence, historical/future retrieval, graph relationships, provenance and evaluation.

## U. Final verdict

**READY WITH LIMITATIONS.** Proceed with submission after manually opening `http://localhost:5173`, rehearsing the demo, confirming portal-specific upload requirements, and deciding whether to replace the local demo token for the presentation environment.
