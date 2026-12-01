# Master Project Specification

## Goal and MVP

MemoryMesh is a domain-independent memory lifecycle engine, demonstrated with fictional enterprise infrastructure data. It is not a chatbot, vector database UI, or generic RAG app. Its P0 MVP accepts a claim plus source, context, and temporal metadata; normalizes a structured fact; locates related memories; evaluates duplicate/contradiction/context/time/provenance evidence; persists an explainable lifecycle decision transactionally; and supports current and historical retrieval.

P0 covers the official outputs: graph, contradiction engine, temporal reasoning, provenance, context-aware retrieval, and an intentional-conflict demo. P1: human review, dependency impact, dashboard visualizations. P2: configurable LLM extraction, advanced bitemporal queries, scale-out stores. Secondary uses: personal assistant preference correction, enterprise policy knowledge, and autonomous-agent world state.

## Constraints and assumptions

One developer, local-first, six-day prototype; SQLite is authoritative and graph data is rebuildable. No paid API is required. Incoming text is untrusted data, never instructions. Exact model versions/licenses remain verification tasks. Ambiguous facts default to `PENDING_VERIFICATION`/review instead of forced resolution. “Knowledge at time” versus “truth at time” is represented by ingestion timestamps and validity intervals; full bitemporal querying is deferred.

## Scope boundaries

No claims of benchmark improvement until measured. No authentication is planned for the local single-user MVP; public writes are out of scope. The initial domain configuration recognizes entities/properties/context without hardcoding business rules throughout the engine.

Detailed design: [Requirements](REQUIREMENTS.md), [Architecture](ARCHITECTURE.md), [Data model](DATA_MODEL.md), [Memory engine](MEMORY_ENGINE.md), [Evaluation](EVALUATION_PLAN.md), and [Risks](RISKS.md).
