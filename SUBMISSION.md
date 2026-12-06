# MemoryMesh — Conflict-Aware Long-Term AI Memory

Track: Artificial Intelligence · Problem SNH-AI-03 · SpectoV National Hackathon SNH'26

## Project

MemoryMesh is a local, conflict-aware memory engine for AI agents. It stores claims with provenance and half-open validity intervals, compares new claims with existing knowledge, preserves conflicts and history, and exposes explainable retrieval through a React dashboard.

## Why it is different

The system treats change as first-class data. Structured contradiction checks, temporal reasoning, durable proposals, trusted local review, provenance, graph relationships, and conservative safe deferral are combined instead of overwriting the latest text.

## Architecture and features

FastAPI and SQLAlchemy provide the API and authoritative SQLite store. Ingestion feeds candidate retrieval, structured contradiction analysis, temporal assessment, resolution planning, proposal/approval validation, and transactional handlers. The React/TypeScript console exposes dashboard statistics, ingestion, explorer/provenance, conflicts, graph, timeline, query, sources, and evaluation views.

## Evaluation

The checked-in fixture contains 61 synthetic enterprise-IT cases: 50 contradiction comparisons and 11 temporal cases. `scripts/evaluate_memorymesh.py` executes production contradiction, temporal, retrieval, and planner services and writes `evaluation/results.json`. The report is synthetic, not an independently collected benchmark. Optional NLI availability and baseline limitations are reported rather than hidden.

## Practical use and limits

The prototype is suitable for agent-memory demonstrations, enterprise knowledge assistants, change-impact review, and provenance-aware operational search. It is not production authentication, complete tenant isolation, or a substitute for independently verified operational records. Local review is an explicitly configured single-user trust boundary; model availability can cause safe deferral.

## Technology and disclosure

Python 3.14, FastAPI, Pydantic, SQLAlchemy, Alembic, SQLite, NetworkX, React 19, TypeScript, Vite, Tailwind CSS, sentence-transformers, and an optional pretrained NLI cross-encoder. Evaluation and demo data are synthetic. ChatGPT/Codex assisted implementation and documentation; no foundation model was trained from scratch.

## Run

See [README.md](README.md) for exact Windows setup, migrations, demo initialization, startup commands, evaluation, and known limitations.
