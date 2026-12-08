# Blockers and Dependencies

## Blocker 1 — Docker Compose has never been run (BLOCKED, external: no Docker daemon in this environment)

Affects: every claim of "tested" for backend↔python-runtime communication,
every claim about Postgres/Neo4j/Redis actually working together.
**Not fixable from within this environment** — needs a machine with Docker
installed. Until then, treat every `TESTED_IN_ISOLATION` status in this
audit as "tested assuming the mocked boundary behaves like the real one,"
not as "tested."

## Blocker 2 — Dataset generation output ≠ GNN training input format

`dataset_adapter.generate_dataset` (P0-4) writes raw
`graph/operations/events/labels/` directories. `gnn_training_adapter.train_gnn`
(P0-5) requires a "benchmark" (adds `splits/`, `metadata/`, a feature
audit) built by `scripts/build_benchmark.py`, which has no platform
adapter. **Dependency**: wrap `build_benchmark.py` before any end-to-end
"generate then train" user journey can work. Schema consequence already
paid for: `models.dataset_version_id` was made nullable and
`benchmark_dataset_id` added (`V4__models_benchmark_dataset_id.sql`)
specifically because this gap meant a `models` row couldn't honestly
reference a `dataset_versions` row yet.

## Blocker 3 — No embedding artifact adapter

`graph_embedding_reduction.py`'s `load_frozen_encoder`/
`extract_supplier_embeddings` are real and tested at the research level,
but nothing in `python-runtime/` or `backend/` wraps them. **Dependency**:
blocks the Data Scientist → Quantum Engineer handoff (journey #3) and is
also a prerequisite for a production-quality inference pipeline (a
`predict_snapshot()` for the full hybrid QGNN path would need published
embeddings, though a classical-only inference path would not).

## Blocker 4 — No inference adapter at all

Not partially done — **zero code exists**, in any language, for
label-free prediction on a new graph snapshot. **Dependency**: blocks
essentially the entire Supply Chain SME persona (14/14 features
`NOT_STARTED`). This is independent of Blocker 3 for a classical-only
inference path (a trained GraphSAGE/GAT/GCN checkpoint + the existing
`evaluate.generate_predictions` function could serve classical predictions
today without needing the embedding/quantum chain at all) — worth noting
as a potential fast path.

## Blocker 5 — No Neo4j integration

Provisioned in Docker Compose, zero code writes to or reads from it.
**Dependency**: blocks graph-visualization and risk-propagation SME
features specifically; does NOT block prediction-serving SME features
(those depend on Blockers 3/4, not this one) — these two blockers can be
resolved in parallel.

## Blocker 6 — Zero frontend-backend integration

The frontend makes no API calls anywhere. **Dependency**: blocks every
feature in `FEATURE_COMPLETION_MATRIX.md` from being experienced as
"working," independent of backend readiness. Lowest-risk, highest-value
near-term work: wiring the Data Engineer and Data Scientist UIs to the
two backend flows that already work (dataset generation, GNN training) —
no new backend code required for this specific pair.

## Blocker 7 — No Angular project exists

**Dependency**: every item above assumes wiring happens in Angular per
the platform's stated target architecture (`ARCHITECTURE.md`). Starting
Angular is itself zero-dependency (can begin immediately) but is a large,
separate effort (component architecture, routing, auth guards, API
services) before it could even reach feature parity with the existing
static HTML prototype's visual completeness.

## Dependency graph (textual)

```
Docker verified ─────────────────────────────┐
                                              ▼
build_benchmark.py adapter ──► generate→train journey works
                                              │
embedding adapter ──► DS→QE handoff           │
      │                                       │
      ▼                                       │
inference adapter (also independently         │
  unlockable via classical-only path) ──► SME predictions
                                              │
Neo4j sync (parallel, independent) ──► SME graph features
                                              │
Angular foundation (parallel, independent) ──► any UI wiring at all
                                              │
Frontend API wiring (per persona, depends on Angular +
  whichever backend features are ready) ──► user-visible completion
```
