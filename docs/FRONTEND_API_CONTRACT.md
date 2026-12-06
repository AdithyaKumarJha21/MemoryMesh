# MemoryMesh Frontend API Contract

Base URL: `http://127.0.0.1:8000/api/v1`. All timestamps are RFC 3339 with a timezone. Errors are JSON HTTP errors with a `detail` string. The local prototype has no user authentication; trusted review requires the configured `X-Local-Review-Token` and is never a public arbitrary patch endpoint.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Process health |
| GET | `/ready` | Database/schema/model readiness |
| GET | `/dashboard/stats` | Counts |
| POST | `/memories` | Ingest natural or structured claim; returns `MemoryPipelineResult` |
| GET | `/memories?workspace_id=default&limit=25&offset=0` | Paginated memory list |
| GET | `/memories/{id}` | Memory detail |
| GET | `/memories/{id}/history` | Version snapshots |
| GET | `/memories/{id}/provenance` | Sources, evidence, decisions, conflicts and relationships |
| POST | `/query` | Context/time-aware read-only retrieval |
| GET | `/conflicts` / `/conflicts/{id}` | Conflict inspection |
| GET | `/proposals` | Proposed decisions for review |
| POST | `/proposals/{id}/review` | Exact trusted local review continuation |
| GET | `/graph` | Nodes and directed edges; filter by workspace/entity/memory |
| GET | `/timeline?workspace_id=default&entity_id=...&predicate=...` | Timeline intervals |
| GET | `/sources` / `/sources/{id}` | Source metadata |
| GET | `/evaluation/results` | Explicit `not_run` until labeled evaluation exists |

## Example ingestion

```json
{
  "statement": "Server A uses Python 3.12 in production",
  "source_name": "DEMO_USER_ASSERTION",
  "workspace_id": "demo",
  "idempotency_key": "claim-001",
  "context": {"environment": "production"}
}
```

Structured claims may additionally provide `structured` with `entity_name`, `entity_type`, `predicate`, `object_value`, `context`, `valid_from`, `valid_until`, and explicit boundary kinds. A response distinguishes `proposed_action`, `executed_action`, `execution_status`, `review_required`, `reason_codes`, `warnings`, and model availability.

## Example query

```json
{"workspace_id":"demo","predicate":"runtime_version","context":{"environment":"production"},"as_of":"2026-05-31T12:00:00Z","mode":"historical","limit":25}
```

Retrieval evaluates persisted half-open validity intervals and reports `CURRENT`, `HISTORICAL`, `FUTURE`, or `UNKNOWN`; it does not infer unknown null boundaries as open-ended truth.
