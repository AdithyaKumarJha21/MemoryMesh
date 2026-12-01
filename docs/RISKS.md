# Risks

| Risk | Status | Mitigation / limitation |
|---|---|---|
| Automatic policy authority | High/known | Batch 08C-2 admits only persisted verified-record evidence and four deterministic action classes; it is not authentication, external verification, or general autonomous truth adjudication. |
| Model availability | Known | Embedding/NLI unavailability is returned as degraded evidence; it never authorizes a mutation. |

| Internal authorization boundary | High/medium | trusted planner authorizations are not production authentication; require a real authorization boundary before deployment |

| Partial lifecycle implementation | High/known | Batch 08B-P3 implements `INSERT_NEW`, `COEXIST`, and `REJECT`; `REPLACE`, `MODIFY`, and `MERGE_DUPLICATE` remain intentionally unavailable |

| Temporal replacement scope | Medium/known | REPLACE supports one explicitly approved predecessor/successor transition only; ambiguous historical timelines and unknown/legacy bounds fail safely |

| Refinement/merge policy scope | Medium/known | Batch 08B-P5 uses a small metadata/refinement allowlist and exact duplicate applicability; broader provenance, confidence, evidence aggregation, and automatic-resolution policy remain deferred |

| Prototype execution boundary | High/known | all handlers are locally validated, but approval identity is not full authentication and planner-to-executor conversion is deliberately manual |

| Null temporal endpoint ambiguity | Medium/high | treat null validity boundaries as unknown in Batch 07; model explicit unbounded semantics only with a future migration |

| Candidate truncation | Medium/medium | integration caps candidates at 25 and returns an explicit non-exhaustive warning when that bound is reached |

| NLI linguistic false positives | High/medium | NLI is only supporting evidence after structured gates; the runtime/cafeteria pair actually scored 0.99916 contradiction and is retained as an `UNRELATED` regression fixture |

| NLI artifact cache becomes incomplete | Medium/medium | retain the pinned revision in ignored cache; run `scripts/check_nli.py` in offline mode before relying on NLI; never substitute mock inference |

| Risk | Severity/likelihood | Mitigation/fallback |
|---|---|---|
| Six-day scope | High/high | P0 first; defer P1/P2; fixed demo fixtures |
| Python 3.14/model wheels | High/medium | validate early; use supported Python env or lightweight fallback |
| NLI artifact retrieval incomplete | Medium/high | retry only with diagnosed cache/network method; use no mock inference; retain documented pending status |
| Local host alias CORS mismatch | Low/medium | permit only localhost/127.0.0.1 development aliases; test both before demo |
| Unknown RAM/GPU | Medium/medium | CPU-small models, lazy load, bounded fixtures |
| NLP false contradictions | High/medium | require structured/time/context policy; review queue |
| Ambiguous extraction | High/medium | preserve raw text; confidence; correction/review |
| Temporal bugs | High/medium | half-open intervals and focused fixtures |
| SQLite write concurrency | Medium/medium | foreign keys, 5-second busy timeout, WAL for file databases; retain single-process prototype scope |
| Migration misuse | High/low | tracked Alembic revisions; test only disposable databases; never auto-migrate on service startup |
| Graph inconsistency | Medium/low | derive/rebuild from SQLite |
| License/model restrictions | High/medium | verify before use; replace model |
| Demo/portal gaps | High/medium | checklist, backups, verify portal early |
| No auth on MVP | High if exposed | local-only demo; do not publicize write endpoints |
