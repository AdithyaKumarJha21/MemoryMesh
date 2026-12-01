# Architecture

Modular monolith: FastAPI exposes typed contracts; services own distinct rules; SQLite is the source of truth; adapters isolate models. Ingestion writes, query reads only. NetworkX is recreated from persistent entities and relationships, never independently authoritative.

```mermaid
flowchart LR
 I[Input API]-->V[Validation & extraction]
 V-->C[Candidate retrieval]
 C-->A[Semantic/NLI analysis]
 A-->T[Temporal + context]
 T-->P[Provenance]
 P-->R[Resolution]
 R-->D[(SQLite)]
 D-->G[Derived NetworkX graph]
 R-->E[Decision/audit explanation]
```

```mermaid
flowchart LR
 Q[Query API]-->QI[Interpret time/context/entity]
 QI-->D[(SQLite candidates)]-->F[Validity/context/conflict filters]
 F-->K[Rank evidence]-->O[Answer with provenance]
```

Components: input/API validates boundaries; ingestion orchestrates writes; extraction produces candidate facts; semantic adapter embeds and ranks; contradiction adapter produces NLI evidence; temporal service evaluates interval overlap; provenance scores source/evidence; resolution applies deterministic policy; repositories transact persistence; graph service derives traversal views; retrieval ranks eligible memories; audit service explains every material decision; frontend renders dashboard. Service interfaces exchange typed schemas, not ORM objects.

Target layout is deliberately deferred until Batch 02: `backend/app/{api,core,db,models,schemas,services,adapters,repositories}`, `frontend/src`, `data/{demo,evaluation}`, `evaluation`, `scripts`, `docs`. Mermaid source is documentation, not a deployed graph.
