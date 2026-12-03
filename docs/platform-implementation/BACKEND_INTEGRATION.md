# Backend Integration — Changes Made This Phase

## 1. CORS configuration (real bug, found by running the real stack)

**Problem**: Spring Security had no CORS configuration. The Angular dev
server's cross-origin `OPTIONS` preflight to `POST /api/v1/auth/login`
was rejected with `403` before reaching any controller — confirmed via
the browser's network panel (`net::ERR_FAILED` on the actual request,
`403` on the preflight), not assumed from reading code.

**Fix**: `backend/.../security/SecurityConfig.java` — added a
`CorsConfigurationSource` bean (`allowedOriginPatterns` defaulting to
`http://localhost:*` so any `ng serve` port works without editing config)
and wired `.cors(...)` into the security filter chain. Verified: all 12
backend tests still pass; the real login flow works end-to-end through
the browser after the fix.

**Production note**: `http://localhost:*` is a local-dev-only default
(`platform.cors.allowed-origin-patterns` is externalized specifically so
it can be overridden to the real frontend origin in a deployed
environment — this was not done, since no deployment environment exists
yet).

## 2. Local H2 dev profile (new, for manual verification without Docker)

**Why**: `docs/platform-audit/DATABASE_INFRASTRUCTURE_AUDIT.md` already
established that the Docker Compose stack has never been run (no Docker
daemon in this environment). To genuinely verify the frontend against a
*live* backend (not just `mvn test` against H2), a local-dev path was
needed that doesn't require Postgres.

**Added**:
- `backend/src/main/resources/application-local.yml` — H2, file-backed
  (`./.local-dev-db/scm_platform`, `AUTO_SERVER=TRUE` so it can be
  inspected with the H2 Shell tool while the app is running), schema
  auto-generated from JPA entities (`ddl-auto: update`), Flyway disabled
  (H2 cannot run `V2`'s `pgcrypto`-based seed migration).
- `backend/pom.xml` — a `local-dev` Maven profile putting `h2` on the
  **runtime** classpath (it's normally `test`-scoped only).
- `backend/.gitignore` — excludes `target/` and `.local-dev-db/`.

**Explicitly NOT a substitute for real Postgres verification** — this is
a development/manual-testing convenience, documented as such in both
files' own header comments. `DATABASE_INFRASTRUCTURE_AUDIT.md`'s
conclusion (Docker Compose unverified) still stands.

**How the one seeded user was created**: no registration endpoint exists
(by design — see `docs/platform-audit/BACKEND_AUDIT.md`). A dev user was
inserted directly into the running H2 file DB via the H2 Shell tool
(`org.h2.tools.Shell`, using the H2 jar already present in the local
Maven repo) with a real bcrypt hash generated via Python's `bcrypt`
library. This is a one-time manual step for local verification, not
platform code — a real deployment would run Flyway's `V2` seed migration
against real Postgres instead.

## 3. Celery eager mode (new, for manual verification without Redis)

**Why**: same motivation as #2 — no Redis/Docker available, but the real
dataset-generation flow needs Celery to actually run the task for a
genuine (not mocked) live verification.

**Added to `python-runtime/app/workers/celery_app.py`**:
`CELERY_TASK_ALWAYS_EAGER=true` (env-gated, off by default) switches the
broker/backend to Celery/Kombu's own in-process `memory://`/
`cache+memory://` transports — no new dependency, no Redis needed — and
runs tasks synchronously in the same process instead of dispatching to a
worker. `task_store_eager_result=True` so the existing
`GET /api/internal/v1/tasks/{id}` polling endpoint still works unchanged
against eager results.

**Verified for real**: a `TestClient`-based check confirmed a real
dataset-generation task runs synchronously and its result is retrievable
via the same status endpoint used in production mode (17/17
python-runtime tests still pass; eager mode is additive, not the default
test-suite behavior).

**Production note**: this must never be set in a real deployment — it
defeats the purpose of async workers. It exists solely so this phase's
live-stack verification didn't have to be skipped for lack of
infrastructure.

## 4. `jobId` exposed on `ModelResponse` + JWT-via-query-param for SSE

**Why**: The Training Monitor page needs the `Job` id behind a model's
training run to open an SSE connection, but `ModelController.ModelResponse`
never exposed it (only `GnnModel`'s own fields). Added `jobId` (nullable
string) to the response — purely additive, confirmed by all 12
pre-existing backend tests still passing unchanged.

**Why the second change**: the browser's native `EventSource` API cannot
set an `Authorization` header, so the already-working SSE endpoint
(`GET /api/v1/jobs/{id}/events`) was unreachable from real frontend code
despite being implemented and unit-tested since an earlier phase.
`JwtAuthFilter.java` now also accepts the JWT as a `?token=` query
parameter, but **only for request URIs ending in `/events`** — every
other endpoint still requires the `Authorization` header, so this isn't a
general "put the token in any URL" weakening. Covered by a new test file,
`JobEventsQueryParamAuthTest` (3 tests): the SSE route accepts a
query-param token, an unauthenticated request to it is still rejected,
and a *different* endpoint (`/api/v1/projects`) does NOT accept a
query-param token even though it has the same JWT filter.

**Verified live**: opened a real browser `EventSource` connection from
Angular, received a genuine `job-update` SSE message with real job
status/progress/timestamps pulled from the database, and watched the
connection close correctly once the job reached a terminal state.

**A real limitation surfaced by this verification**: because this
environment's Celery runs in eager/synchronous mode (no Redis — see
entry #3 above), a training job completes *before* the HTTP response
that submitted it even returns, so there is no observable "running with
partial progress" window to watch live in this sandbox. The SSE
mechanism itself is confirmed correct (it delivers whatever the job's
real state actually is); demonstrating a genuine multi-step live
progress sequence needs a real Celery worker + Redis broker (i.e. the
still-unverified Docker Compose stack), not a code change here.

## 5. Model promotion/rollback (new real backend capability, not a wiring-only change)

**Why**: `model-registry.html`'s "Promote to production"/"Rollback"
buttons previously only mutated an in-memory mock array client-side —
`models.stage` existed as a column but nothing in the backend ever
transitioned it. This is new backend logic, not purely plumbing, so it's
called out separately from the wiring-only changes above.

**Added**:
- `backend/.../model/ModelPromotionService.java` — `promote(projectId,
  modelId)` sets the target model's stage to `production` and demotes any
  other `production`-stage model in the same project to `staging` (mirrors
  the prototype's own mock JS semantics exactly: at most one production
  model per project). Guards: only a `completed`-status model can be
  promoted. `rollback(projectId, modelId)` sets a `production`-stage model
  to `archived`; guards that only a `production`-stage model can be rolled
  back.
- `ModelController` — `POST .../models/{modelId}/promote` and
  `.../rollback`, both authorized via the existing `requireOwnedProject`
  check (confirmed with a new non-owner-rejection test, 403).
- New test file `ModelPromotionFlowIntegrationTest` (5 tests): promote
  demotes the prior production model, promote rejects a non-`completed`
  model (400), rollback archives a production model, rollback rejects a
  non-`production` model (400), promote rejects a non-owner (403). 20/20
  backend tests pass (15 pre-existing + 5 new).

**Verified live**: through the real Angular UI at `/data-scientist/registry`
against the real H2-backed local stack — promoted a real completed model
(`009492c6…`, PR-AUC 0.634) to `production`, which correctly demoted the
other `staging` model; the stage badge updated on page reload and the raw
`GET /models` response body was inspected directly (not just the
rendered UI) to confirm the real persisted state. Then rolled it back to
`archived`, same verification method.

## 6. Dataset artifact browsing (new real backend capability — unlocks 3 Data Engineer pages)

**Why**: Dataset Explorer, Feature Engineering and Graph Studio all need
to show real data from a generated dataset version, but nothing exposed
the real files (`operations/`, `labels/`, `events/`, `graph/` CSVs) a
dataset version's generation job already wrote to disk under its
`storagePath`. Rather than invent preview data, this reads those real
files directly.

**Added**:
- `backend/.../dataset/DatasetArtifactService.java` — `listFiles(dataset)`
  walks the dataset's real `storagePath` and returns each real file's
  relative path, category (its top-level subfolder) and size.
  `previewCsv(dataset, relativePath, limit)` reads a real `.csv` file's
  header and up to `limit` real data rows, reporting the true total row
  count and whether the preview was truncated. Path traversal is
  prevented by resolving the requested path against the dataset's own
  storage root and rejecting anything that resolves outside it; only
  `.csv` files can be previewed.
- `DatasetController` — `GET .../datasets/{id}/files` and
  `.../files/preview?path=&limit=`, both behind the existing
  `requireOwnedProject` check.
- New test file `DatasetArtifactFlowIntegrationTest` (5 tests: real file
  listing, real CSV preview content, path-traversal rejection (400),
  non-`.csv` rejection (400), non-owner rejection (403)), using real
  temp-directory CSV files written by the test itself. 25/25 backend
  tests pass (20 pre-existing + 5 new).

**Verified live**: through the real Angular UI, listed and previewed the
actual CSV files under a real generated dataset's `/tmp/scm-local-artifacts/datasets/*/`
directory (file sizes, column headers and row data all matched the real
files on disk, confirmed independently via `head`/`ls`).

## 7. Data Engineer → Data Scientist bridge: real dataset-to-benchmark promotion (Phase 2)

**Why**: Every prior phase's docs flagged the same gap — dataset
generation's output format ≠ the `data/benchmark/<id>/` format GNN
training requires — as the single blocker preventing a real "train on
what I just generated" flow. `infra/postgres/migrations/V4`'s own
comment said to "revisit once `build_benchmark.py` is wrapped." This
phase wraps it.

**Added**:
- `python-runtime/app/adapters/benchmark_adapter.py` —
  `promote_dataset_to_benchmark(dataset_dir, benchmark_id)` copies a
  real dataset directory into `BENCHMARK_ROOT/<benchmark_id>/`, ensures
  `metadata/` exists, and computes real `splits/` using the exact same
  `scm_dataset.benchmark.splits` functions (`temporal_split`,
  `scenario_split`, `severity_split`) `scripts/build_benchmark.py`
  already calls — for one dataset instead of a whole folder. Real path
  validation (benchmark id regex, dataset-dir existence, `graph/`
  presence) raises `BenchmarkPromotionError` → HTTP 400.
- New FastAPI endpoints: `GET /api/internal/v1/benchmarks` (wraps the
  existing `_available_dataset_ids()`), `POST /api/internal/v1/benchmarks/promote`.
- `backend/.../dataset/DatasetBenchmarkPromotionService.java` — calls
  the above via `PythonRuntimeClient`, requires the dataset to be
  `ready`, persists the real returned `benchmarkId` onto the
  `DatasetVersion` row (new `benchmark_id` column,
  `V5__dataset_versions_benchmark_id.sql`).
- `backend/.../model/BenchmarkController.java` — `GET /api/v1/benchmarks`,
  a thin pass-through, not project-scoped (benchmarks are a shared
  filesystem resource).
- New test files: `DatasetBenchmarkPromotionFlowIntegrationTest` (5
  tests), `test_benchmark_adapter.py` (4), plus 5 new `test_api.py`
  cases.

**Real bug found and fixed**: see `DATA_SCIENTIST_STATUS.md` / `TESTING_REPORT.md`
— the adapter's first version copied `build_benchmark.py`'s `if events:`
guard, which skips 2 of 3 required split files for a zero-event dataset.
Fixed to always write all three.

**Verified live**: promoted a real dataset → real benchmark directory
confirmed on disk (`ls`/`find`) → trained a real model against it →
reached `completed` with a real checkpoint, confirmed via the raw job
response.

## 8. Real embedding publishing (Phase 2)

**Why**: Model Registry's "Publish embeddings to Quantum Engineer"
button had no backend behind it at all.

**Added**:
- `python-runtime/app/adapters/embedding_adapter.py` —
  `extract_and_save_embeddings(...)` composes 3 real, unmodified
  functions: `gnn_training_adapter.build_config` (same config builder
  training uses), `pipeline.prepare` (same benchmark-loading step),
  `graph_embedding_reduction.load_frozen_encoder` +
  `extract_supplier_embeddings` (the exact function every QGNN research
  script already uses to get a trained encoder's embeddings). Writes a
  real CSV (`supplier_id, time, emb_0..emb_N`) to disk.
- New FastAPI endpoint: `POST /api/internal/v1/models/publish-embeddings`.
- `backend/.../model/EmbeddingPublicationService.java` — requires a
  `completed` model with a real checkpoint, persists the real returned
  path + a timestamp onto new `GnnModel.embeddingsPath`/
  `embeddingsPublishedAt` columns (`V6__models_embeddings_published.sql`).
- `ModelController` — `POST .../models/{id}/publish-embeddings`.
- New test files: `EmbeddingPublicationFlowIntegrationTest` (4 tests),
  `test_embedding_adapter.py` (2), plus 3 new `test_api.py` cases.

**Verified live**: published embeddings for a real completed model →
real 7.1 MB CSV (300 suppliers × 89 timesteps × 16-dim) confirmed on
disk by reading the file directly, not just the UI badge.

**What this does NOT do**: make the embeddings discoverable by an actual
Quantum Engineer workspace page — that persona still has no real pages
at all. The artifact and its publication metadata are real; a consumer
does not exist yet.

## 9. Experiment archive action (Phase 2)

**Added**: `ModelPromotionService.archive(projectId, modelId)` — archives
any non-production model directly (a production model must be rolled
back first, preserving the "at most one production model" invariant
rather than letting archive bypass it). `POST .../models/{id}/archive`.
2 new tests in `ModelPromotionFlowIntegrationTest`.

## 10. Quantum Engineer workspace backend (Phase 3)

**Why**: the platform audit found real, working PennyLane/Qiskit
quantum circuit code (`src/scm_dataset/modeling/quantum_encoding/`) with
zero platform integration — every Quantum Engineer workflow was
`NOT_STARTED` at the platform level despite the research code genuinely
executing (on local classical simulators; CUDA-Q and qBraid were both
evaluated and rejected in an earlier phase, confirmed not installed).

**Added**:
- `python-runtime/app/adapters/quantum_adapter.py` — wraps
  `quantum_encoding.costing.circuit_metrics()` (real `qml.specs`
  circuit-structure measurement) and `quantum_encoding.transpilation.transpile_and_compare()`
  (real Qiskit transpilation), both completely unmodified. Input
  validation matches the real constraints these functions impose (3
  real encoding types, 2 real ansatz choices, qubit count NOT
  independently selectable since it's determined by encoding).
- `python-runtime/app/adapters/quantum_research_adapter.py` — read-only:
  aggregates 65 real `quantum_resource_summary.json` files (one per
  actual historical training run) and reads the real, already-computed
  `CLASSICAL_VS_QUANTUM_REPORT.csv` (paired tests, Cohen's d, bootstrap
  CIs, Holm-corrected p-values). No new statistic is computed.
- `python-runtime/app/adapters/embedding_projection_adapter.py` — real
  `sklearn.decomposition.PCA` fit on a real published-embeddings CSV
  (the Phase 2 `embedding_adapter.py` output), projecting to 2D for
  visualization. Pure linear algebra on already-written data; no model
  or embedding content is modified.
- New FastAPI endpoints: `POST /api/internal/v1/quantum/circuit-metrics`,
  `.../transpile`, `GET .../research-summary`, `GET .../historical-runs`,
  `GET .../classical-vs-quantum-report`, `POST .../embeddings/project`.
- `backend/.../quantum/QuantumController.java` — thin pass-throughs for
  the stateless/shared endpoints above (not project-scoped, same
  reasoning as `BenchmarkController`); plus `GET /api/v1/quantum/embeddings`
  and `POST /api/v1/quantum/embeddings/{modelId}/project`, which ARE
  ownership-scoped (`GnnModel.createdBy`) since this platform's
  single-owner `Project` model has no team-sharing concept — true
  cross-persona discovery is out of scope and stated plainly, not
  silently assumed.
- `ModelRepository.findByCreatedByIdAndEmbeddingsPathIsNotNull()` — new
  derived query backing the embeddings-discovery endpoint.
- New test files: `QuantumControllerIntegrationTest` (6 tests, including
  a real non-owner-rejection test for both the discovery and projection
  endpoints), `test_quantum_adapter.py` (6), `test_quantum_research_adapter.py`
  (6), `test_embedding_projection_adapter.py` (4), plus 16 new
  `test_api.py` cases.

**Verified live**: all 9 real pages clicked through against the real
backend — Circuit Designer's amplitude-encoding analysis correctly
showed 3 qubits (fewer than angle/basis) with the real
`state_prep_decomposition_available: false` gap surfaced; Circuit
Optimization's transpilation genuinely increased gate count (30→98,
real basis-gate decomposition overhead, not a canned "always improves"
table); Embedding Studio's PCA showed a real 26,700-row projection
(300 suppliers × 89 timesteps, exactly matching the known file) with a
real non-random cluster shape.

## What was NOT changed

Beyond the additions above (Phases 1–3), no existing endpoint, service,
repository, or entity was modified. No new backend capability for
inference was added — Supply Chain SME remains `NOT_STARTED` per
`docs/platform-audit/`, out of scope for this phase. No GNN/QGNN
research code (`src/scm_dataset/modeling/{graphsage,gat,gcn}.py`,
`train.py`, `evaluate.py`, nor any file under `quantum/`/`quantum_encoding/`)
was modified — every new backend piece across all three phases only
calls existing, unmodified functions from that package.
