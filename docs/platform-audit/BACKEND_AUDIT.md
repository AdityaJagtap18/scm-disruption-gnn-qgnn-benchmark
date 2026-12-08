# Backend Implementation Audit

Both backend components were built in recent sessions of this project
(not pre-existing); this audit verifies their current real state against
source and test execution, not against the implementation-status docs
alone.

## Spring Boot backend (`backend/`)

Maven project, Spring Boot 3.3.4, Java 17. **Verified this audit: `mvn test` → 12 passed (5 test classes), `mvn -DskipTests package` → builds `target/app-0.1.0.jar` successfully.** All tests run against H2 (not real Postgres) with `PythonRuntimeClient` mocked at the HTTP boundary (no real python-runtime process involved) — status below reflects this precisely.

| Capability | Status | Evidence |
|---|---|---|
| JWT auth (`POST /api/v1/auth/login`, `GET /api/v1/auth/me`) | **TESTED_IN_ISOLATION** | `user/AuthController.java`, `security/{JwtService,JwtAuthFilter,SecurityConfig}.java`; `AuthFlowIntegrationTest` (3 tests, H2) |
| Project CRUD (`GET`/`POST /api/v1/projects`) | **TESTED_IN_ISOLATION** | `project/ProjectController.java`; `ProjectFlowIntegrationTest` (2 tests, H2). Authorization is owner-only — `project_members` table exists in the schema (`V1__core_schema.sql`) but is never read by any controller (**PARTIALLY_IMPLEMENTED** for multi-user RBAC specifically) |
| Job tracking + SSE (`GET /api/v1/jobs/{id}`, `GET /api/v1/jobs/{id}/events`) | **IMPLEMENTED**, not independently tested | `job/{Job,JobController,JobRepository,JobStatus}.java`. The SSE endpoint polls the DB every 1.5s and streams `job-update` events — real code, but no test exercises the SSE stream itself (only the pollers that write to the `jobs` row are tested, via the two flows below) |
| Dataset generation (`POST`/`GET /api/v1/projects/{id}/datasets[/generate]`) | **TESTED_IN_ISOLATION** | `dataset/{DatasetController,DatasetGenerationService,DatasetGenerationJobPoller,DatasetVersion*}.java`; `DatasetGenerationFlowIntegrationTest` (3 tests) + `DatasetGenerationJobPollerTest` (2 tests, drives a mocked Celery `SUCCESS`/`FAILURE` response through to a real `dataset_versions` row) |
| GNN training (`POST`/`GET /api/v1/projects/{id}/models[/train]`) | **TESTED_IN_ISOLATION** | `model/{ModelController,ModelTrainingService,ModelTrainingJobPoller,GnnModel*}.java`; `ModelTrainingFlowIntegrationTest` (2 tests) — specifically verifies the `graphsage` → `hetero_graphsage` architecture-name translation, not just that some call was made |
| Embedding APIs | **NOT_STARTED** | No controller, service, or entity for embeddings exists on the backend. The `embeddings` table exists in `V1__core_schema.sql` but nothing writes to or reads from it |
| Prediction APIs | **NOT_STARTED** | No controller/service exists. The `predictions` table exists in the schema, unused |
| Quantum execution APIs | **NOT_STARTED** | No controller/service exists for any quantum workflow |
| Internal python-runtime client | **TESTED_IN_ISOLATION** | `pythonruntime/PythonRuntimeClient.java` (RestClient-based); only exercised via the two flows above with the real HTTP call mocked out — **never actually called a running python-runtime process** |

### Not an endpoint returning a response ≠ workflow implemented (per the task's own caution)

Both implemented flows (dataset generation, GNN training) follow the same
real pattern: create a `jobs`+domain row → call `PythonRuntimeClient` →
a `@Scheduled` poller reflects Celery task state back into those rows.
This is genuinely more than "an endpoint returns 200" — the poller logic
is tested against real state transitions (`DatasetGenerationJobPollerTest`
drives a mocked `SUCCESS` Celery response all the way to a `dataset_versions`
row reading `ready` with real metrics). What is **not** verified is the
actual network hop to a real python-runtime/Celery/Redis — see
`DATABASE_INFRASTRUCTURE_AUDIT.md`.

## Python FastAPI runtime (`python-runtime/`)

**Verified this audit: `pytest` → 17 passed.**

| Capability | Status | Evidence |
|---|---|---|
| FastAPI app + internal-API-key auth | **TESTED_IN_ISOLATION** | `app/main.py`; `tests/test_api.py` (auth/validation tests) |
| Dataset generation adapter | **END_TO_END_VERIFIED at the Python-pipeline level** | `app/adapters/dataset_adapter.py` wraps the real, unmodified `scm_dataset.{generator,simulation,labels,validation,export}` functions. `tests/test_dataset_adapter.py::test_generate_dataset_end_to_end_against_real_pipeline` actually runs the full pipeline against `base.yaml` and asserts on real output artifacts (not mocked) |
| GNN training adapter | **END_TO_END_VERIFIED at the Python-pipeline level** | `app/adapters/gnn_training_adapter.py` wraps `scm_dataset.modeling.{pipeline,train,evaluate}`. `tests/test_gnn_training_adapter.py` runs real 1-epoch training for all 3 architectures (GraphSAGE/GAT/GCN) against the real `scm_v1_black_swan_seed43` benchmark and asserts on real metrics/checkpoint files |
| Quantum execution adapter | **NOT_STARTED** | `app/workers/tasks.py::run_quantum_experiment_task` deliberately raises `NotImplementedError` rather than fabricating a result |
| Celery task orchestration | **IMPLEMENTED**, transport **UNTESTED** | `app/workers/{celery_app,tasks}.py`; task logic (progress callback → `self.update_state`) is standard Celery usage verified by reading, but no test has run an actual Celery worker against a real Redis broker (no Redis/Docker in this environment — tests mock the Celery task object itself at the API-call boundary) |
| Progress reporting | **IMPLEMENTED**, same caveat | via Celery `update_state(state="PROGRESS", meta={...})` — real mechanism, untested end-to-end |
| Cancellation / retry | **NOT_STARTED** | No cancellation or retry logic exists in any task or adapter |
| Artifact storage | **IMPLEMENTED**, path convention only | Writes to `ARTIFACT_STORAGE_DIR` (env-configurable; `/data/artifacts` in Docker Compose, a Docker named volume) — real file writes verified by the adapter tests above (to a `tmp_path`, not the production path); the production path has never been exercised |
| Model loading for inference | **NOT_STARTED** | No inference-loading code exists; `graph_embedding_reduction.py`'s `load_frozen_encoder` (real, research-side) is not wrapped by any python-runtime adapter |
| Inference | **NOT_STARTED** | No `predict_snapshot()`-equivalent adapter exists |
| Diagnostics / experiment integration | **IMPLEMENTED (research-side only), NOT_STARTED (platform-side)** | `src/scm_dataset/gnn_diagnostics/` is real, tested (23+ tests), and was run against the real benchmark this session — but it is not exposed through any python-runtime API endpoint; it's currently a standalone research tool, invoked via `scripts/run_gnn_diagnostics_experiment.py`, not something the platform can trigger on request |

## Distinguishing implemented / tested / mocked / stubbed / missing, explicitly

- **Implemented AND tested for real** (no mocks on the thing being tested): the `scm_dataset` research pipeline itself (dataset generation, GNN training, diagnostics) — verified by dedicated tests that run the real computation.
- **Implemented AND tested, but with the network boundary mocked**: every Spring Boot ↔ python-runtime interaction (`PythonRuntimeClient` is `@MockBean`-replaced in every backend test).
- **Stubbed, not implemented**: `train_gnn_task`'s sibling `run_quantum_experiment_task` (raises `NotImplementedError` explicitly, never returns a fabricated result).
- **Missing entirely**: embeddings, predictions, quantum execution, Neo4j writes, cancellation/retry, inference-serving — no code exists for any of these, on either backend.
