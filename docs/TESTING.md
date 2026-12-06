# Testing and Acceptance Matrix

`test_mvp_api.py` validates fresh Alembic-head initialization, readiness, dashboard statistics, memory/provenance/source/conflict responses, graph direction, timeline, current/historical boundary retrieval, and refusal to impersonate a verified source. Focused result: 3 passed with only existing Alembic deprecation warnings. Final backend regression: 104 passed, 57 warnings in 58.21 seconds; warnings are the existing Alembic `path_separator` deprecation.

Batch 08C-2 adds `backend/tests/integration/test_memory_pipeline.py`, using disposable Alembic-head SQLite databases and explicitly synthetic verified/unverified sources. It covers verified automatic insertion/coexistence/replacement/duplicate consolidation, ordinary-source safe deferral, temporal ambiguity, model unavailability, exact local-review MODIFY/REJECT continuation, replay/no duplicate decision, stale approval refusal, reopen retrieval, workspace isolation, and execution-exception truthfulness. Focused result: 9 passed, 9 existing Alembic `path_separator` warnings; full suite: 101 passed, 54 warnings.

Batch 08A validation: 20 planner diagnostic scenarios passed; boundary, idempotency, and Alembic-head persisted-state non-mutation tests passed.

Batch 08B-P2 adds a migrated-disposable-SQLite executor integration suite. It covers persisted deferred execution, missing/tampered proposals, missing/revoked/mismatched approvals, action/target/workspace/evidence checks, stale version/temporal/status checks, legacy temporal rejection, unsupported-handler non-mutation, exact replay, execution-ID conflict, reopen replay, and injected rollback. Focused P2 result: 14 passed (the parameterized cases cover all 18 listed validation scenarios); Alembic emits the pre-existing `path_separator` deprecation warning.

Batch 08B-P3 adds migrated disposable-SQLite lifecycle integration tests. They verify current/future/historical `INSERT_NEW`, temporal ambiguity and newly appearing incompatibility rejection, production/development, temporal, and multi-value coexistence, missing-context and incompatible coexistence rejection, durable rejection with evidence preservation, unchanged authoritative/unrelated-conflict rows, authorization/staleness rejection, replay, rollback, and reopen verification. Focused lifecycle-plus-executor result: 23 passed; the only warnings are Alembic `path_separator` deprecations.

Batch 08B-P4 adds migrated replacement integration tests for exact half-open boundary behavior, original-start preservation, successor activation, adjacency/non-overlap, forward `SUPERSEDES`, evidence/history preservation, approval and legacy rejection, stale/context/workspace protection, future scheduling, late-historical refusal, replay, unrelated conflict preservation, competing stale attempts, rollback, and reopen persistence. Focused replacement/lifecycle/executor result: 32 passed; warnings are only the existing Alembic `path_separator` deprecations.

Batch 08B-P5 adds migrated refinement/merge integration tests for all approved modification categories, protected/semantic/context refusal, canonical identity/history preservation, embedding invalidation, provenance links, equivalent merge, distinct/same-source evidence traceability, non-equivalent value/context/time refusal, authorization, staleness, replay, unrelated-conflict preservation, rollback, and reopen persistence. Focused P5 suite result: 44 passed; warnings are only the existing Alembic `path_separator` deprecations.

Batch 08B-P6 adds `scripts/check_resolution_execution.py`: a disposable migrated SQLite production-component diagnostic with clearly labelled synthetic review/evidence. All 24 execution scenarios passed, including a real two-session threaded replacement attempt with at most one authoritative successor. It does not claim automatic planner-to-executor integration.

Unit-test normalization, intervals, policy branches, source/evidence aggregation, repositories and graph derivation. Integration-test API/database transactions, restart behavior and real configured embedding/NLI adapters (with small licensed models only after Batch 02 verification). Use deterministic test doubles only for isolated failures.

| P0 requirement | Acceptance tests |
|---|---|
| FR-001/002 | TEST-ING-01 valid claim; TEST-ING-02 malformed/malicious input; TEST-ING-03 missing metadata |
| FR-003 | TEST-DB-01 transaction rollback; TEST-DB-02 restart persistence; TEST-DB-03 idempotency |
| FR-004/005 | TEST-SEM-01 paraphrase; TEST-CON-01 clear contradiction; TEST-CON-02 unrelated memory; TEST-MDL-01 unavailable model |
| FR-006 | TEST-RES-01 replace; 02 modify; 03 coexist; 04 reject; 05 defer; 06 duplicate merge |
| FR-007 | TEST-TMP-01 historical; 02 future; 03 late arrival; 04 overlap; 05 unknown date |
| FR-008 | TEST-PROV-01 reliable vs weak; TEST-PROV-02 independent/repeated evidence |
| FR-009 | TEST-QRY-01 context/time filters; TEST-QRY-02 no mutation; TEST-QRY-03 empty result |
| FR-010 | TEST-GPH-01 reconstructed graph; TEST-GPH-02 dependency impact |

Mandatory scenarios also cover environments, equal credibility, multi-value properties, incorrect extraction, database failure, missing context/source, and conflicting intervals. `TEST-INT-01` demonstrates deliberately conflicting claims end-to-end. No tests have run in Batch 01.

Batch 03 added persistence tests for Server A historical/current/development/disputed fixtures, evidence, versions, relationship/conflict representation, interval queries, foreign keys, check constraints, self-edge rejection, and rollback. `\.venv\Scripts\python.exe -m pytest backend\tests -q` passed 10 tests on 2026-12-01. Alembic upgrade, downgrade, and re-upgrade were exercised on a disposable ignored database.

Batch 04 adds actual deterministic extraction/ingestion coverage for context, migration date extraction, pending status, idempotent replay, unsupported text, and negation. Full backend suite: 11 passed.

Batch 06B added focused NLI-adapter, structured-boundary, cardinality, unavailable-model, and false-positive regression tests. A real cached offline NLI adapter test ran in the suite. `scripts/check_contradiction.py` ran twelve labeled synthetic scenarios using the production adapter except the deliberate unavailable double; all expected final classifications matched. The raw model still classified the unrelated runtime/cafeteria pair as contradiction (0.9991632699966431); the hybrid classifier returned `UNRELATED` without running NLI because predicates differ.

Batch 06C adds integration coverage for conflict creation/evidence, canonical-pair re-analysis deduplication, database reopen, compatible context/time non-conflicts, idempotent ingestion replay, and independently injected ingestion/conflict transaction rollback. The disposable real-model pipeline diagnostic uses actual MiniLM and NLI cache artifacts.
