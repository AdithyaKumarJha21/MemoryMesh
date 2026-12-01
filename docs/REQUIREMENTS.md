# Requirements and Traceability

| ID | Priority | Requirement | Official output / acceptance |
|---|---|---|---|
| FR-001 | P0 | Ingest validated claims with source, context, event and validity metadata. | Foundation; invalid input rejected with safe error. |
| FR-002 | P0 | Normalize claims into subject/predicate/object where confidence permits. | Conflict engine; extraction recorded. |
| FR-003 | P0 | Persist memories, sources, evidence, decisions, conflicts, relationships and audit events transactionally. | Provenance; restart preserves records. |
| FR-004 | P0 | Retrieve semantic candidates combined with entity/predicate filters. | Contradiction engine; unrelated claims excluded. |
| FR-005 | P0 | Classify duplicate, entailment, contradiction, or neutral evidence using structured, temporal, contextual and NLI signals. | Contradiction engine; clear conflict test. |
| FR-006 | P0 | Apply REPLACE, MODIFY, COEXIST, REJECT and internal INSERT_NEW/MERGE_DUPLICATE/DEFER_FOR_REVIEW actions explainably. | Lifecycle; decision has evidence. |
| FR-007 | P0 | Maintain half-open validity intervals and answer current, historical, future-effective and late-arrival cases. | Temporal system; time-travel test. |
| FR-008 | P0 | Track provenance, source reliability and independent evidence without treating confidence as probability. | Provenance tracker; rationale visible. |
| FR-009 | P0 | Retrieve by entity, context, status and requested time without mutation. | Context-aware retrieval; query has no writes. |
| FR-010 | P0 | Build a reconstructable memory/dependency graph. | Memory graph; graph matches persistent records. |
| FR-011 | P1 | Offer review/correction for disputes and incorrect decisions. | Human review workflow. |
| FR-012 | P1 | Visualize memory graph, timeline, conflicts and explanations. | Demonstrable dashboard. |
| NFR-001 | P0 | Operate locally on CPU; degrade safely if models fail. | Adapter fallback/error test. |
| NFR-002 | P0 | Use typed contracts, parameterized SQL, limits, safe logs and configurable CORS. | Security tests/review. |
| NFR-003 | P0 | Make decisions reproducible via policy/model versions and audit records. | Same fixture yields inspectable result. |
| NFR-004 | P1 | Keep services modular and replaceable without premature microservices. | Architecture review. |

Official expected-output mapping: graph→FR-003/010; contradiction engine→FR-004/005/006; temporal reasoning→FR-007; provenance→FR-003/008; context-aware retrieval→FR-009; intentional conflict demo→FR-005–009 plus TEST-INT-01.
