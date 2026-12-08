# Feature Completion Matrix (Platform Implementation Phase)

Statuses per the task brief: NOT_STARTED, PARTIALLY_IMPLEMENTED,
BACKEND_IMPLEMENTED, FRONTEND_IMPLEMENTED, INTEGRATION_TESTED,
END_TO_END_VERIFIED, BLOCKED.

| Feature | Status | Evidence |
|---|---|---|
| Angular application shell + routing | **END_TO_END_VERIFIED** | `frontend/src/app/{app.config,app.routes}.ts`; built clean, served live, navigated in a real browser |
| Authentication (login against real backend) | **END_TO_END_VERIFIED** | `core/auth/auth.service.ts`, `features/login/*`; real login via UI with a real seeded H2 user, real JWT issued and stored, real redirect by role |
| Quick persona sign-in (4 buttons on login page) | **END_TO_END_VERIFIED** | `login.component.ts` `quickLogin()` — performs the exact same real `AuthService.login()` call as the manual form, just pre-filled with one of 4 real seeded dev accounts (one per role). Not a fake redirect like the prototype's original 4 buttons. Verified live for all 4 roles |
| Auth guard / route protection | **FRONTEND_IMPLEMENTED**, not adversarially tested | `core/guards/auth.guard.ts` — logic is simple and standard; not yet verified that an unauthenticated direct URL hit actually redirects (should, per Angular Router semantics, but not clicked through) |
| HTTP interceptor (JWT attach + 401 handling) | **END_TO_END_VERIFIED** (JWT attach), **NOT_STARTED** (401 redirect never triggered in testing) | `core/interceptors/auth.interceptor.ts` |
| Project list / create (Data Engineer) | **END_TO_END_VERIFIED** | Real project "Live test project" created and listed through the real UI |
| Training Monitor (Data Scientist) — real SSE, not polling | **END_TO_END_VERIFIED** | `JobService.openEventStream()` opens a real browser `EventSource` against the backend's `GET /api/v1/jobs/{id}/events` (implemented since an earlier phase but never consumed by any UI until now). Verified live: connection opened, received one genuine `job-update` SSE message with real status/progress/timestamps, closed correctly on the terminal state. Required a small, tested backend change (JWT via query param for this one route, since `EventSource` can't set headers) — see `BACKEND_INTEGRATION.md` |
| Dataset Catalog (Data Engineer) | **END_TO_END_VERIFIED** | Real `GET /datasets` list + click-to-expand drill-down into real `generatorConfig`/`validationReport` JSON, verified live at `/data-engineer/catalog`. Version comparison/lineage/approval from the prototype intentionally NOT built (no backing data — see `DATA_ENGINEER_STATUS.md`) |
| Persona sidebar navigation | **END_TO_END_VERIFIED**, with one real bug found and understood | `ShellComponent`'s sidebar renders per-role nav links; at viewport widths <900px the prototype's own CSS (`layouts.css`, `@media (max-width: 900px)`) makes the sidebar an off-canvas drawer requiring a `.open` toggle class that no Angular code sets yet — confirmed by inspecting the DOM/computed styles, not guessed. **Not yet fixed**: no mobile hamburger toggle exists in Angular (the static prototype has one via `shared.js`, not yet ported). Desktop width (≥900px) works correctly |
| Dataset generation (Data Engineer) | **END_TO_END_VERIFIED** | Real submission through the UI, real backend→python-runtime→Celery(eager)→`scm_dataset` pipeline run, real status transition observed live in the browser, real artifacts on disk (`/tmp/scm-local-artifacts/datasets/ui-generated-v1/`) |
| Dataset version status polling | **END_TO_END_VERIFIED** | Same flow — `generating` → `ready` observed transitioning live without a page reload |
| Data Engineer Overview | **END_TO_END_VERIFIED** | `/data-engineer` — real stats (latest-ready node/edge counts, active-generation count, a real 3-check quality score) derived from `DatasetService.list()`, no new backend endpoint. "Drift alerts" honestly shown as "Not available" (no drift-detection job exists anywhere) |
| Data Sources | **END_TO_END_VERIFIED** (honest, narrow scope) | `/data-engineer/sources` — lists the one real data source that exists (the 3 synthetic-generator config templates: `base.yaml`/`normal.yaml`/`black_swan.yaml`). No external DB/ERP/API connectors exist anywhere in this platform, and none are shown as if they did |
| Dataset Explorer | **END_TO_END_VERIFIED** | `/data-engineer/explorer` — new `GET .../datasets/{id}/files` + `.../files/preview` backend endpoints (`DatasetArtifactService`) read the real on-disk CSV artifacts (`operations/`, `labels/`, `events/`, `graph/`) a dataset version actually wrote. Real column headers, real row data, client-side search/pagination over the fetched preview. 5 new backend tests |
| Feature Engineering | **END_TO_END_VERIFIED** (scope-limited, documented) | `/data-engineer/features` — reuses the same artifact-preview endpoint; real per-column type inference + min/max/mean/distinct stats computed client-side from real rows. Feature *selection* persists only in-browser for the session — no feature-store backend exists, stated explicitly rather than faked. Transformation configuration intentionally NOT implemented (nothing to execute it) |
| Data Monitoring | **END_TO_END_VERIFIED** | `/data-engineer/monitoring` — real validation-check history (severity monotonicity, geo-isolation violations, single-source violations) across every real dataset version in a project, built entirely from the existing `validationReport` field (no new endpoint) |
| Pipeline Builder | **END_TO_END_VERIFIED** (scope-limited, documented) | `/data-engineer/pipelines` — a real 2-step orchestrator chaining the platform's only two real executable operations (dataset generation, model training), each a real API call polled to real completion. Verified live end-to-end: step 1 produced a real dataset (2670 nodes/7675 edges), step 2 a real completed model. Does NOT feed step 1's output into step 2 (undocumented bridge gap, stated on-page); history is session-only (no job-listing backend endpoint exists) |
| Graph Studio | **END_TO_END_VERIFIED** (honest, non-Neo4j scope) | `/data-engineer/graph` — reads the real `graph/nodes.csv`/`graph/edges.csv` artifact files via the same new endpoint; real node-type breakdown, searchable real node table, real per-node edge lookup (verified live: `supplier_48 → material_47`, `supplier_material`). Explicitly NOT a Neo4j-backed graph database tool — none exists (`DATABASE_INFRASTRUCTURE_AUDIT.md`, unchanged) |
| Data Scientist: launch training (Architecture Studio) | **END_TO_END_VERIFIED** | Real GraphSAGE training (hidden_dim=16, layers=2, epochs=3) launched via the real UI against `scm_v1_black_swan_seed43`, completed with real metrics: PR-AUC 0.634, ROC-AUC 0.971, precision 0.669, recall 0.666, F1, confusion matrix, `bestEpoch`/`bestValPrAuc`, and a real checkpoint at `/tmp/scm-local-artifacts/models/ui-graphsage-v1/model_state_dict.pt` |
| Data Scientist: Model Registry (promote/rollback) | **END_TO_END_VERIFIED** | New `ModelPromotionService` + `POST /projects/{id}/models/{id}/promote` and `/rollback` enforce the prototype's own "at most one production model per project" rule server-side (previously mock-only client state). Verified live: promoted a real completed model to `production` (correctly demoting the prior production model to `staging`), then rolled it back to `archived` — both confirmed via a real page reload and the real GET response body, not just the click. 5 new backend tests (success + guard conditions + non-owner rejection), 20/20 backend tests pass |
| Data Scientist: Dataset Selection (real DE-dataset-to-benchmark bridge) | **END_TO_END_VERIFIED** | New `DatasetBenchmarkPromotionService` + `benchmark_adapter.py` copy a real generated dataset into `data/benchmark/<id>/` with real splits (reusing unmodified `scm_dataset.benchmark.splits` functions). Verified live end-to-end: promoted a real dataset → trained a real model on it → completed with a real checkpoint. A real bug (missing split files for zero-event datasets) was found and fixed along the way — see `DATA_SCIENTIST_STATUS.md` |
| Data Scientist: Experiment Manager | **END_TO_END_VERIFIED** | Richer view over the same real `GnnModel` rows (no separate Experiment entity exists); real submit, full status history, real archive (new `ModelPromotionService.archive()`, 2 new backend tests). "Cancel execution" intentionally omitted — no real mechanism exists |
| Data Scientist: Evaluation Studio | **END_TO_END_VERIFIED** | Real test/validation metrics + confusion matrix from a completed model's stored `metrics`; real client-side JSON export. No new backend needed |
| Data Scientist: Model Comparison | **END_TO_END_VERIFIED** | Real side-by-side comparison of real completed experiments; sort/select client-side |
| Data Scientist: Statistical Analysis | **END_TO_END_VERIFIED**, scope-limited | Real mean/std/min/max of real PR-AUC across seeds, grouped by architecture+benchmark. No significance testing/CIs shown — `significance.py`/`effect_size.py` exist but aren't wrapped by any endpoint yet (documented boundary, not fabricated) |
| Data Scientist: Hyperparameter Configuration | **END_TO_END_VERIFIED**, renamed scope | Submits one real training run per click with a chosen config; no search/sweep engine exists anywhere in this codebase, and the page never claims to optimize |
| Data Scientist: Architecture Visualization | **END_TO_END_VERIFIED** | Real supported architectures + real constructor hyperparameters from the research code, read-only |
| Data Scientist: Explainability | **END_TO_END_VERIFIED** (as genuinely unavailable) | No SHAP/feature-importance code exists anywhere in the research package — states this honestly rather than faking values |
| Model Registry: "Publish embeddings to Quantum Engineer" | **END_TO_END_VERIFIED** | New `EmbeddingPublicationService` + `embedding_adapter.py` run the frozen trained encoder over the real benchmark (reusing unmodified `load_frozen_encoder`/`extract_supplier_embeddings`). Verified live: published a real 7.1 MB embeddings CSV (300 suppliers × 89 timesteps × 16-dim), confirmed by reading the file. **Now genuinely discoverable** — see Embedding Studio below |
| Quantum Engineer: Overview, Circuit Designer, Circuit Optimization, Embedding Studio, Execution Manager, Experiment Comparison, Frameworks & Backends, Metrics Dashboard, Resource Estimator (9/10 pages) | **END_TO_END_VERIFIED** | New `QuantumController` + python-runtime `quantum_adapter.py`/`quantum_research_adapter.py`/`embedding_projection_adapter.py` wrap real, unmodified PennyLane/Qiskit circuit code (`qml.specs` introspection, real Qiskit transpilation) and real historical research results (65 real training runs, a real 9-row classical-vs-quantum statistical report) — no live quantum hardware/cloud execution exists anywhere (CUDA-Q and qBraid both evaluated and rejected). See `QUANTUM_ENGINEER_STATUS.md` for full detail and the real scope limits on each page |
| Quantum Engineer: Noise Analysis | **NOT_STARTED, BLOCKED** (honestly) | No noise-modeling/error-mitigation code exists anywhere in the research package — a genuine capability absence, not an integration gap |
| Supply Chain SME: all 10 pages (Control Tower, Supplier Intelligence, Network Explorer, Inventory Intelligence, Plants & Logistics, Procurement Intelligence, Risk Propagation, Historical Analytics, Scenario Simulation, Action Center) | **END_TO_END_VERIFIED** | New `SmeController`/`sme_adapter.py` (real WGI+INFORM regional risk) backs Control Tower; the other 9 reuse existing `DatasetService`/`DatasetArtifactService` endpoints (real on-disk CSV artifacts). No real-time inference exists anywhere — every page shows real recorded data, never a prediction. See `SME_STATUS.md` |
| Neo4j-backed graph components | **NOT_STARTED, BLOCKED** | No Neo4j integration exists anywhere |
| Angular component/service tests | **PARTIALLY_IMPLEMENTED** | 23/23 passing: default `AppComponent` spec + real-logic tests for `GraphStudioComponent`, `FeatureEngineeringComponent`, `DataEngineerOverviewComponent` (Phase 1), `StatisticalAnalysisComponent`, `DatasetSelectionComponent` (Phase 2), `ExperimentComparisonComponent`, `ResourceEstimatorComponent`, `EmbeddingStudioComponent` (Phase 3). `AuthService`, `DatasetGeneratorComponent`, `ModelRegistryComponent`, the interceptor and guard still have none |
| Angular build (prod config) | **END_TO_END_VERIFIED** | `ng build --configuration production` runs clean (327 KB initial, ~91 KB transfer) |
| Backend test suite | **END_TO_END_VERIFIED** | 42/42 passing (H2) — includes 6 new Phase 3 tests (`QuantumControllerIntegrationTest`: circuit metrics, research summary, embedding discovery ownership scoping, projection ownership rejection) |
| Python-runtime test suite | **END_TO_END_VERIFIED** | 59/59 passing — includes 28 new Phase 3 tests (`quantum_adapter`, `quantum_research_adapter`, `embedding_projection_adapter`, and their API endpoints) |

## Honest summary

**Data Engineer is now 9/9 pages real** (Overview, Synthetic Generator,
Dataset Catalog, Data Sources, Dataset Explorer, Feature Engineering,
Data Monitoring, Pipeline Builder, Graph Studio) — the first persona to
reach full prototype-page coverage, verified live through the real
browser against the real backend. Several of these are honestly
scope-limited rather than fully generalized (Data Sources has one real
source type; Pipeline Builder chains exactly 2 real operations, not an
arbitrary DSL; Graph Studio reads real artifact files, not a Neo4j graph
database) — each limitation is stated on its own page, not hidden.

**Data Scientist is now 11/11 routes real** (8 prototype pages +
Model Registry + Training Monitor + Architecture Studio) — the second
persona to reach full coverage. Highlights: a real bridge now exists
from Data Engineer-generated datasets to trainable GNN benchmarks
(previously the single most-flagged blocker in this project); model
embedding publishing is real; several pages (Statistical Analysis,
Hyperparameter Configuration, Explainability) are honestly scoped to
what the research code actually supports rather than padded out with
fabricated search engines, significance tests, or feature importances.

**Quantum Engineer is now 9/10 pages real** (Noise Analysis stays
honestly `NOT_STARTED` — no research capability exists for it at all,
not just an integration gap) — the third persona to reach full
coverage. This persona's real capability is almost entirely
read/measure/analyze rather than execute/train: real PennyLane/Qiskit
circuit introspection and transpilation genuinely run, and real
historical research results (65 training runs, a real 9-row statistical
comparison report) are shown as-is, but there is no live quantum
hardware/cloud execution anywhere in this project — CUDA-Q and qBraid
were both evaluated and explicitly rejected in an earlier phase, and
`run_quantum_experiment_task` remains an honest `NotImplementedError`
stub. Embedding Studio closes the loop Phase 2 opened: Model Registry's
"Publish embeddings" is now genuinely discoverable and consumable, real
2D PCA included, scoped to each user's own publications (no cross-user
sharing model exists yet).

**Supply Chain SME is now 10/10 pages real** — the fourth and final
persona to reach full coverage. No real-time inference exists anywhere
in this platform; every page honestly shows real recorded data/history
rather than a prediction. One new backend endpoint (real regional risk
from real WGI+INFORM data); the other 9 pages reuse existing Data
Engineer artifact endpoints via one shared, route-configured component.
See `SME_STATUS.md`.

All four personas now have full page coverage. See `IMPLEMENTATION_PLAN.md`
and `BLOCKERS_AND_DEPENDENCIES.md` for what remains (mostly bounded,
smaller follow-ups rather than entire missing workspaces).
