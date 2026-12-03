# Implementation Plan — Make the Frontend Fully Functional

## Approach

Per the task's own instruction, work incrementally: wire the two backend
flows that already work (dataset generation, GNN training) into a real
Angular app first, verify genuinely end-to-end (not mocked), then expand
persona-by-persona. GNN/QGNN research is explicitly out of scope — the
`hetero_graphsage_residual` variant and `gnn_diagnostics` package that
exist in this repo are prior, unrelated research work and were not
touched in this phase.

## What "verified end-to-end" means in this document

Not a test against H2/mocks (that was already true before this phase, per
`docs/platform-audit/`). This phase ran the **real** stack live: Spring
Boot (H2 file-backed `local` profile, since no Docker/Postgres is
available here), the Python FastAPI runtime (real `uvicorn` process),
Celery in eager/synchronous mode (no Redis available — see
`BACKEND_INTEGRATION.md` for why this is safe and how it's gated), and
the actual compiled Angular app — all four processes live and talking to
each other, exercised through real browser clicks, not curl alone (though
curl was used first to isolate issues faster).

## Phase 1 (this increment) — COMPLETE

1. Scaffolded a real Angular 18 standalone app (`frontend/`) — auth
   service, JWT interceptor, auth guard, typed API services for the
   endpoints that already existed (`projects`, `datasets`).
   `design-system.css`/`components.css`/`layouts.css` ported unchanged
   from the existing prototype for visual consistency, plus the same
   Google Fonts + lucide-icons CDN includes the prototype already uses.
2. A real login page (replacing the old 4-mock-button `login.html` with
   an actual email/password form against `POST /api/v1/auth/login` —
   see `FRONTEND_IMPLEMENTATION.md` for why this is a deliberate,
   documented deviation from the prototype rather than an oversight).
3. A real Data Engineer "Synthetic Generator" page: lists real projects,
   creates real projects, submits real dataset-generation requests, and
   polls for real status transitions (queued → generating → ready/failed).
4. Found and fixed 3 real integration bugs that only surfaced by actually
   running the stack live (see `BACKEND_INTEGRATION.md` and
   `TESTING_REPORT.md`):
   - An invalid XML comment in `pom.xml` broke the new Maven profile.
   - Missing CORS configuration in Spring Security rejected every
     cross-origin request from the Angular dev server with a 403 on the
     preflight `OPTIONS` request.
   - (Documented, not a bug) Celery needed a broker-free eager mode to
     run live without Redis/Docker in this environment.
5. Verified, live, through the real UI: login → see real project list →
   submit real dataset generation → watch it transition from
   `generating` to `ready` with real node/edge counts (2670 nodes / 7675
   edges) and a real artifact path on disk.

## Phase 2 — Data Scientist core flow (complete)

Architecture Studio, Training Monitor (real SSE), Model Registry
(promote/rollback, including a new real `ModelPromotionService`). See
`DATA_SCIENTIST_STATUS.md`.

## Phase 3 — Complete Data Engineer (complete)

All 9 prototype pages wired, most needing only existing endpoints;
Dataset Explorer, Feature Engineering and Graph Studio needed one new,
genuinely additive backend capability (`DatasetArtifactService`, real
file listing + CSV preview over a dataset version's real on-disk
artifacts — see `BACKEND_INTEGRATION.md` §6). Pipeline Builder and Data
Sources are honestly scoped to what can actually execute / what actually
exists, not padded out with fake step types or fake connectors. See
`DATA_ENGINEER_STATUS.md` for the full per-page detail and real gaps.

Also added this phase: quick persona sign-in (4 real-login buttons on
the login page) and reachable, honest placeholder routes for Quantum
Engineer and Supply Chain SME so all 4 personas are at least loggable-into.

## Phase 4 — Complete Data Scientist (complete)

All 8 remaining prototype pages wired (Dataset Selection, Experiment
Manager, Evaluation Studio, Model Comparison, Statistical Analysis,
Hyperparameter Configuration, Architecture Visualization,
Explainability), plus the real Data Engineer → Data Scientist
dataset-to-benchmark bridge (the single most-flagged blocker across
every prior phase) and real Model Registry embedding publishing. See
`DATA_SCIENTIST_STATUS.md`.

## Phase 5 — Complete Quantum Engineer (complete)

9 of 10 prototype pages wired (Noise Analysis stays honestly
`NOT_STARTED` — no research capability exists for it). Unlike the
previous two phases, this persona's real backend capability is almost
entirely read/measure/analyze rather than execute/train: real
PennyLane/Qiskit circuit introspection and transpilation, real
historical research-result aggregation, and a real PCA-based consumer
for Phase 4's embedding-publishing output. No live quantum hardware or
cloud execution exists anywhere (CUDA-Q and qBraid both evaluated and
rejected in an earlier, separate phase). See `QUANTUM_ENGINEER_STATUS.md`.

## Phase 6+ (not started)

Supply Chain SME real workspace (blocked on a missing inference
adapter — no `predict_snapshot()`-equivalent exists anywhere, in any
language); Neo4j integration; significance-testing/HPO backend
endpoints for Data Scientist's already-scoped pages; cross-user/team
sharing in the `Project` data model (currently single-owner only,
limiting Quantum Engineer's embedding discovery to each user's own
publications). See `BLOCKERS_AND_DEPENDENCIES.md` in this directory for
the current, up-to-date list.
