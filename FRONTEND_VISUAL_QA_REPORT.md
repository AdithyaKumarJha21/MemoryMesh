# MemoryMesh Frontend Visual QA

Date: 2026-12-06

## Browser mechanism

Chrome DevTools Protocol was used against the live Vite application. The native CUA host was unavailable, so the local headless Chrome fallback exercised real DOM events, loading states, screenshots and navigation. The existing demo database was not modified; ingestion/review validation used a copied disposable SQLite database and a separate backend/frontend pair (`8004`/`5177`).

## Targeted results

### Knowledge graph

The graph now has Zoom in, Zoom out, mouse-wheel zoom, pointer drag pan, Fit to view and Reset view controls. Nodes are laid out on a wider grid, edge labels have a readable halo, relationship direction uses arrow markers, and node/source/conflict colors remain mapped to the existing legend. Selection and the metadata inspector remain live.

CDP observed four controls, 14 persisted nodes on the initial demo graph, and zoom changing from 100% to 132% after a control click plus wheel event. Screenshot: `qa/screenshots/qa-graph-controls.png`.

### Disposable browser ingestion

The QA database was copied to a disposable temp SQLite file and served by the production FastAPI app with the normal migrations/schema. Through the browser Ingest Memory form, the claim `Server A uses Python 3.14 in production` was submitted with an effective date (structured payload path). The real loading state (`Processing…`) appeared, followed by:

- proposed action: `DEFER_FOR_REVIEW`
- executed action: `DEFER_FOR_REVIEW`
- authorization: `DEFERRED_PENDING_TRUSTED_REVIEW`
- review required: `Yes`
- models: embedding and NLI available

The old authoritative production memory remained `ACTIVE`; new records were `PENDING_VERIFICATION`. The new record and related review conflicts appeared in Memory Explorer/Conflict Center. Screenshot: `qa/screenshots/qa-ingestion-result.png`.

### Browser review

The disposable Conflict Center displayed persisted proposals. A wrong token produced the expected `403` refusal (screenshot: `qa/screenshots/qa-review-unauthorized.png`). The configured local token was then submitted through the same form. The selected pre-seeded proposal was rejected by the executor with `STALE_MEMORY_VERSION`; no lifecycle mutation was claimed or observed. This is the existing stale-state protection working against a copied database whose proposal no longer matched current versions, not a fabricated success. Screenshot: `qa/screenshots/qa-review-result.png`.

## Accessibility and build

The local review token is now inside a semantic `<form>` with a submit button, removing Chrome’s password-field-not-contained-in-form warning. `npm.cmd run typecheck` and `npm.cmd run build` both pass.

The earlier workspace query correction remains: Conflict Center requests the seeded `demo` workspace and renders real persisted conflicts/proposals.

## Existing page coverage

The prior CDP pass covered Overview, Ingest Memory, Memory Explorer, Conflict Center, Knowledge Graph, Timeline, Query Playground, Sources and Evaluation. Existing screenshots remain under `qa/screenshots/`; generated screenshots are ignored by Git.

## Remaining limitations

The local review credential is intentionally an internal single-user boundary, not full authentication. The browser review fixture was stale and therefore safely deferred by precondition validation; a fresh supported proposal should be created for a committed-review rehearsal. Mobile navigation remains usable but tall. No backend code changed in this task, so the existing backend regression result (105 passed, 58 warnings) remains applicable.
