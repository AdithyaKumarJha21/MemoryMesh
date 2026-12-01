# Architecture Decisions

32. **Conservative automatic pipeline authority (accepted):** `MemoryPipeline` may create an internal-policy approval only for a persisted verified-record source with `verification_status=VERIFIED`, persisted supporting evidence, and a deterministic eligible action. Similarity, NLI, extraction success, and ordinary ingestion are not authority. `MODIFY` and `REJECT` require the existing trusted local-review approval path.

33. **Idempotent pipeline replay (accepted):** an exact ingestion replay with an already committed decision returns that decision rather than planning against mutated lifecycle state. An interrupted or uncommitted flow is reanalysed and still undergoes normal executor preconditions.

27. **Persisted execution authority (accepted):** execution requests are identity-only. The executor reloads the fingerprinted durable proposal and, except for non-authoritative deferral, an eligible persisted trusted approval. Caller-supplied actions, target IDs, patches, and preconditions have no execution authority.

28. **Conservative lifecycle activation (accepted):** an approved lifecycle action still must pass current-state checks. `INSERT_NEW`/`COEXIST` activate only current explicit intervals, schedule future intervals, retain expired intervals as historical, and reject unknown applicability. Context absence never establishes coexistence.

29. **Approved half-open succession (accepted):** REPLACE uses only an explicit approved effective boundary shared by the successor start and predecessor end. It never infers an end from ingestion time or null metadata. Future successors remain scheduled; ambiguous late historical transitions defer by failure rather than rewriting present authority.

30. **Evidence-preserving refinement and duplicate policy (accepted):** MODIFY can only apply a named allowlist; MERGE_DUPLICATE keeps the duplicate and its evidence in place, linking it to canonical knowledge with non-independent provenance metadata. Neither operation creates a confidence score or deletes source history.

31. **Executor validation boundary (accepted):** a proposal may mutate only after durable proposal/approval/state checks. Diagnostics use synthetic trusted review evidence, never real-world verification; planner-to-proposal conversion remains explicit manual orchestration.

26. **Trusted proposal boundary (accepted):** internal authorization input is not production authentication, source scoring, or automatic execution.

25. **Conservative null validity (accepted):** until storage explicitly records unbounded versus unknown endpoints, null `valid_from`/`valid_until` yields unknown temporal applicability rather than inferred infinity.

24. **Conflict persistence before resolution (accepted):** Batch 06C writes explainable open/review conflicts for canonical memory pairs only. It records detection evidence but makes no automatic resolution or lifecycle decision.

23. **Structured gates before NLI (accepted):** NLI cannot turn different entities, independent properties, disjoint contexts, or non-overlapping intervals into a direct contradiction. Runtime versions are language-qualified slots; unrecognized predicates remain cardinality-unknown and conservative.

22. **Pinned local NLI diagnostic (accepted):** validate `cross-encoder/nli-deberta-v3-small` revision `fa2804872c3b4bd748f38c0185cc85775361e735` only through a CPU, `trust_remote_code=False`, `local_files_only=True` diagnostic. This confirms availability and label order; it does not yet authorize or implement contradiction resolution.

1. **Modular monolith (accepted):** fastest understandable delivery; service boundaries preserve future extraction.
2. **SQLite authoritative (accepted):** transactional, local, simple; migrate to PostgreSQL only when demonstrated need arises.
3. **Hybrid deterministic + NLP reasoning (accepted):** models retrieve/classify evidence; explicit facts, intervals, context and policies make resolution inspectable.
4. **Local-first/no mandatory paid API (accepted):** supports reproducible hackathon use and graceful adapter failure.
5. **Derived graph (accepted):** NetworkX rebuilds from records, preventing dual truth stores.
6. **Separate ingestion/retrieval (accepted):** queries cannot silently alter knowledge.
7. **Transparent confidence (accepted):** support score/rationale, never an unsupported probability claim.
8. **Model selection/versioning (pending):** choose only after CPU compatibility/model-card/license checks.
9. **Fact extraction strategy (pending):** deterministic parser first; optional validated LLM adapter only after scope review.
10. **Python 3.14 (accepted for Batch 02):** actual prebuilt dependency wheels installed successfully; retain a Python 3.12 fallback only if later packages require it.
11. **Pinned resolution record (accepted):** human-maintained requirement groups express compatible ranges; `backend/requirements.lock.txt` and `frontend/package-lock.json` record tested resolutions.
12. **Vite + Tailwind 4 (accepted):** Vite 8 with the official Tailwind Vite plugin provides the small frontend foundation; no router or visualization dependency is added yet.
13. **CPU-first lazy models (accepted):** models are never imported by FastAPI startup; `scripts/check_models.py` is an explicit diagnostic.
14. **Local CORS aliases (accepted):** both `localhost:5173` and `127.0.0.1:5173` are permitted for local development only.
15. **Alembic migrations (accepted):** Alembic 1.20.1 records schema state; revision `0001_persistence_foundation` creates the initial schema and is tested only against disposable databases.
16. **UUID strings and UTC type (accepted):** portable UUID strings avoid database-specific types; a SQLAlchemy type normalizes aware values to UTC for SQLite round trips.
17. **Unit-of-work transactions (accepted):** repositories add/query records but do not commit; their caller owns a session transaction and rollback boundary.
18. **Deterministic ingestion first (accepted):** Batch 04 uses narrow, documented regex patterns and structured fields; no paid LLM or NLI is required.
19. **Pending-verification ingestion (accepted):** accepted external claims always begin `PENDING_VERIFICATION`; change intent is metadata only.
20. **Idempotency key in ingestion metadata (accepted):** an exact request key replays its existing memory; this is not semantic duplicate detection.
21. **MiniLM candidate embeddings (accepted):** use `all-MiniLM-L6-v2` lazily on CPU with normalized vectors; similarity retrieves candidates only and never decides lifecycle outcomes.
