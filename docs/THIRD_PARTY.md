# Third-Party Disclosure Register

Batch 08C-2 introduced no new third-party package, model, service, or runtime artifact. It reuses the existing disclosed local embedding/NLI adapters only as non-authoritative analysis components.

## Batch 06A validation update

`cross-encoder/nli-deberta-v3-small` at revision `fa2804872c3b4bd748f38c0185cc85775361e735` has all required weights and tokenizer files in the ignored local cache. Real CPU inference and strict offline reproduction passed; the runtime label mapping is `{0: contradiction, 1: entailment, 2: neutral}`. This availability verification does not add a production contradiction engine.

Batch 06B uses this same locally cached model through the production adapter; it adds no dependency or model artifact to version control.

| Component | Purpose | Version | Source | License/status | Verification |
|---|---|---|---|---|---|
| FastAPI/Pydantic/Pydantic Settings/Uvicorn/SQLAlchemy | backend scaffold | 0.165.0/2.14.4/2.16.3/0.55.0/2.1.9 | PyPI projects | package licenses require release-level review | installed; runtime tested |
| Alembic/Mako | database migrations | 1.20.1/1.4.3 | PyPI projects | licenses require release-level review | installed; migration validated |
| NumPy/NetworkX | numerical and future graph support | 2.5.5/3.7 | PyPI projects | NumPy BSD; NetworkX BSD-3-Clause shown by metadata | installed; no graph implemented |
| Pytest/HTTPX | test tooling | 9.2.0/0.29.0 | PyPI projects | transitive licenses not manually audited | installed; backend tests used |
| PyTorch/Sentence Transformers/Transformers/Tokenizers/Safetensors/SentencePiece | local AI runtime | 2.15.0+cpu/5.7.0/5.24.1/0.23.3/0.8.0/0.2.3 | PyPI projects | package and transitive licenses require review before release | installed; CPU imports work |
| sentence-transformers/all-MiniLM-L6-v2 | embeddings | `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` cache snapshot | Hugging Face model card | Apache-2.0 declared; upstream/data implications remain review item | downloaded and CPU smoke tested |
| cross-encoder/nli-deberta-v3-small | NLI | `fa2804872c3b4bd748f38c0185cc85775361e735` metadata snapshot | Hugging Face model card | Apache-2.0 declared; based on microsoft/deberta-v3-small; upstream review remains | metadata partly cached; weights unavailable, inference pending |
| React/React DOM/TypeScript/Vite/Tailwind | frontend shell | 19.3.1/19.3.1/7.0.2/8.4.0/4.3.5 | npm projects | licenses not individually re-audited | installed; build tested |
| ChatGPT/Codex | AI-assisted planning/development | used | OpenAI | terms/attribution as applicable | disclose actual use |

Model pages reviewed on 2026-12-01: both selected cards declare Apache-2.0. The embedding card describes 384-dimensional vectors; the NLI card states the output order is contradiction, entailment, neutral. This is model-card documentation, not an inference result. No model is redistributed or committed.
