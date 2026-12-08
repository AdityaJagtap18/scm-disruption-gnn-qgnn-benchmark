# Architecture (current, as of this increment)

```
                      ┌─────────────────────────┐
  (not yet built)     │   Angular 18 frontend    │
                      └───────────┬─────────────┘
                                  │ HTTPS (JWT bearer)
                      ┌───────────▼─────────────┐
                      │  Spring Boot 3 backend   │  backend/
                      │  - auth (JWT, BCrypt)    │
                      │  - projects CRUD         │
                      │  - jobs + SSE relay      │
                      └───────────┬─────────────┘
                                  │ internal API (X-Internal-Api-Key)
                                  │ [not yet called by backend — see
                                  │  NEXT_STEPS.md #2]
                      ┌───────────▼─────────────┐
                      │  FastAPI python-runtime  │  python-runtime/
                      │  - dataset generation    │
                      │    adapter (real,tested) │
                      │  - training/quantum      │
                      │    adapters (stubs)      │
                      └───────────┬─────────────┘
                                  │ Celery (Redis broker/backend)
                      ┌───────────▼─────────────┐
                      │  Celery workers (cpu/gpu)│
                      └───────────┬─────────────┘
                                  │ imports, unmodified
                      ┌───────────▼─────────────┐
                      │  src/scm_dataset/        │  existing research
                      │  (generator, simulation, │  package — untouched
                      │   labels, validation,    │
                      │   export, modeling, ...) │
                      └──────────────────────────┘

Data stores: Postgres (app metadata: users/projects/jobs/dataset_versions/
models/embeddings/predictions), Neo4j (graph exploration — provisioned,
not yet populated by any pipeline), Redis (Celery broker/backend),
artifact_storage volume (dataset/model/embedding files).
```

## Why this shape

- The Python runtime is a thin adapter layer, not a reimplementation —
  every real computation (`generate_dataset`) delegates to
  `src/scm_dataset` functions that already existed before this task.
- Spring Boot owns identity, authorization and the `jobs` ledger; it does
  not run ML/quantum code itself, matching the brief's "do not duplicate
  business logic between Spring Boot and Python."
- Celery/Redis exist because dataset generation and (eventually) GNN/QGNN
  training are long-running CPU/GPU workloads that must not block an HTTP
  request thread — this was already true of the underlying research code's
  training loops before this task began, nothing new was invented to
  justify Celery's presence.

## Known gap

The backend ↔ python-runtime bridge now exists for both dataset generation
and GNN training (`DatasetGenerationService`/`DatasetGenerationJobPoller`
and `ModelTrainingService`/`ModelTrainingJobPoller`, each polling the
Python runtime's task-status endpoint on a 3s `@Scheduled` loop). The
biggest remaining architectural gap is **within** the Python runtime: there
is no adapter bridging `dataset_adapter.generate_dataset`'s raw output into
the richer "benchmark" format (`scripts/build_benchmark.py`'s output) that
`gnn_training_adapter.train_gnn` requires — so a dataset generated through
this platform's own P0-4 flow cannot yet be trained on through P0-5 without
a manual benchmark-build step in between. See `NEXT_STEPS.md`.
