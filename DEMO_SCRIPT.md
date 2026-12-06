# MemoryMesh — three-minute demo script

Use the seeded synthetic database and open `http://localhost:5173`.

1. **Opening (0:00–0:20)** — On Overview, explain that ordinary memory systems overwrite changing claims. MemoryMesh keeps the claim, time interval, evidence, and decision trace.
2. **Ingestion (0:20–0:45)** — Open Ingest Memory and submit: `Server A uses Python 3.12 in production`, source `DEMO_USER_ASSERTION`, environment `production`. Show the processing outcome and whether it was executed or deferred. Ordinary ingestion does not self-authorize.
3. **Explorer and historical truth (0:45–1:15)** — Open Memory Explorer, select the Python 3.10 and Python 3.12 records, and show status, validity, versions, evidence, relationships, and provenance. In Query Playground run `Python` with Current and Historical modes; call out the half-open boundary on 2026-06-01.
4. **Conflict review (1:15–1:45)** — Open Conflict Center. Show the Python 3.9 unsupported assertion remaining under review and the persisted proposal. Enter the configured local review token only if demonstrating an explicitly trusted proposal. Explain that this is a local prototype boundary, not production authentication.
5. **Graph and timeline (1:45–2:15)** — Open Knowledge Graph and Timeline. Point to `SUPERSEDES`, `SUPPORTS`, and `REFINES`, then show production/development coexistence and the future scheduled fact.
6. **Sources (2:15–2:35)** — Open Sources and return to a memory’s provenance. Show synthetic verified-record and user-assertion sources, evidence, decisions, and qualitative confidence.
7. **Evaluation (2:35–2:55)** — Open Evaluation. Show the actual checked-in synthetic report: 61 labeled cases, contradiction metrics, temporal retrieval metrics, NLI availability, and the retrieval-only baseline limitation. Do not call it a real-world benchmark.
8. **Close (2:55–3:00)** — Explain the enterprise value: changing facts remain queryable, reviewable, and attributable instead of silently replacing history.

Expanded walkthrough: use `python scripts/seed_demo.py --reset` only when intentionally recreating the dedicated demo database, then rerun the backend and frontend commands in the README.
