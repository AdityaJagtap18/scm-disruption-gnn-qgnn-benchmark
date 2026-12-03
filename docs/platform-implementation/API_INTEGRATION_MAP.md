# API Integration Map

| Angular component | Angular service | Backend endpoint | Request | Response | Loading/error/empty |
|---|---|---|---|---|---|
| `LoginComponent` | `AuthService.login()` | `POST /api/v1/auth/login` | `{email, password}` | `{accessToken, tokenType, user}` | Error callout on 401/network failure; no loading-state UI beyond button text |
| `DatasetGeneratorComponent` (project list) | `ProjectService.list()` | `GET /api/v1/projects` | — (JWT only) | `ProjectDto[]` | "Loading projects…" / error callout / implicit empty (no projects → create form shown) |
| `DatasetGeneratorComponent` (create project) | `ProjectService.create()` | `POST /api/v1/projects` | `{name, description}` | `ProjectDto` | Error callout on failure |
| `DatasetGeneratorComponent` (dataset list) | `DatasetService.list()` | `GET /api/v1/projects/{id}/datasets` | — | `DatasetVersionDto[]` | "Loading datasets…" / error callout / "No datasets generated yet" |
| `DatasetGeneratorComponent` (generate) | `DatasetService.generate()` | `POST /api/v1/projects/{id}/datasets/generate` | `{configName, seed?, versionLabel}` | `DatasetVersionDto` (status `generating`) | Error callout with the real backend error message (e.g. unknown config name → 400) |
| (polling, same component) | `DatasetService.list()` (re-invoked on a timer) | `GET /api/v1/projects/{id}/datasets` | — | `DatasetVersionDto[]` | Up to 10× at 1.5s intervals until the target row reaches `ready`/`failed` |

## Added this phase: Data Engineer (9/9 pages), Model Registry, quick sign-in

| Angular component | Angular service | Backend endpoint | Request | Response | Loading/error/empty |
|---|---|---|---|---|---|
| `DataEngineerOverviewComponent` | `DatasetService.list()` (reused, no new endpoint) | `GET /api/v1/projects/{id}/datasets` | — | `DatasetVersionDto[]` | "Loading…" / error callout / "No projects yet" |
| `DatasetExplorerComponent`, `FeatureEngineeringComponent`, `GraphStudioComponent` | `DatasetService.listFiles()` | `GET /api/v1/projects/{id}/datasets/{id}/files` | — | `ArtifactFileDto[]` (relativePath, category, sizeBytes) | Error callout on failure; empty-state text when no files |
| Same 3 components | `DatasetService.previewFile()` | `GET /api/v1/projects/{id}/datasets/{id}/files/preview?path=&limit=` | — | `CsvPreviewDto` (columns, rows, totalDataRows, truncated) | "Loading preview…" / error callout |
| `PipelineBuilderComponent` | `DatasetService.generate()` + `ModelService.train()` (both reused) | `POST .../datasets/generate`, `POST .../models/train` | real payloads, run sequentially | real `DatasetVersionDto`/`ModelDto`, each polled via `list()` to a terminal status | Per-step pending/running/done/failed badges; error callout on failure |
| `ModelRegistryComponent` | `ModelService.promote()` / `.rollback()` | `POST .../models/{id}/promote`, `.../rollback` | — | `ModelDto` | Error callout on failure (e.g. 400 on an invalid state transition) |
| `LoginComponent.quickLogin()` | `AuthService.login()` (reused, no new endpoint) | `POST /api/v1/auth/login` | real seeded dev credentials | `LoginResponse` | Same error callout as the manual form |

## Added this phase: Data Scientist (11/11 routes)

| Angular component | Angular service | Backend endpoint | Request | Response | Loading/error/empty |
|---|---|---|---|---|---|
| `TrainModelComponent`, `PipelineBuilderComponent`, `ExperimentManagerComponent`, `HyperparameterOptimizationComponent` | `BenchmarkService.list()` (new) | `GET /api/v1/benchmarks` | — | `{benchmarkIds: string[]}` — real, dynamic list from `data/benchmark/` on disk | Error callout on failure; empty-state text when none |
| `DatasetSelectionComponent` | `DatasetService.promoteToBenchmark()` (new) | `POST /api/v1/projects/{id}/datasets/{id}/promote-to-benchmark` | — | `DatasetVersionDto` (now with real `benchmarkId`) | Error callout on failure (e.g. 400 for a non-ready dataset) |
| `ExperimentManagerComponent` | `ModelService.archive()` (new) | `POST .../models/{id}/archive` | — | `ModelDto` | Error callout on failure (e.g. 400 for a production-stage model) |
| `ModelRegistryComponent` | `ModelService.publishEmbeddings()` (new) | `POST .../models/{id}/publish-embeddings` | — | `ModelDto` (now with `embeddingsPath`/`embeddingsPublishedAt`) | Error callout on failure (e.g. 400 for an incomplete model or missing checkpoint) |
| `EvaluationStudioComponent`, `ModelComparisonComponent`, `StatisticalAnalysisComponent` | `ModelService.list()` (reused, no new endpoint) | `GET /api/v1/projects/{id}/models` | — | `ModelDto[]` | Standard loading/error/empty states; all computation is client-side over real, already-fetched data |

## Endpoints that exist and are NOT yet called by any Angular code

- `GET /api/v1/auth/me`
- `GET /api/v1/projects/{id}` (single-project fetch)

## Added this phase: Quantum Engineer (9/10 pages)

| Angular component | Angular service | Backend endpoint | Request | Response | Loading/error/empty |
|---|---|---|---|---|---|
| `CircuitDesignerComponent`, `ResourceEstimatorComponent`, `MetricsDashboardComponent` | `QuantumService.circuitMetrics()` (new) | `POST /api/v1/quantum/circuit-metrics` | `{encodingType, nLayers, ansatz}` | Real `qml.specs`-measured circuit structure (nested `measured`/`estimated` blocks) | Error callout on failure (e.g. 400 for an unknown encoding/ansatz) |
| `CircuitOptimizationComponent` | `QuantumService.transpile()` (new) | `POST /api/v1/quantum/transpile` | `{encodingType, optimizationLevel}` | Real Qiskit before/after transpilation metrics | Error callout on failure |
| `QuantumOverviewComponent`, `MetricsDashboardComponent` | `QuantumService.researchSummary()` (new) | `GET /api/v1/quantum/research-summary` | — | Real aggregate stats across 65 historical runs, grouped by encoding | Standard loading/error states |
| `ExecutionManagerComponent`, `ResourceEstimatorComponent` | `QuantumService.historicalRuns()` (new) | `GET /api/v1/quantum/historical-runs` | — | Real individual historical run records | "No historical run records found" empty state |
| `ExperimentComparisonComponent` | `QuantumService.classicalVsQuantumReport()` (new) | `GET /api/v1/quantum/classical-vs-quantum-report` | — | Real, already-computed statistical comparison rows (real CSV columns) | Standard loading/error states |
| `QuantumOverviewComponent`, `EmbeddingStudioComponent` | `QuantumService.myPublishedEmbeddings()` (new) | `GET /api/v1/quantum/embeddings` | — (JWT only, ownership-scoped) | Real models the caller has published embeddings for | "No published embeddings yet" empty state |
| `EmbeddingStudioComponent` | `QuantumService.projectEmbeddings()` (new) | `POST /api/v1/quantum/embeddings/{modelId}/project` | — | Real 2D PCA projection (points, explained variance) | Error callout on failure (e.g. 403 for a non-publisher, 404 for no embeddings) |

## Endpoints that do not exist yet (blocking future work)

Inference/predictions (Supply Chain SME), live quantum circuit
execution (no path exists — CUDA-Q/qBraid both evaluated and rejected),
significance-testing backend endpoints (the frontend does real
client-side descriptive stats only; `significance.py`/`effect_size.py`
have real implementations but nothing wraps them yet), a job-listing
endpoint (blocks real pipeline/job history beyond one browser session),
cross-user embedding discovery (this platform's single-owner `Project`
model has no team-sharing concept) — see `BLOCKERS_AND_DEPENDENCIES.md`
for the current, up-to-date list.
