# Recommended Implementation Roadmap

Dependency-aware, adjusted from the task's suggested ordering based on
what this audit actually found (notably: Angular is moved later than
suggested, since wiring real backend features is higher-value than
building UI for features that don't exist yet; the benchmark-build gap is
inserted as its own early item since it was discovered during this audit
as a previously-undocumented blocker).

## 1. Verify the infrastructure stack
- **Objective**: Confirm Postgres/Neo4j/Redis/backend/python-runtime
  actually work together, not just in isolation with mocks.
- **Status**: BLOCKED (no Docker in current environment).
- **Dependencies**: none (foundational).
- **Files**: `infra/docker-compose.yml`, both Dockerfiles, all 4 migrations.
- **Scope**: `docker compose up --build`; confirm health checks; confirm
  Flyway applies V1-V4 cleanly against real Postgres (specifically V2's
  `pgcrypto` usage, untestable on H2).
- **Acceptance criteria**: all 7 services healthy; a manual `curl` through
  backend → python-runtime → Celery → Redis round-trip succeeds for one
  dataset-generation job.
- **Testing**: manual + a new integration test suite that runs against
  real Postgres/Redis (e.g. Testcontainers) once Docker is available.
- **Priority**: P0 — everything else's "tested" claims are provisional
  until this happens.

## 2. Wrap `scripts/build_benchmark.py`
- **Objective**: connect dataset generation output to GNN training input.
- **Status**: NOT_STARTED.
- **Dependencies**: none technically, but low value until #1 confirms the
  generation pipeline runs in the real stack.
- **Files**: new `python-runtime/app/adapters/benchmark_build_adapter.py`;
  read `scripts/build_benchmark.py` closely first (not done in this audit
  — flagged, not assumed).
- **Scope**: wrap the script's logic as a callable adapter + Celery task,
  following the exact pattern of `dataset_adapter.py`/`gnn_training_adapter.py`.
- **Acceptance criteria**: a dataset generated via the platform can be
  passed to GNN training and produce real metrics, without manually
  running `build_benchmark.py` by hand.
- **Testing**: a real end-to-end test, generate → build benchmark → train,
  against a small/fast config.
- **Priority**: P0 — the single highest-value missing adapter.

## 3. Embedding artifact publishing
- **Objective**: wrap `graph_embedding_reduction.py` as a platform adapter.
- **Status**: NOT_STARTED.
- **Dependencies**: a trained model (✓ exists via item already shipped).
- **Files**: new `python-runtime/app/adapters/embedding_adapter.py`;
  backend `embedding/` package (entity/repo/controller/service), `V1`'s
  `embeddings` table already exists.
- **Scope**: per the original P0-6 brief — preserve node IDs, node types,
  dataset version, source model, dim, feature schema version, checksum.
- **Acceptance criteria**: a Data Scientist can publish embeddings from a
  completed training run; a Quantum Engineer adapter (once it exists)
  could load the exact published version.
- **Testing**: round-trip test (publish → load → dimensions/checksum match).
- **Priority**: P1.

## 4. Label-free inference / prediction serving
- **Objective**: a real `predict_snapshot()`-equivalent for classical
  models first (fastest path — doesn't need item 3).
- **Status**: NOT_STARTED.
- **Dependencies**: a trained, promoted model.
- **Files**: new `python-runtime/app/adapters/inference_adapter.py`
  (wrapping `evaluate.generate_predictions` against a fresh snapshot, no
  labels); backend `prediction/` package; `predictions` table already exists.
- **Scope**: load promoted model + its `FeaturePreprocessor`, build a
  snapshot without labels, predict, persist to `predictions`.
- **Acceptance criteria**: an SME page could show real, ranked supplier
  risk scores.
- **Testing**: verify predictions never use ground-truth labels for
  fitting (mirror the project's existing `test_cross_dataset.py` discipline).
- **Priority**: P1 — unlocks the entire SME persona's most important feature.

## 5. Neo4j graph synchronization
- **Objective**: sync generated graphs into Neo4j for relationship queries.
- **Status**: NOT_STARTED.
- **Dependencies**: none (parallel to items 3-4).
- **Files**: new sync step in `dataset_adapter.py` or a dedicated adapter;
  a Neo4j driver dependency (new, justified).
- **Scope**: write nodes/edges after successful generation.
- **Acceptance criteria**: a Cypher query against Neo4j returns the same
  graph structure as the generated `graph/` CSVs.
- **Testing**: schema/count parity test between Postgres-recorded metadata
  and Neo4j's actual node/edge counts.
- **Priority**: P1 (parallel track to items 3-4; not blocking them).

## 6. Angular application foundation
- **Objective**: a real Angular 18+ standalone project, auth, routing,
  shared design-system port from the existing CSS.
- **Status**: NOT_STARTED.
- **Dependencies**: none technically; sequenced here (not first) because
  wiring it to working backend features (items 1-5 partially done) is more
  valuable than an empty shell.
- **Files**: new `frontend/` directory.
- **Scope**: per `ARCHITECTURE.md`'s existing target description —
  standalone components, JWT auth service + interceptor, route guards,
  typed API services for the endpoints that already exist (auth, projects,
  jobs, datasets, models).
- **Acceptance criteria**: login → see a real project list → trigger a
  real dataset generation → see its real job progress via SSE.
- **Testing**: component tests + the one real integration flow above.
- **Priority**: P1/P2 depending on how much of items 1-5 is done first.

## 7-10. Per-persona workspace wiring (Data Engineer, Data Scientist, Quantum Engineer, SME)
- **Objective**: connect each persona's Angular pages to its real backend
  features, preserving the existing HTML prototype's visual design.
- **Status**: NOT_STARTED (depends on item 6).
- **Dependencies**: Data Engineer and Data Scientist can start as soon as
  item 6 exists (their backend features already work). Quantum Engineer
  needs a quantum adapter (not yet scoped — lowest-maturity persona
  backend-side). SME needs items 3-5.
- **Priority**: P2, in the order Data Engineer → Data Scientist →
  Quantum Engineer → SME (matches backend readiness order found in this audit).

## 11. End-to-end testing across all personas
- **Objective**: the 6 priority journeys in `END_TO_END_INTEGRATION_AUDIT.md`,
  verified through the real stack including a real frontend.
- **Status**: NOT_STARTED (nothing to test until the above exists).
- **Priority**: P2/P3, final gate before calling any journey "done."

## What this roadmap deliberately does not include

A quantum-execution adapter is not prioritized above P2/P3 — per this
audit's findings, it has the least existing platform-readiness (no
adapter, no clear noise/error-mitigation research code located) and the
clearest existing research substitute (the static prototype already
demonstrates the intended UX faithfully). Recommend revisiting its
priority only after items 1-6 are solid.
