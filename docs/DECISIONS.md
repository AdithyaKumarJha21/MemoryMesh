# Architecture Decisions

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
