# Known Limitations

- **Docker Compose stack has not been run.** This sandbox has no Docker
  daemon. `infra/docker-compose.yml`, both Dockerfiles, and the Flyway
  migration SQL are reviewed and internally consistent but **unverified
  against real Postgres/Neo4j/Redis**. First thing to do on a machine with
  Docker: `cd infra && cp .env.example .env && docker compose up --build`,
  then confirm Flyway applied `V1`/`V2` and `GET /actuator/health` is green.
- **No real Redis broker was exercised.** Celery's task-progress reporting
  (`update_state`) and the `celery-worker-*` services are standard Celery
  usage but have not been run end-to-end here; python-runtime's own tests
  mock the Celery task at the API-boundary level for this reason.
- ~~**Backend jobs table and Celery are not yet bridged.**~~ **Done.**
  `DatasetGenerationService` + `DatasetGenerationJobPoller` now bridge them
  (see `IMPLEMENTATION_STATUS.md` P0-4). Still unverified against a real
  running python-runtime/Celery/Redis (no Docker in this sandbox) — the
  bridge logic itself is tested with the HTTP client mocked at the boundary.
- **`ProjectController` authorizes by `owner_id` only** — the
  `project_members` table exists in the schema but isn't read yet. Fine for
  a single-owner demo; not real multi-user RBAC yet.
- **GPU support in Compose is commented out** (`celery-worker-gpu` runs
  CPU-only until the NVIDIA Container Toolkit + `deploy.resources` block is
  added and confirmed against an actual GPU host).
- ~~**GNN training ... adapters are not started**~~ **GNN training is now
  implemented and really tested** (all 3 architectures, real benchmark
  data) — see `IMPLEMENTATION_STATUS.md` P0-5. Two things it surfaced:
  - **No bridge yet between P0-4's dataset generation and P0-5's training.**
    `gnn_training_adapter.py` can only train against a benchmark already
    built on disk under `data/benchmark/<id>/` (via `scripts/build_benchmark.py`,
    not yet wrapped) — not against a dataset freshly produced by
    `dataset_adapter.generate_dataset`. This is the most important
    remaining pipeline gap.
  - **No model promotion workflow.** `models.stage` exists and defaults to
    `staging`; nothing transitions a model to `production` yet.
  Embedding publishing (P0-6) and inference (P0-7) adapters are still not
  started. `run_quantum_experiment_task` still deliberately raises
  `NotImplementedError` rather than fabricate a result.
- **No Angular work has begun.** Nothing in `UI design/quantum-supply-prototype/`
  was touched by this effort.
- **CUDA-Q and qBraid** (per `docs/cudaq/`, `docs/qbraid/`) are evaluation
  documents without a working runtime integration in this repo — treat
  them as research findings, not an available execution backend, until a
  working install is independently confirmed.
