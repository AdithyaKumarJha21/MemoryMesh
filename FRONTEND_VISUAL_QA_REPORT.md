# MemoryMesh Frontend Visual QA

Date: 2026-12-06  
Application: `http://localhost:5173`  
Backend: `http://127.0.0.1:8000`  

## Browser mechanism

The native CUA browser host was unavailable (`browser access host is unavailable`). The authorized fallback succeeded with an existing local Chrome executable launched headlessly with Chrome DevTools Protocol on port 9225. DOM interaction, viewport emulation, screenshots, navigation and rendered text were exercised against the live application. No unrelated browser profile or account was accessed.

## Page and interaction matrix

| Page | Actual browser work | Result | Screenshot |
|---|---|---|---|
| Overview | Loaded live stats/readiness, inspected shortcuts and sidebar | PASS | `qa/screenshots/01-overview.png` |
| Ingest Memory | Navigated, inspected fields/loading-ready form and source/context controls; no mutation was sent to the existing demo DB | PASS / submission deferred for disposable-DB isolation | `qa/screenshots/02-ingest-memory.png` |
| Memory Explorer | Loaded demo records; selected a rejected record; verified detail/provenance/history text | PASS | `qa/screenshots/04-memory-explorer.png`, `05-memory-details.png` |
| Conflict Center | Loaded after workspace fix; real conflicts and proposals appeared; review token field remained gated | PASS | `qa/screenshots/06-conflict-center.png` |
| Knowledge Graph | Rendered persisted nodes/edges; selected an entity node and inspected metadata | PASS | `qa/screenshots/08-knowledge-graph.png`, `09-graph-node-selection.png` |
| Timeline | Loaded production timeline; inspected historical, current, scheduled and unknown-validity rows | PASS | `qa/screenshots/10-timeline.png` |
| Query Playground | Clicked Current production and Before migration presets; actual result/explanation text appeared | PASS | `qa/screenshots/11-current-query.png`, `12-historical-query.png` |
| Sources | Loaded synthetic source identities, verification labels and declared reliability | PASS | `qa/screenshots/13-sources.png` |
| Evaluation | Loaded actual persisted 61-case report and synthetic/baseline disclaimer | PASS | `qa/screenshots/15-evaluation.png` |

## Responsive inspection

Viewport emulation covered desktop `1366×768` and mobile `390×844`. The mobile screenshot shows readable stacked content and horizontal navigation without clipped controls, although the sidebar remains tall and requires scrolling before the main content. This is usable for a local demo but is a P2 polish limitation.

Screenshot: `qa/screenshots/16-mobile-layout.png`.

## Visual findings

- Overall dark dashboard hierarchy, contrast, cards, badges, forms and spacing are coherent and hackathon-demo ready.
- Graph labels and edge labels overlap when many persisted records are present; no zoom, pan or fit-to-view controls are implemented. Node selection works. This is a documented P2 limitation, not a data-integrity defect.
- Timeline is readable and clearly distinguishes superseded/current rows, though many seeded records require scrolling.
- Evaluation page accurately presents measured values and synthetic limitations.

## Network and console

Live API requests returned expected data for navigation. The only browser console message observed was Chrome’s non-fatal recommendation that the password input is not contained in a form. No JavaScript exception, React crash, CORS failure or unexpected HTTP 500 was observed during page navigation and query interactions. The review request without a token is expected to return `403`.

## Correction made

Conflict Center originally requested `/conflicts` and `/proposals` without the seeded `demo` workspace, so it rendered empty despite persisted records. The typed client now accepts query parameters and the page requests `workspace_id=demo`. The corrected live browser state displayed real conflicts and proposal actions.

## Build validation

- `npm.cmd run typecheck`: passed.
- `npm.cmd run build`: passed.
- Backend was not changed by this correction; the existing `105 passed, 58 warnings` regression result remains valid.

## Manual follow-up

For a complete presentation rehearsal, open the app with `run_demo.ps1`, visually click every sidebar item, perform an ingestion against a disposable QA database, and test the configured local review token. Generated screenshots are intentionally ignored by Git under `qa/screenshots/`.
