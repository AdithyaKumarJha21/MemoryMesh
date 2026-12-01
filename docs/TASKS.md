# 15-Batch Roadmap

Batch 08C-2 is implemented: the production `MemoryPipeline` connects ingestion through persisted execution with conservative policy approval and durable safe deferral. Batch 08C-3 end-to-end acceptance remains outstanding.

Batch 08A final validation is complete. Batch 08B-P5 implements persisted-proposal, trusted-approval execution for all seven resolution actions: `INSERT_NEW`, `REPLACE`, `MODIFY`, `COEXIST`, `REJECT`, `MERGE_DUPLICATE`, and `DEFER_FOR_REVIEW`.

Batch 08B-P6 final persisted-execution diagnostic passed all 24 scenarios; automatic resolution integration remains out of scope.

Batch 08C-1 adds safe planner-to-executable-proposal construction; approval and execution remain separate.

Batch 06 is **IN_PROGRESS**: Batch 06A pinned model availability and strict offline CPU diagnostic passed; Batch 06B implemented read-only structured contradiction analysis. Batch 06C integration/persistence remains unimplemented.

Batch 06B implements the read-only hybrid classifier and diagnostic. Batch 06C remains required for ingestion integration, conflict persistence, and any lifecycle policy; none was implemented here.

Batch 06C integrates ingestion, candidate retrieval, analysis, conflict evidence persistence, idempotent replay safety, and rollback checks. Lifecycle resolution remains out of scope and Batch 07 has not started.

Batch 07 adds read-only temporal validity, transition proposals, timeline reconstruction, and historical candidate filtering. Batch 08 lifecycle application remains unimplemented.

| Batch | Objective/deliverables | Dependencies/testing | Status/risk/evidence |
|---|---|---|---|
| 01 | Specification and instructions | document consistency review | COMPLETE; scope risk; docs |
| 02 | repo, environment validation, backend/frontend scaffold | 01; smoke checks | PARTIALLY_COMPLETE; all foundation checks pass, NLI weights/inference pending; see ENVIRONMENT/DEVELOPMENT_LOG |
| 03 | ORM/schema/repositories | 02; DB tests | COMPLETE; Alembic revision, SQLite schema, repositories and 10 passing tests; NLI remains a Batch 02 limitation |
| 04 | validated ingestion/extraction | 03; unit tests | COMPLETE; deterministic supported ingestion and 11 passing backend tests; NLI remains pending |
| 05 | embeddings/candidates/duplicates | 04; model integration | PARTIALLY_COMPLETE; real MiniLM embedding/cosine diagnostic and candidate foundation; readiness and Batch 04B corrections remain incomplete |
| 06 | NLI + structured contradiction | 05; classified fixtures | NOT_STARTED; false conflicts; test report |
| 07 | intervals/history/scheduling | 03/06; temporal tests | NOT_STARTED; edge cases; tests |
| 08 | resolution outcomes | 06/07; decision tests | NOT_STARTED; policy ambiguity; audit |
| 09 | provenance/confidence/explanations | 08; evidence tests | NOT_STARTED; calibration; rationale |
| 10 | retrieval/graph/dependencies | 09; query/graph tests | NOT_STARTED; graph drift; rebuild test |
| 11 | integrated API | 10; integration tests | NOT_STARTED; contract mismatch; API report |
| 12 | dashboard/visualization | 11; UI checks | NOT_STARTED; time/accessibility; walkthrough |
| 13 | prioritized enhancements/review | 12; E2E | NOT_STARTED; scope creep; E2E evidence |
| 14 | baseline/evaluation/optimization | 13; held-out tests | NOT_STARTED; invalid metrics; raw report |
| 15 | demo/docs/submission | 14; checklist | NOT_STARTED; portal changes; verified package |

Each batch completes only after its deliverables, acceptance criteria, testing, risk review, and evidence are recorded. Schedule target: Dec 1 batches 01–04; Dec 2 05–08; Dec 3 09–11; Dec 4 12–13; Dec 5 14; Dec 6 15. P0 completion takes precedence over P1/P2.
