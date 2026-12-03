# Changelog — Platform Implementation Phase

## 2026-12-02

- **New**: `frontend/` — Angular 18 standalone app. Auth (login, JWT
  interceptor, guard), project + dataset API services, a real,
  end-to-end-verified Data Engineer "Synthetic Generator" page.
- **Fixed**: `backend/pom.xml` — invalid XML comment (literal `--` inside
  a comment body) broke POM parsing entirely once a new Maven profile was
  added near it.
- **Fixed**: `backend/.../security/SecurityConfig.java` — added CORS
  configuration; previously every cross-origin browser request was
  rejected with 403 on preflight, silently blocking any real frontend
  from ever working against this backend.
- **New**: `backend/src/main/resources/application-local.yml` +
  `local-dev` Maven profile — H2 file-backed local dev profile, for live
  manual verification without Docker/Postgres. Dev-only, documented as
  such.
- **New**: `backend/.gitignore`.
- **New**: `python-runtime/app/workers/celery_app.py` —
  `CELERY_TASK_ALWAYS_EAGER` env-gated eager mode, for live manual
  verification without Docker/Redis. Off by default, dev-only, documented
  as such.
- **New**: `.claude/launch.json` — `frontend` dev-server entry.
- **Verified live** (not mocked): login → project list/create → dataset
  generation → real status polling, through the actual browser UI against
  the real (non-Docker) backend stack, for the first time in this
  project's history.
- **Regression check**: 549 (main) + 17 (python-runtime) + 12 (backend) +
  1 (frontend) tests all pass; zero regressions from any change above.
- No GNN/QGNN research code touched (out of scope, confirmed unchanged).

## 2026-12-02 (continued) — Data Scientist training flow

- **New**: `frontend/src/app/core/api/model.service.ts`,
  `frontend/src/app/features/data-scientist/train-model.component.{ts,html}`,
  `/data-scientist` route.
- **Verified live**: real GraphSAGE training (hidden_dim=16, layers=2,
  epochs=3) launched through the actual UI against the real
  `scm_v1_black_swan_seed43` benchmark, completed with real evaluation
  metrics (PR-AUC 0.634, ROC-AUC 0.971, precision 0.669, recall 0.666,
  F1, confusion matrix) and a real checkpoint file on disk — the second
  fully end-to-end-verified workflow in this project's history.
- No backend changes needed for this page (the training endpoints already
  worked; only the frontend was missing).
- Regression check: Angular build clean; no backend/Python changes this
  round, so the 549/17/12 test counts from the previous entry stand
  unchanged.

## 2026-12-02 (continued) — Dataset Catalog + sidebar navigation

- **New**: `frontend/src/app/features/data-engineer/dataset-catalog.component.{ts,html}`,
  `/data-engineer/catalog` route.
- **New**: `ShellComponent` now renders a real, per-role sidebar
  (`DATA_ENGINEER`: Synthetic Generator + Dataset Catalog; `DATA_SCIENTIST`:
  Architecture Studio) instead of no navigation at all.
- **Verified live**: real dataset list with click-to-expand rows showing
  real `generatorConfig` and `validationReport` JSON for each dataset
  version (`severity_monotonicity`, `geographic_isolation`,
  `single_source_concentration` — all real, computed by the existing
  validation pipeline, not fabricated for display).
- **Found, understood, not yet fixed**: the sidebar is invisible below a
  900px viewport width — this is the prototype's own existing
  `@media (max-width: 900px)` CSS rule turning the sidebar into an
  off-canvas drawer that needs a `.open` toggle class; no Angular code
  sets that class yet (the static prototype's `shared.js` has the
  equivalent hamburger-toggle logic, not yet ported). Logged as a known
  gap in `FEATURE_COMPLETION_MATRIX.md`, not silently left unexplained.
- Angular build clean (no new warnings); Karma unit test still passes.

## 2026-12-02 (continued) — Training Monitor (real SSE)

- **Backend**: `ModelController.ModelResponse` now exposes `jobId`
  (additive, nullable). `JwtAuthFilter` now also accepts the JWT as a
  `?token=` query parameter, scoped strictly to URIs ending in `/events`
  (the browser's `EventSource` API cannot set headers). New test file
  `JobEventsQueryParamAuthTest` (3 tests). 15/15 backend tests pass.
- **Frontend**: `core/api/job.service.ts` (wraps `GET /jobs/{id}` and
  opens a real `EventSource` against `GET /jobs/{id}/events`),
  `features/data-scientist/training-monitor.component.{ts,html}`,
  `/data-scientist/monitor` route, sidebar link.
- **Verified live**: a real `EventSource` connection received a genuine
  `job-update` SSE message (real status, progress, timestamps) and closed
  correctly on the job's terminal state — this is the first real,
  non-polling, server-push integration verified in this project.
- **Limitation found, documented, not a code defect**: this environment's
  eager/synchronous Celery mode (no Redis) means a training job completes
  before the SSE client can observe intermediate progress — the mechanism
  is correct, but a genuine multi-step live-progress demo needs the real
  Docker Compose stack (still unverified, per
  `docs/platform-audit/DATABASE_INFRASTRUCTURE_AUDIT.md`).

## 2026-12-02 (continued) — Model Registry (promote/rollback)

- **Backend (new capability, not just wiring)**:
  `model/ModelPromotionService.java` + two new `ModelController` endpoints
  (`POST .../models/{id}/promote`, `.../rollback`) implement the
  prototype's own "at most one production model per project" rule
  server-side for the first time (previously mock-only client state). New
  test file `ModelPromotionFlowIntegrationTest` (5 tests: promote success
  + demotion, promote-rejects-incomplete, rollback success, rollback
  -rejects-non-production, promote-rejects-non-owner). 20/20 backend tests
  pass.
- **Frontend**: `core/api/model.service.ts` gained `promote()`/
  `rollback()`, `features/data-scientist/model-registry.component.{ts,html}`,
  `/data-scientist/registry` route, sidebar link.
- **Verified live**: promoted a real completed model (PR-AUC 0.634) to
  `production` through the actual UI — the previously-production model was
  correctly demoted to `staging` — then rolled the new one back to
  `archived`. Both transitions confirmed two ways: a full page reload and
  a direct read of the raw `GET /models` JSON response, not just the
  rendered badge.
- **Intentionally not implemented**: the prototype's "Publish embeddings
  to Quantum Engineer" action — no embedding-export backend capability
  exists (the Quantum Engineer persona is entirely `NOT_STARTED, BLOCKED`
  this phase). Surfaced as an explicit in-page callout, not silently
  dropped.
- Angular build (`development` config) clean; Karma unit test still
  passes (1/1 — no new component tests, same acknowledged gap as prior
  pages in this phase).

## 2026-12-02 (continued) — Quick persona sign-in on the login page

- **Why**: the static prototype's `login.html` had 4 fake persona
  buttons that just redirected (`window.location.href`) with no real
  auth. That was replaced earlier this phase with a real email/password
  form — a deliberate, documented deviation (see
  `FRONTEND_IMPLEMENTATION.md`). This change restores the one-click
  convenience of those 4 buttons without reintroducing the fake
  behavior: each button still performs the exact same real
  `AuthService.login()` call as typing credentials and clicking "Sign in"
  — same `POST /api/v1/auth/login`, same real JWT issued and stored.
- **New dev-seeded users**: `ds@dev.local` (DATA_SCIENTIST),
  `qe@dev.local` (QUANTUM_ENGINEER), `sme@dev.local` (SUPPLY_CHAIN_SME)
  inserted into the local H2 dev DB via the H2 Shell tool, same bcrypt
  hash (same password, `devpassword123`) and same manual-insert method as
  the pre-existing `de@dev.local` (no registration endpoint exists by
  design — see `BACKEND_INTEGRATION.md` §2). A real Postgres deployment
  would seed these via Flyway's `V2` migration instead.
- **New**: `features/login/login.component.ts` gained `quickLogin()` and
  a `QUICK_LOGIN_PERSONAS` list; `login.component.html` gained a 2×2 grid
  of persona buttons below the real form.
- **New**: minimal honest placeholder routes `/quantum-engineer` and
  `/supply-chain-sme` (`features/workspace-not-started/workspace-not-started.component.ts`)
  — needed so the Quantum Engineer and Supply Chain SME quick-login
  buttons land somewhere real instead of bouncing through the wildcard
  redirect back to `/login`. Each placeholder states plainly that no
  backend capability exists yet for that persona and points to its
  status doc — not a blank page, not fabricated content.
- **Verified live**: clicked each of the 4 quick-login buttons through
  the real browser. Data Engineer/Data Scientist land on their existing
  real pages; Quantum Engineer/Supply Chain SME show the new real,
  authenticated placeholder with the correct user/role in the header
  (confirmed via `read_page`, not assumed).
- Angular build (`development` config) clean; Karma unit test passes
  (1/1, unchanged).

## 2026-12-02 (continued) — Complete Data Engineer: all 9 prototype pages

- **Backend (new capability)**: `dataset/DatasetArtifactService.java` +
  `GET .../datasets/{id}/files` and `.../files/preview?path=&limit=` on
  `DatasetController` — real, path-safe listing and CSV preview of the
  files a dataset version's generation job actually wrote to disk. New
  test file `DatasetArtifactFlowIntegrationTest` (5 tests). 25/25 backend
  tests pass (20 pre-existing + 5 new).
- **New pages, all real and verified live**:
  - `features/data-engineer/overview.component.{ts,html}` (`/data-engineer`)
    — real stats from existing `DatasetService.list()`.
  - `data-sources.component.{ts,html}` (`/data-engineer/sources`) — the
    one real source type (3 generator config templates); no fake
    connectors.
  - `dataset-explorer.component.{ts,html}` (`/data-engineer/explorer`) —
    real file browser + CSV preview with client-side search/pagination.
  - `feature-engineering.component.{ts,html}` (`/data-engineer/features`)
    — real per-column stats from the same artifact preview; feature
    selection is session-only (documented, not faked).
  - `data-monitoring.component.{ts,html}` (`/data-engineer/monitoring`) —
    real validation-check history from existing data, no new endpoint.
  - `pipeline-builder.component.{ts,html}` (`/data-engineer/pipelines`) —
    real 2-step orchestrator over the 2 real executable operations
    (dataset generation, model training), each polled to real completion.
  - `graph-studio.component.{ts,html}` (`/data-engineer/graph`) — real
    node/edge inspector over the real graph CSV artifacts; explicitly not
    Neo4j-backed (none exists).
  - `Synthetic Generator` moved from `/data-engineer` to
    `/data-engineer/generator` to make room for the real Overview page.
- **Real bug found via live verification and fixed**: `GraphStudioComponent`'s
  `nodeSummaryRows`/`edgesForSelectedNode` were `computed()` signals
  reading plain (non-signal) properties (`nodeSearch`, `selectedNodeId`)
  — `computed()` never saw them change, so search and node-inspect
  silently did nothing. Fixed by converting to plain getters; locked in
  with 2 new regression tests. Audited every other `computed()` in the
  app afterward — no other instance of the same bug found.
- **New frontend tests**: `graph-studio.component.spec.ts` (3),
  `feature-engineering.component.spec.ts` (2),
  `overview.component.spec.ts` (4) — 10/10 Karma tests pass (was 1/1).
- **New**: `ng build --configuration production` now runs clean —
  verified for the first time this project.
- **Verified live, end-to-end**: all 9 pages clicked through in the real
  browser against the real backend; Pipeline Builder's full 2-step run
  completed for real (dataset → 2670 nodes/7675 edges, then model →
  `completed`); Graph Studio's node search and per-node edge lookup
  confirmed correct after the bug fix (`supplier_48 → material_47`,
  `supplier_material`).

## 2026-12-02 (continued) — Complete Data Scientist: all 8 prototype pages + Model Registry embeddings

Phase 2: Data Engineer treated as complete and unmodified except for one
minimal, directly-dependent change (Pipeline Builder's benchmark dropdown
made dynamic — see below).

- **Backend (new capability): real Data Engineer dataset → trainable GNN
  benchmark bridge.** `dataset/DatasetBenchmarkPromotionService.java` +
  python-runtime's new `adapters/benchmark_adapter.py` (wraps
  `scripts/build_benchmark.py`'s per-dataset logic — real, unmodified
  `scm_dataset.benchmark.splits` functions, for one dataset instead of a
  whole folder). New `DatasetVersion.benchmarkId` column
  (`V5__dataset_versions_benchmark_id.sql`). New endpoints:
  `POST .../datasets/{id}/promote-to-benchmark`,
  `GET /api/v1/benchmarks` (`BenchmarkController`, backed by
  python-runtime's `_available_dataset_ids()`). This resolves the single
  most-flagged blocker in every prior phase's documentation.
- **Real bug found and fixed**: promoting a zero-disruption-event dataset
  (`base.yaml`) produced a benchmark missing `scenario_split.csv`/
  `severity_split.csv` (the adapter had copied `build_benchmark.py`'s own
  `if events:` guard) — `modeling/data.py` requires all three
  unconditionally. Training against it failed with a real error, found
  via live end-to-end browser verification. Fixed by always writing all
  three splits (well-defined for an empty events list). Re-verified live:
  promote → train → `completed`, for real, on a zero-event dataset.
- **Backend (new capability): real Model Registry embedding publishing.**
  `model/EmbeddingPublicationService.java` + python-runtime's new
  `adapters/embedding_adapter.py` (composes real, unmodified
  `gnn_training_adapter.build_config` + `pipeline.prepare` +
  `graph_embedding_reduction.load_frozen_encoder` +
  `extract_supplier_embeddings` — the exact function every QGNN research
  script already uses). New `GnnModel.embeddingsPath`/`embeddingsPublishedAt`
  columns (`V6__models_embeddings_published.sql`). New endpoint:
  `POST .../models/{id}/publish-embeddings`. Verified live: real 7.1 MB
  embeddings CSV (300 suppliers × 89 timesteps × 16-dim) written to disk,
  confirmed by reading the file directly.
- **Backend**: `ModelPromotionService.archive()` (Experiment Manager's
  archive action — any non-production model, preserving the
  "at most one production model" invariant) + `POST .../models/{id}/archive`.
- **New backend tests**: 11 (`DatasetBenchmarkPromotionFlowIntegrationTest`
  ×5, `ModelPromotionFlowIntegrationTest` archive ×2,
  `EmbeddingPublicationFlowIntegrationTest` ×4). 36/36 backend tests pass.
- **New python-runtime tests**: 14 (`test_benchmark_adapter.py` ×4 +
  5 new `test_api.py` cases for `/benchmarks`; `test_embedding_adapter.py`
  ×2 + 3 new `test_api.py` cases for `/publish-embeddings`). 31/31
  python-runtime tests pass (17 pre-existing + 14 new).
- **New frontend pages, all real and verified live**:
  - `features/data-scientist/dataset-selection.component.{ts,html}`
    (`/data-scientist/dataset-selection`) — real dataset browser +
    "Promote to training benchmark" + "Use in Architecture Studio" (real
    cross-page selection via a router query param).
  - `experiment-manager.component.{ts,html}` (`/data-scientist/experiments`)
    — richer view over the same real `GnnModel` rows (no separate
    Experiment entity exists); real submit, full status history, real
    archive. "Cancel execution" intentionally omitted (no real mechanism).
  - `evaluation-studio.component.{ts,html}` (`/data-scientist/evaluation`)
    — real metrics + confusion matrix + client-side JSON export.
  - `model-comparison.component.{ts,html}` (`/data-scientist/comparison`)
    — real side-by-side comparison of real completed experiments.
  - `statistical-analysis.component.{ts,html}` (`/data-scientist/statistics`)
    — real descriptive stats (mean/std/min/max of real PR-AUC across
    seeds); explicitly no significance testing (documented boundary).
  - `hyperparameter-optimization.component.{ts,html}`
    (`/data-scientist/hyperparameters`) — renamed "Hyperparameter
    Configuration"; submits one real run per click, never claims to
    search/optimize (no such engine exists).
  - `architecture-visualization.component.{ts,html}`
    (`/data-scientist/architecture`) — real, read-only architecture
    reference.
  - `explainability.component.{ts,html}` (`/data-scientist/explainability`)
    — honestly always shows "not available" (no SHAP capability exists
    anywhere in the research package).
  - `core/api/benchmark.service.ts` — new, wraps `GET /api/v1/benchmarks`.
  - `model.service.ts` gained `archive()`/`publishEmbeddings()`;
    `dataset.service.ts` gained `promoteToBenchmark()`.
  - `train-model.component.ts` (Architecture Studio): benchmark dropdown
    is now the real dynamic list (was hardcoded); reads a `?benchmark=`
    query param to pre-select a just-promoted dataset.
  - `model-registry.component.{ts,html}`: "Publish embeddings" wired to
    the new real endpoint; new "Embeddings" column.
  - One minimal Data Engineer change: `pipeline-builder.component.ts`'s
    benchmark dropdown also made dynamic (same `BenchmarkService`), since
    it shares the exact hardcoded-array problem Dataset Selection was
    built to solve — kept minimal, no other Data Engineer change made.
- **New frontend tests**: 5 (`StatisticalAnalysisComponent` ×2,
  `DatasetSelectionComponent` ×3). 15/15 Karma tests pass.
- **Verified live, end-to-end**: full Workflow A (Dataset Selection →
  promote → Architecture Studio → train → Training Monitor →
  completed, including hitting and fixing the real split-files bug);
  Experiment Manager archive; Evaluation Studio metrics/export; Model
  Comparison with a real zero-positive-class edge case shown honestly as
  "–"; Statistical Analysis seed grouping; Model Registry embedding
  publishing with the real output file confirmed on disk. All 8 new pages
  plus Architecture Studio/Model Registry re-verified in one session.
- `ng build --configuration production` still runs clean (326 KB
  initial, ~91 KB transfer).

## 2026-12-02 (continued) — Complete Quantum Engineer: 9/10 prototype pages real

Phase 3: Data Engineer and Data Scientist treated as complete and
unmodified. The platform audit found real, working PennyLane/Qiskit
circuit code with zero platform integration — this phase wraps it.

- **Backend (new capability): real circuit introspection and
  transpilation.** `python-runtime/app/adapters/quantum_adapter.py`
  wraps `quantum_encoding.costing.circuit_metrics()` (real `qml.specs`
  measurement) and `quantum_encoding.transpilation.transpile_and_compare()`
  (real Qiskit transpilation), both completely unmodified — the exact
  function the platform audit flagged as "most ready to wrap." New
  endpoints: `POST /api/v1/quantum/circuit-metrics`, `.../transpile`.
- **Backend (new capability): real historical research-results
  reader.** `quantum_research_adapter.py` aggregates 65 real
  `quantum_resource_summary.json` files (one per actual historical
  PennyLane training run) and reads the real, already-computed
  `CLASSICAL_VS_QUANTUM_REPORT.csv` (paired significance tests, Cohen's
  d, bootstrap CIs, Holm-corrected p-values). New endpoints:
  `GET /api/v1/quantum/research-summary`, `.../historical-runs`,
  `.../classical-vs-quantum-report`.
- **Backend (new capability): real embedding discovery + 2D
  projection — closes a gap Phase 2 explicitly left open.**
  `embedding_projection_adapter.py` runs a real `sklearn.PCA` fit on a
  real published-embeddings CSV (Phase 2's `embedding_adapter.py`
  output). `backend/.../quantum/QuantumController.java` adds
  `GET /api/v1/quantum/embeddings` (ownership-scoped to the caller's own
  `GnnModel.createdBy` rows — this platform's single-owner `Project`
  model has no team-sharing concept, stated plainly) and
  `POST .../embeddings/{modelId}/project`.
- **New test files**: `QuantumControllerIntegrationTest` (6),
  `test_quantum_adapter.py` (6), `test_quantum_research_adapter.py` (6),
  `test_embedding_projection_adapter.py` (4), 12 new `test_api.py`
  cases. 42/42 backend tests pass, 59/59 python-runtime tests pass.
- **New frontend pages, all real and verified live** (10 total, 9 real
  + 1 honestly blocked):
  - `overview.component.{ts,html}` (`/quantum-engineer`) — real
    aggregate stats + published-embedding count.
  - `circuit-designer.component.{ts,html}` (`/quantum-engineer/circuit-designer`)
    — real circuit structure via `qml.specs`, not a random histogram.
    Qubit count intentionally not independently selectable (a real
    structural constraint).
  - `circuit-optimization.component.{ts,html}` (`/quantum-engineer/circuit-optimization`)
    — real Qiskit transpilation before/after.
  - `embedding-studio.component.{ts,html}` (`/quantum-engineer/embeddings`)
    — real PCA projection of real published embeddings; inline SVG
    scatter plot (no new charting dependency).
  - `execution-manager.component.{ts,html}` (`/quantum-engineer/execution`)
    — real read-only historical-run history; no "Submit job" button,
    since no live execution engine exists.
  - `experiment-comparison.component.{ts,html}` (`/quantum-engineer/comparison`)
    — the real `CLASSICAL_VS_QUANTUM_REPORT.csv`, explicitly not framed
    as a superiority claim.
  - `framework-backend-manager.component.{ts,html}` (`/quantum-engineer/frameworks`)
    — static real status cards (PennyLane in use; Qiskit-Aer
    costing-only; CUDA-Q and qBraid both evaluated and rejected, cited
    to their real evaluation docs).
  - `metrics-dashboard.component.{ts,html}` (`/quantum-engineer/metrics`)
    — real per-encoding aggregate metrics.
  - `noise-analysis.component.{ts,html}` (`/quantum-engineer/noise`) —
    honestly always "not available": no noise-modeling code exists
    anywhere in the research package.
  - `resource-estimator.component.{ts,html}` (`/quantum-engineer/resource-estimator`)
    — real statevector-memory formula, compared against a real nearest
    historical run.
  - `core/api/quantum.service.ts` — new, wraps all 6 new endpoints.
- **New frontend tests**: 8 (`ExperimentComparisonComponent` ×2,
  `ResourceEstimatorComponent` ×3, `EmbeddingStudioComponent` ×3).
  23/23 Karma tests pass.
- **Verified live, end-to-end**: all 9 real pages clicked through.
  Circuit Designer's amplitude encoding correctly dropped to 3 qubits
  (real structural difference) with the real
  `state_prep_decomposition_available: false` gap surfaced. Circuit
  Optimization's transpilation genuinely *increased* gate count
  (30→98) — a real, expected basis-gate-decomposition effect, not a
  bug. Embedding Studio's PCA showed a real 26,700-row projection (300
  suppliers × 89 timesteps, exactly matching the known file) with a
  real non-random cluster shape; found and fixed a minor UX gap
  (auto-select the first embedding on load) along the way.
- `ng build --configuration production` still runs clean (327 KB
  initial, ~91 KB transfer).

## 2026-12-03 — Complete Supply Chain SME: all 10 prototype pages real

Phase 4: the fourth and final persona. No real-time inference exists
anywhere in this platform (confirmed: no `predict_snapshot()`-equivalent
in `src/scm_dataset`) — every page shows real recorded data, never a
prediction.

- **Backend (one new capability)**: `python-runtime/app/adapters/sme_adapter.py`
  reads the real, already-computed `data/processed/region_risk_calibration.csv`
  (191 real countries, calibrated from real WGI + INFORM Risk Index
  data — the exact file the dataset generator's `topology.py` loads).
  New endpoint `GET /api/internal/v1/sme/regional-risk`;
  `backend/.../sme/SmeController.java` → `GET /api/v1/sme/regional-risk`.
- **9 of 10 pages reuse existing Data Engineer endpoints** — zero new
  backend code. One new, reusable `OperationsExplorerComponent`
  (configured per-route via Angular route `data`) backs 6 pages
  (Supplier Intelligence, Network Explorer, Inventory Intelligence,
  Plants & Logistics, Procurement Intelligence, Risk Propagation), each
  previewing real on-disk CSV artifacts via the existing
  `DatasetArtifactService`. `control-tower.component.{ts,html}` combines
  the new regional-risk endpoint with real dataset stats.
  `historical-analytics.component.{ts,html}` and
  `action-center.component.{ts,html}` derive real history/alerts from
  the existing `validationReport` data (same data Data Engineer's Data
  Monitoring already uses). `scenario-simulation.component.{ts,html}`
  submits a real `black_swan.yaml`/`normal.yaml`/`base.yaml` generation
  run via the existing `DatasetService.generate()` — honestly not framed
  as a what-if simulation over an existing network (no such engine exists).
- **New test files**: `SmeControllerIntegrationTest` (2),
  `test_sme_adapter.py` (2) + 3 new `test_api.py` cases,
  `ControlTowerComponent.spec.ts` (2), `ActionCenterComponent.spec.ts`
  (3). 44/44 backend, 64/64 python-runtime, 28/28 Karma tests pass.
- **Verified live**: generated a fresh real `black_swan.yaml` scenario
  via the new Scenario Simulation page (2670 nodes/7657 edges) →
  Risk Propagation correctly showed its 11 real injected disruption
  events (supplier_failure/natural_disaster/logistics/cyberattack) with
  real affected suppliers/regions; Control Tower's top-10 highest-risk
  countries plausibly matched real-world rankings (Somalia, Afghanistan,
  South Sudan, ...); Supplier Intelligence showed real attributes
  including a real ground-truth `supplier_risk_score` label (not a live
  prediction); Action Center correctly showed zero alerts when every
  dataset's real validation checks passed.
- `ng build --configuration production` still runs clean.

**All four personas now have full page coverage.**
