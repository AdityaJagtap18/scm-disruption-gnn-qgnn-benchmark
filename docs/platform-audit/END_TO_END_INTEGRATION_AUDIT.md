# End-to-End Integration Audit

For each priority journey: `Frontend → Angular/API client → Spring Boot
controller → Spring Boot service → Python runtime → Celery worker →
research module → artifact/DB persistence → API response → frontend`.
**No Angular client exists** (confirmed, `FRONTEND_AUDIT.md`), so every
journey below actually stops at "Frontend" immediately — the frontend
segment is listed once here rather than repeated per journey, and the
rest of the trace describes what would happen if the frontend called the
real backend, which none of them currently do.

## 1. Data Engineer generates and publishes a dataset

```
Frontend (synthetic-generator.html)  ✗ STOPS HERE — no API call exists
  ↓ [if it called the backend:]
Spring Boot: DatasetController.generate()                         ✓ real, tested
  → DatasetGenerationService.submit()                             ✓ real, tested (H2)
  → PythonRuntimeClient.submitDatasetGeneration()                 ✓ real code, mocked in every test
  ↓ [real network hop — NEVER EXERCISED, no Docker in this env]
Python runtime: POST /api/internal/v1/datasets/generate            ✓ real, tested (Celery task mocked)
  → generate_dataset_task.delay()                                 ✓ real code
  ↓ [real Celery/Redis dispatch — NEVER EXERCISED]
Celery worker → dataset_adapter.generate_dataset()                 ✓ REAL, run end-to-end against base.yaml in testing
  → scm_dataset.generator/simulation/labels/export (unmodified)   ✓ real, verified
Artifact persistence: ARTIFACT_STORAGE_DIR/datasets/<label>/       ✓ real file writes (tested to tmp_path only)
  ↑ [poller] DatasetGenerationJobPoller.pollRunningJobs()          ✓ real, tested with mocked Celery response
  → dataset_versions row → status=ready                           ✓ real, tested
Frontend reads the result                                          ✗ no UI wiring
```
**Stops at**: frontend (no call made). **Deepest verified point**: the
Python-pipeline computation itself (real, tested). **Never verified**: the
actual network hops between the three processes (backend↔python-runtime,
python-runtime↔Celery↔Redis).

## 2. Data Scientist selects a dataset and trains a GNN

```
Frontend (dataset-selection.html → architecture-studio.html)       ✗ STOPS HERE
  ↓ [if it called the backend:]
Spring Boot: ModelController.train()                                ✓ real, tested (H2, mocked Python client)
  → ModelTrainingService.submit() (architecture name translation)   ✓ real, tested specifically for this
  → PythonRuntimeClient.submitGnnTraining()                         ✓ real code, mocked in tests
  ↓ [real network hop — NEVER EXERCISED]
Python runtime: POST /api/internal/v1/models/train                  ✓ real, tested (Celery task mocked)
  → train_gnn_task.delay() → gnn_training_adapter.train_gnn()       ✓ REAL, run end-to-end for all 3 architectures
  → modeling.{pipeline,train,evaluate} (unmodified)                 ✓ real, verified
  ↑ [CRITICAL GAP] requires a benchmark already built under
    data/benchmark/<id>/ — a dataset produced by journey #1 is NOT
    in this format. Only 4 pre-existing benchmarks work today.       ✗ BLOCKED here if starting from journey #1's output
Checkpoint + metrics persistence                                    ✓ real (tested to tmp_path)
  ↑ [poller] ModelTrainingJobPoller → models row → status=completed  ✓ real, tested with mocked Celery response
Frontend reads the result                                           ✗ no UI wiring
```
**Stops at**: frontend (no call made), AND independently blocked by the
dataset-format gap if actually chained after journey #1.

## 3. Data Scientist publishes embeddings

```
Frontend (model-registry.html "Publish embeddings" button)          ✗ mock only, no API call
Backend                                                              ✗ NOT_STARTED — no embeddings controller/service exists
Python runtime                                                      ✗ NOT_STARTED — no adapter wraps graph_embedding_reduction.py
Research code (graph_embedding_reduction.py)                        ✓ real, exists, callable directly in Python — never invoked by the platform
```
**Stops at**: there is no platform code path at all. The research
function this would wrap already exists and works.

## 4. Quantum Engineer loads embeddings and runs a quantum experiment

```
Frontend (embedding-studio.html → execution-manager.html)           ✗ mock only
Backend                                                              ✗ NOT_STARTED — no quantum controller exists
Python runtime                                                      ✗ run_quantum_experiment_task raises NotImplementedError explicitly
Research code (modeling/quantum/*, modeling/qgnn*.py)                ✓ real, PennyLane-based, exists — never invoked by the platform
```
**Stops at**: there is no platform code path. Blocked on journey #3
(embeddings) even if a quantum adapter existed, since there would be
nothing real to load.

## 5. SME views real supplier risk predictions

```
Frontend (supplier-intelligence.html)                                ✗ mock only
Backend                                                              ✗ NOT_STARTED — no predictions controller exists
Python runtime                                                      ✗ NOT_STARTED — no predict_snapshot()-equivalent adapter exists anywhere
```
**Stops at**: inference itself doesn't exist, in any language, at any
layer. This is the deepest blocker of the six journeys — journeys 3 and 4
at least have real research code to eventually wrap; inference has none.

## 6. SME creates a scenario and evaluates its impact

```
Frontend (scenario-simulation.html)                                  ✗ mock only
Backend                                                              ✗ NOT_STARTED
Python runtime                                                      ✗ NOT_STARTED — no parameterized-re-simulation adapter exists
  (dataset_adapter.generate_dataset always runs a FULL generation
   from a named config file, not a "what if X changes" delta against
   an existing dataset)
Research code (simulation.engine.run_simulation)                     ✓ real, could in principle be re-invoked with modified parameters
```
**Stops at**: no platform code path; the underlying simulation function
is real but not designed for this on-demand, parameterized use case as-is.

## Overall pattern across all 6 journeys

**All six stop at the frontend**, because no frontend code makes any API
call. Journeys #1 and #2 are the only two where the chain *continues
meaningfully* past the frontend into real, tested backend+Python code —
but even they have never been exercised as a real network-connected
system (no Docker), and #2 is further blocked by the dataset-format gap
when chained after #1. Journeys #3–#6 have no platform code path at all,
in decreasing order of "how much real research code already exists to
eventually wrap" (#3 has the most, #5 has none).
