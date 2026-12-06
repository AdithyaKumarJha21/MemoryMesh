# MemoryMesh API

The local MVP API is implemented under `/api/v1`; OpenAPI is generated from typed route contracts. The local review header is a configured single-user demo boundary, not authentication.

All JSON endpoints are versioned `/api/v1`; contracts are proposed, not implemented. Errors return `{code,message,request_id,details?}` without secrets or stack traces.

| Method/path | Purpose |
|---|---|
| POST `/memories:ingest` | Claim, source, context, event/validity timestamps, idempotency key → memory IDs, action, explanation, conflicts. |
| POST `/queries` | Text/entity filters, context, `as_of`, `known_at?` → ranked memories, evidence, explanation. |
| GET `/memories/{id}` | Memory, versions, evidence, decisions, relationships. |
| GET `/conflicts` | Paginated unresolved/resolved conflicts. |
| POST `/conflicts/{id}:review` | Human decision/correction with audit reason. |
| GET `/graph` | Bounded graph projection by workspace/entity/time. |
| GET `/health` | Service and adapter availability, no secrets. |

Ingest request requires statement and source descriptor; optional structured fact must validate against extracted form or be flagged. Responses always distinguish action, memory status, conflict status, and confidence. Query `as_of` asks what was valid then; optional later `known_at` is reserved for advanced bitemporal support. Paginate lists; enforce payload limits and workspace scoping.
