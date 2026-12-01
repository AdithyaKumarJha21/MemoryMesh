# Environment and Compatibility

## Batch 06A NLI validation update

The earlier incomplete-artifact concern is resolved. `cross-encoder/nli-deberta-v3-small` revision `fa2804872c3b4bd748f38c0185cc85775361e735` loads on CPU from ignored `model_cache/`; its 567,605,820-byte `model.safetensors` file and tokenizer artifacts are present. `scripts/check_nli.py` pins this revision, uses `trust_remote_code=False` and `local_files_only=True`, and passed in strict offline mode.

Batch 06B reuses the same cache through `model_cache/hub` (the Hugging Face cache root supplied to the cross encoder), CPU, and `local_files_only=True`. It loads lazily, validates the observed label map, and does not download at application import or startup.

Actual inspection on 2026-12-01: Windows 10 Home Single Language; Python 3.14.0 at `C:\Python314` (64-bit, sole `py` launcher); Node v24.11.1; npm 11.18.0 through `npm.cmd`; Git 2.52.0; VS Code CLI available. CIM, systeminfo, CPU, GPU, and disk-drive inspection were access restricted or inconclusive. Python `shutil.disk_usage` reported 122,225,205,248 free bytes on the workspace drive. RAM and GPU remain unknown.

Selected runtime: **Python 3.14.0**. Prebuilt Windows CPython 3.14 wheels installed and passed `pip check` for FastAPI 0.165.0, Uvicorn 0.55.0, Pydantic 2.14.4, Pydantic Settings 2.16.3, SQLAlchemy 2.1.9, NumPy 2.5.5, NetworkX 3.7, Pytest 9.2.0, HTTPX 0.29.0, Torch 2.15.0+cpu, Sentence Transformers 5.7.0, Transformers 5.24.1, Tokenizers 0.23.3, Safetensors 0.8.0, and SentencePiece 0.2.3. Full resolved versions are in `backend/requirements.lock.txt`.

Batch 03 added Alembic 1.20.1 and Mako 1.4.3, with SQLite 3.50.4 supplied by Python. Use `\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head` from the project root to initialize the local ignored database.

Create with `python -m venv .venv`; install using the explicit `.\.venv\Scripts\python.exe` commands in README. Use `npm.cmd`, not the blocked PowerShell npm wrapper. Frontend validation passed with React 19.3.1, React DOM 19.3.1, TypeScript 7.0.2, Vite 8.4.0, Tailwind CSS 4.3.5, `@vitejs/plugin-react` 6.3.0, and `@tailwindcss/vite` 4.3.5. Remaining compatibility concern: NLI model artifact retrieval was incomplete despite the compatible runtime.
