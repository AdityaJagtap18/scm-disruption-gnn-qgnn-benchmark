# Executive Summary — Platform Completion Audit

**Date of audit**: 2026-12-02. **Branch**: `UI-addition` (commit `08dbe49`, plus
extensive uncommitted work — see below). All findings below are verified
against actual source code and real test runs performed during this audit,
not against documentation claims alone.

## Verified test baselines (run during this audit, not assumed)

| Suite | Result |
|---|---|
| `tests/` (Python research package) | **549 passed, 2 skipped** |
| `python-runtime/tests/` (FastAPI/Celery adapters) | **17 passed** |
| `backend/` (Spring Boot, Maven, H2) | **12 passed** (5 test classes) |

## One-paragraph assessment

This is a **mature, well-tested research codebase** (the `scm_dataset`
Python package: data generation, classical GNNs, QGNN research) wrapped by
a **newly-built, partially-integrated application layer** (Spring Boot +
FastAPI/Celery, built entirely in recent sessions) and a **fully-mocked,
backend-disconnected frontend prototype** (44 static HTML pages across 4
personas + login/selector, zero API calls anywhere in the HTML/JS — verified
by grep, not assumed). The application layer currently implements exactly
two end-to-end workflows for real (dataset generation, GNN training
submission+tracking), both tested only against H2/mocked boundaries, never
against real Postgres/Redis/a running Python runtime (no Docker available
in this environment — the single biggest unverified assumption in the
whole platform). Every other workflow named in this audit's scope —
embeddings, quantum, inference, Neo4j, all four persona UIs, Angular
itself — is `NOT_STARTED` on the backend side, regardless of how complete
the matching UI mockup looks.

## Frontend vs. backend, in one line each

- **Frontend**: visually complete (44 pages, 4 personas + login, consistent
  design system), functionally a **standalone demo** — every number, chart,
  and table is deterministic seeded mock data generated in-browser; zero
  backend integration; Angular migration **not started** (no `angular.json`,
  no frontend project anywhere in the repo).
- **Backend**: a correctly-structured but narrow slice — auth, projects,
  jobs (generic), dataset generation (real pipeline wrapped, tested with
  mocked transport), GNN training (same). No workspace-specific APIs for
  any of the four personas exist yet (no quantum, embedding, prediction,
  or SME-specific endpoints).

## Four personas, one line each

- **Data Engineer**: UI 100% mocked; backend has dataset generation
  (`POST /api/v1/projects/{id}/datasets/generate`) wired to the real
  `scm_dataset` generator pipeline and tested — but the UI doesn't call it,
  and the generated-dataset format isn't compatible with GNN training yet
  (see "the P0-4/P0-5 gap" below).
- **Data Scientist**: UI 100% mocked; backend has GNN training
  (`POST /api/v1/projects/{id}/models/train`) wired to the real
  `modeling.train_graphsage` pipeline and tested, including a new
  oversmoothing-mitigation variant (Residual GraphSAGE) — but only trains
  against 4 **pre-existing** benchmark datasets on disk, not anything a
  user generates through the platform.
- **Quantum Engineer**: UI 100% mocked (most functionally rich prototype
  of the four — a QA sweep found and fixed real bugs in it this session);
  zero backend integration of any kind. Real PennyLane/Qiskit quantum
  research code exists in `src/scm_dataset/modeling/{qgnn*,quantum*}` but
  is not wrapped by any adapter.
- **Supply Chain SME**: UI 100% mocked; zero backend integration; no
  inference/prediction-serving code exists anywhere (Python or Java) for
  this persona to eventually call.

## The most important missing integration

**There is no bridge between dataset generation (P0-4) and GNN training
(P0-5).** `dataset_adapter.generate_dataset` produces raw graph/operations/
events/labels directories; `gnn_training_adapter.train_gnn` requires a
richer "benchmark" format (with temporal/scenario/severity splits and a
feature audit) that only exists for 4 datasets already checked into
`data/benchmark/` via a separate, unwrapped script
(`scripts/build_benchmark.py`). A user cannot currently generate a dataset
through the platform and then train on it — the two halves of the
"generate → train" story work, but not together.

## Top 10 implementation priorities (detail in `RECOMMENDED_IMPLEMENTATION_ROADMAP.md`)

1. Verify the Docker Compose stack for real (Postgres/Neo4j/Redis/backend/
   python-runtime all actually running together) — nothing below this is
   trustworthy until this is confirmed outside H2/mocks.
2. Wrap `scripts/build_benchmark.py` so generated datasets become trainable.
3. Embedding artifact publishing (P0-6) — currently `NOT_STARTED`.
4. Label-free inference / `predict_snapshot()` (P0-7) — currently
   `NOT_STARTED`; this is what the SME persona needs to show anything real.
5. Neo4j graph sync — provisioned in Docker Compose, never written to.
6. Angular workspace foundation — `NOT_STARTED`.
7. Wire the Data Engineer UI's "Generate Dataset" action to the real,
   already-working backend endpoint (lowest-effort real integration
   available today).
8. Wire the Data Scientist UI's training flow similarly.
9. Quantum execution adapter (wrap existing PennyLane/Qiskit code).
10. SME prediction-serving endpoint, once inference (priority 4) exists.

## Tests that could not be executed, and why

- The full Docker Compose stack (Postgres, Neo4j, Redis, backend,
  python-runtime, Celery workers together) — **no Docker daemon in this
  environment**. This is the single largest unverified assumption
  underlying every "tested" claim below: all backend/Python-runtime tests
  use H2 and mocked HTTP boundaries, never the real stack.
- Any Angular test — no Angular project exists to test.
- Any quantum-adapter test — no quantum adapter exists to test.
- Any frontend-to-backend integration test — the frontend makes no API
  calls, so there is nothing to integration-test.

See the 11 companion documents in this directory for full file-level
evidence behind every claim above.
