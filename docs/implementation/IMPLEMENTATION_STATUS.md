# Implementation Status

Tracks each roadmap task from the platform implementation effort. Statuses:
`NOT_STARTED`, `IN_PROGRESS`, `IMPLEMENTED`, `TESTED`, `BLOCKED`.

Baseline confirmed before any of this work began: the existing `scm_dataset`
test suite (`tests/`) was re-run unmodified and passes at **513 passed, 2
skipped** — unchanged by anything below.

## Phase 0 — Foundation

### P0-1: Infrastructure and database schemas — **IMPLEMENTED, partially TESTED**
- Files: `infra/docker-compose.yml`, `infra/.env.example`, `infra/postgres/migrations/V1__core_schema.sql`, `V2__dev_seed_users.sql`.
- What exists: Postgres, Neo4j, Redis, backend, python-runtime, 2 Celery worker (cpu/gpu queue) service definitions, health checks, named volumes, Flyway-compatible migration SQL for `users`, `projects`, `project_members`, `dataset_versions`, `models`, `embeddings`, `jobs`, `predictions`.
- What's **not** tested: the Compose stack itself has not been started — this sandbox has no Docker daemon available (`docker` is not installed/runnable here). The SQL has not been executed against a real Postgres instance; it has only been read-reviewed, not run. **Do not treat this migration as verified until someone runs `docker compose up` and confirms Flyway applies it cleanly.**
- Known simplification: `project_members` table exists in the schema but is not yet read by the backend (see P0-2 note below).

### P0-2: Spring Boot application foundation — **IMPLEMENTED, TESTED**
- Location: `backend/` (Maven project, Spring Boot 3.3.4, Java 17).
- Endpoints implemented exactly as specified: `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `GET /api/v1/projects`, `POST /api/v1/projects`, `GET /api/v1/jobs/{id}`, `GET /api/v1/jobs/{id}/events` (SSE).
- JWT auth (jjwt), BCrypt password hashing, Spring Security with a proper 401 (not the default 403) `AuthenticationEntryPoint` for unauthenticated requests, Bean Validation on request DTOs, a `@RestControllerAdvice` global error handler returning a consistent `ApiError` shape, springdoc-openapi (`/api-docs/ui`).
- **Actually built and tested in this sandbox** (Maven downloaded standalone since `mvn` wasn't preinstalled; JDK 17 was already present): `mvn test` → 5/5 tests pass (`AuthFlowIntegrationTest`, `ProjectFlowIntegrationTest`, using H2 in PostgreSQL-compatibility mode, not real Postgres). `mvn -DskipTests package` → produces a runnable `target/app-0.1.0.jar`.
- Real bug caught and fixed during this: Spring Security's default unauthenticated-request status is 403; a test expecting 401 caught this, and an explicit `AuthenticationEntryPoint` was added.
- Known simplification (flag for later): `ProjectController.list()`/`get()` currently authorize by `owner_id` only — `project_members` (multi-user project membership/roles) is **not yet wired in**. Fine for a single-owner-per-project P0 demo; needs real work before RBAC across teams is meaningful.
- Not yet tested: against real Postgres/Flyway (only H2 so far — see P0-1), and not yet run inside the Docker image (`backend/Dockerfile` was written but not built, since there's no Docker daemon here).

### P0-3: Python runtime and workers — **IMPLEMENTED, partially TESTED**
- Location: `python-runtime/` (FastAPI + Celery).
- `app/adapters/dataset_adapter.py` wraps the **existing, unmodified** `scm_dataset` pipeline: `generator.load_config` → `generator.generate_graph` → `simulation.engine.run_simulation` → `labels.risk_labels.compute_{supplier,material,plant,product}_labels` → `validation.report.build_event_validation_report` → `export.csv.export_{graph,operations,events,labels}`. Progress callback reports percentage/message at each stage.
- **This was actually executed end-to-end in this sandbox**, not just written: `generate_dataset(config_name="base.yaml", seed=123, ...)` ran against the real repository code and produced real artifacts (`graph/`, `operations/`, `events/`, `labels/` directories with real CSVs) — see `python-runtime/tests/test_dataset_adapter.py::test_generate_dataset_end_to_end_against_real_pipeline`, which is a real (not mocked) test and passes.
- `app/workers/celery_app.py` + `tasks.py`: `generate_dataset_task` is real (calls the adapter, reports Celery task-state progress). `train_gnn_task` and `run_quantum_experiment_task` are **intentionally stubbed to raise `NotImplementedError`** rather than fake success — they need the P0-5/P1 adapter contracts decided first (see Remaining Work below).
- `app/main.py`: internal-only FastAPI service (`X-Internal-Api-Key` header auth, not a user-facing API) with `POST /api/internal/v1/datasets/generate` and `GET /api/internal/v1/tasks/{id}`.
- **Tested**: `python-runtime/tests/` — 8/8 pass, including the real pipeline run above and API auth/validation tests (with the Celery task mocked out, since there's no Redis broker running in this sandbox — see below).
- **Not tested**: against a real Redis broker/backend (no `redis-server` binary and no Docker available in this sandbox, so `celery_app`'s actual broker connectivity, the `generate_dataset_task`'s real `update_state` calls against Redis, and the `celery-worker-cpu`/`celery-worker-gpu` Compose services have not been run). The code path that stores progress in Redis (`self.update_state(...)`) is standard Celery usage, not custom logic, but has not been exercised here — confirm with `docker compose up redis celery-worker-cpu` once Docker is available.
- **Also not yet wired**: there is no mechanism yet for the Spring Boot `jobs` table to actually learn about a Celery task's progress (the SSE endpoint in P0-2 polls the `jobs` row, but nothing yet writes Celery's progress into that row — see Remaining Work).

## Phase 1 — End-to-end research pipeline

### P0-4 Dataset generation and publishing — **IMPLEMENTED, TESTED (backend+python-runtime sides); NOT TESTED against a real Celery/Redis/Postgres stack**
- Files: `backend/.../dataset/{DatasetVersion,DatasetVersionStatus,DatasetVersionRepository,DatasetGenerationService,DatasetGenerationJobPoller,DatasetController}.java`, `backend/.../pythonruntime/PythonRuntimeClient.java`, `backend/.../config/{PythonRuntimeConfig,SchedulingConfig}.java`, `infra/postgres/migrations/V3__dataset_versions_job_link.sql`.
- Real end-to-end wiring now exists: `POST /api/v1/projects/{id}/datasets/generate` → `DatasetGenerationService` creates a `jobs` row + a `dataset_versions` row (status `queued`→`generating`), calls the Python runtime's (already-implemented) `POST /api/internal/v1/datasets/generate`, stores the returned Celery task id. A `@Scheduled` poller (`DatasetGenerationJobPoller`, every 3s) calls `GET /api/internal/v1/tasks/{id}` and reflects Celery's real state (`PENDING/STARTED/PROGRESS/SUCCESS/FAILURE/REVOKED`) into both the `jobs` row (which the existing SSE endpoint already serves) and the linked `dataset_versions` row (node/edge counts, storage path, validation report, or failure).
- **Tested** (10/10 backend tests pass, H2, `PythonRuntimeClient` mocked at the HTTP boundary — same boundary-mocking approach as python-runtime's own tests): ownership/auth checks, config-name validation, correct persistence of both rows, and — critically — `DatasetGenerationJobPollerTest` directly verifies the SUCCESS and FAILURE state-mapping logic end-to-end against the DB (not just unit-mocked).
- **Not yet tested**: the actual HTTP round trip to a running python-runtime, and Celery actually publishing state through Redis to that service — still blocked on no Docker in this sandbox (see `KNOWN_LIMITATIONS.md`). The adapter/task logic underneath (`python-runtime/app/adapters/dataset_adapter.py`) *was* verified for real in P0-3; what's unverified here is purely the transport between the three processes.
- Still missing from the original brief: Neo4j graph sync (no Neo4j writes anywhere yet).

### P0-5 GNN training and model registry — **IMPLEMENTED, TESTED (adapter is REAL end-to-end; backend bridge tested with Python runtime mocked at the boundary)**
- Files: `python-runtime/app/adapters/gnn_training_adapter.py`, `backend/.../model/{ModelStatus,ModelStage,GnnModel,ModelRepository,ModelTrainingService,ModelTrainingJobPoller,ModelController}.java`, `infra/postgres/migrations/V4__models_benchmark_dataset_id.sql`.
- **Real finding, not assumed beforehand**: `scm_dataset.modeling.pipeline.prepare()` loads a benchmark that must already exist under `data/benchmark/<dataset_id>/` (built by the separate, not-yet-wrapped `scripts/build_benchmark.py`) — a different, richer artifact than what P0-4's `generate_dataset` produces. This adapter trains against the 4 benchmark datasets already on disk (`scm_v1_black_swan_seed43/44`, `scm_v1_normal_seed42`, `scm_v1_topology_seed42`); it cannot yet train against a freshly-generated P0-4 dataset. Documented in the adapter's own module docstring and in `KNOWN_LIMITATIONS.md`, not silently glossed over.
- **Also found, not assumed**: `modeling/model_registry.py` is an architecture-dispatch module (`build_model(name, **kwargs)` → GraphSAGE/GAT/GCN), **not** a model versioning/persistence registry — there is no existing save/load/promote logic to "reuse" for that part of the brief. The backend's own `models` table is the real registry; checkpoint persistence (`torch.save`/`FeaturePreprocessor.save`) is new code in the adapter, not a rewrite of anything that existed.
- **Actually run end-to-end in this sandbox** (not just read): `prepare(config) → train_graphsage(prepared, seed) → evaluate_experiment(model, prepared, threshold_cfg) → torch.save(...)`, for **all three architectures** (`hetero_graphsage`, `gat`, `gcn`) against the real `scm_v1_black_swan_seed43` benchmark, producing real PR-AUC/ROC-AUC/precision/recall numbers (e.g. `gcn`: test PR-AUC ≈0.30, ROC-AUC ≈0.81 at 1 epoch) and real checkpoint/preprocessing artifacts on disk.
- **Tested**: `python-runtime/tests/test_gnn_training_adapter.py` (5 tests, real training runs — parametrized over all 3 architectures, 1 epoch each for speed) + `test_api.py` additions (4 tests, Celery task mocked at the API boundary) — **17/17 python-runtime tests pass**. Backend: `ModelTrainingFlowIntegrationTest` (2 tests) verifies the `graphsage` → `hetero_graphsage` architecture-name translation actually happens (not just that some call was made) and persistence — **12/12 backend tests pass**, H2, `PythonRuntimeClient` mocked at the HTTP boundary (same approach as P0-4).
- Schema note: `models.dataset_version_id` was made nullable and a `benchmark_dataset_id` column added (`V4` migration), because a `models` row trained against an on-disk benchmark cannot yet honestly reference one of our own `dataset_versions` rows (see the P0-4↔P0-5 gap above) — not faked as a FK that doesn't mean what it would claim to mean.
- **Not yet tested**: against real Postgres/Redis/a running python-runtime (same sandbox limitation as P0-4). Training beyond 1-2 epochs, GPU execution, and the `ModelTrainingJobPoller`'s behavior against a real multi-minute training job are unverified.
- **Not done**: model promotion/staging workflow (`stage` field exists, defaults to `staging`, nothing transitions it to `production` yet), and no adapter wraps `scripts/build_benchmark.py` to bridge P0-4's output into something P0-5 can train on.

### P0-6 Embedding artifact publishing — **NOT_STARTED**

### P0-7 Label-free inference (`predict_snapshot()`) — **NOT_STARTED**

## Phase 2 / 3 / 4 (Angular, persona workspaces, advanced capabilities)

**NOT_STARTED.** No Angular workspace has been created. The static HTML/CSS/JS
prototype at `UI design/quantum-supply-prototype/` is untouched by this
effort and remains the visual specification, per the task's own rules.

## What was deliberately NOT done, and why

- No code in `src/scm_dataset/` was modified, consistent with "do not rewrite
  existing research algorithms."
- No Angular project was started — P0 foundation and the real data→model
  pipeline were prioritized per the task's own stated priority order.
- No MLflow was introduced (absent today, not reintroduced without a
  concrete need, per instruction).
- `train_gnn_task`/`run_quantum_experiment_task` raise `NotImplementedError`
  rather than returning a fabricated result.
