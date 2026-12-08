# Data Scientist Workspace Status

**All 11 Angular routes real and end-to-end-verified** (8 prototype pages
+ Model Registry + the 2 pre-existing pages), the second persona to
reach full page coverage after Data Engineer. See
`FEATURE_COMPLETION_MATRIX.md` for one-line evidence per page; this file
gives per-page detail and honest scope limits.

| Prototype page | Route | Status | Notes |
|---|---|---|---|
| `dataset-selection.html` | `/data-scientist/dataset-selection` | **END_TO_END_VERIFIED** | Real bridge: lists real Data Engineer datasets, "Promote to training benchmark" calls the new `DatasetBenchmarkPromotionService` → `benchmark_adapter.py`, which copies the dataset into `data/benchmark/<id>/` with real splits. "Use in Architecture Studio" carries the real benchmark id forward via a router query param. Verified live: promoted a real dataset, trained a real model on it end-to-end (see `BACKEND_INTEGRATION.md` for the real bug found and fixed along the way) |
| `architecture-studio.html` | `/data-scientist` | **END_TO_END_VERIFIED** | Unchanged behavior, preserved; benchmark dropdown is now the real, dynamic `GET /api/v1/benchmarks` list (was a hardcoded 4-id array) |
| `experiment-manager.html` | `/data-scientist/experiments` | **END_TO_END_VERIFIED** | A richer management view over the same real `GnnModel` rows (confirmed: no separate "Experiment" entity exists anywhere in the backend) — full status history (not just completed), real submit, real archive (new `ModelPromotionService.archive()`). "Cancel execution" intentionally NOT implemented — no real job-cancellation mechanism exists anywhere in this platform, stated on-page rather than faked |
| `training-monitor.html` | `/data-scientist/monitor` | **END_TO_END_VERIFIED** | Unchanged from the earlier phase, re-verified working |
| `evaluation-studio.html` | `/data-scientist/evaluation` | **END_TO_END_VERIFIED** | Real test/validation metrics + confusion matrix from a completed model's already-stored `metrics` JSON — no new backend endpoint. Real client-side JSON export |
| `model-comparison.html` | `/data-scientist/comparison` | **END_TO_END_VERIFIED** | Real side-by-side comparison of real, already-persisted completed experiments; sort/select/filter client-side, no new experiments run to populate it |
| `statistical-analysis.html` | `/data-scientist/statistics` | **END_TO_END_VERIFIED**, scope-limited | Real descriptive statistics (mean/std/min/max of real PR-AUC across seeds), grouped by architecture+benchmark. Explicitly does NOT implement significance testing/confidence intervals — `significance.py`/`effect_size.py` have real implementations but no backend endpoint wraps them yet (separate integration task, documented in `BLOCKERS_AND_DEPENDENCIES.md`) |
| `hyperparameter-optimization.html` | `/data-scientist/hyperparameters` | **END_TO_END_VERIFIED**, renamed scope | Renamed "Hyperparameter Configuration" to be honest about what it does: submits one real training run per click with a chosen config. No search/sweep engine exists (no Optuna/Hyperopt/grid search anywhere in this codebase, confirmed by inspection) — never claims to optimize |
| `architecture-visualization.html` | `/data-scientist/architecture` | **END_TO_END_VERIFIED**, read-only reference | Real supported architectures + real constructor hyperparameters from `src/scm_dataset/modeling/{graphsage,gat,gcn}.py`. No per-layer shape/param-count introspection shown — no such function exists in the research code |
| `explainability.html` | `/data-scientist/explainability` | **END_TO_END_VERIFIED** (as "genuinely unavailable", not blocked-looking) | No SHAP or any feature-importance code exists anywhere in `src/scm_dataset/modeling/` (confirmed by inspection — `representation_analysis.py`/`embedding_analysis.py` are a different, unrelated capability: embedding-geometry diagnostics, not feature importance). The page always shows this honestly rather than fabricating values |
| `model-registry.html` | `/data-scientist/registry` | **END_TO_END_VERIFIED** | Promote/rollback unchanged from the earlier phase, re-verified working. **"Publish embeddings to Quantum Engineer" is now real** — see below |

## Embedding publishing (Model Registry) — now real

Previously entirely unwired. Now: `EmbeddingPublicationService` (backend)
→ `embedding_adapter.py` (python-runtime), which composes 3 real,
unmodified `scm_dataset.modeling` functions (`gnn_training_adapter.build_config`
+ `pipeline.prepare` + `graph_embedding_reduction.load_frozen_encoder` +
`extract_supplier_embeddings` — the exact function every QGNN research
script already uses for this) to run the frozen trained encoder over the
real benchmark and write a real per-supplier, per-timestep embeddings
CSV next to the model's checkpoint.

**Verified live**: published embeddings for a real completed model →
real 7.1 MB CSV written to disk (300 suppliers × 89 timesteps × 16-dim),
confirmed by reading the file directly, not just the UI badge.

**What's still honestly not true end-to-end**: "discoverable by the
Quantum Engineer workspace" is not real yet, because that workspace has
no real pages at all (remains `NOT_STARTED, BLOCKED` entirely — see
`QUANTUM_ENGINEER_STATUS.md`). The artifact and its publication metadata
are real and persisted; a consumer page for it does not exist yet. This
is stated in the Model Registry page's own callout, not hidden.

## The real bug found and fixed while building Dataset Selection

Promoting a dataset generated with zero disruption events (e.g.
`base.yaml`) into a benchmark initially produced a benchmark missing
`scenario_split.csv`/`severity_split.csv` — `scripts/build_benchmark.py`'s
own `if events:` guard (which `benchmark_adapter.py` had faithfully
copied) skips writing those two files when there are no events, but
`modeling/data.py`'s `REQUIRED_SPLIT_FILES` unconditionally requires all
three. Training against such a benchmark failed with "missing required
split file(s)" — found via live end-to-end browser verification (the
only way this surfaces), not by reading code. Fixed by always calling
`scenario_split`/`severity_split` (both are well-defined for an empty
events list — every period simply has no active event, so it falls to
"train", a real, honest result, not fabricated) regardless of whether
events exist. Re-verified live: promote → train → completed, for real,
on a zero-event dataset.
