# Phase 3 Methodology — Oversmoothing Mitigation

## Scope of this document

Covers Phase 3A (baseline reproduction) and Phase 3B, Technique A (Residual
connections) only. PairNorm, GraphNorm/BatchNorm, Jumping Knowledge, and
DropEdge are not yet implemented — see `LIMITATIONS.md`.

## Dataset and split

Real benchmark `scm_v1_black_swan_seed43` (`data/benchmark/`), loaded via
the existing, unmodified `modeling.pipeline.prepare()`. Temporal split
(`split.strategy = "temporal"`, the project default), train/validation
carved from the pre-existing `splits/temporal_split.csv` the benchmark
ships with — not re-derived or altered in any way.

## Architectures compared

- `hetero_graphsage` (`modeling/graphsage.py`) — unchanged baseline.
- `hetero_graphsage_residual` (`modeling/graphsage_variants.py`) — new,
  additive `model_registry` entry; `hetero_graphsage` dispatches to the
  exact same class and checkpoint path as before Phase 3.

## Depths evaluated

L = 2 (current production default), 3, 4, 6 — chosen because Phase 2's
untrained sweep showed GraphSAGE's collapse onset between L=2 and L=4.

## Fixed, identical across all 8 (architecture × depth) configs in this run

- Dataset, benchmark version, temporal split, feature schema (`feature_mode="full"`).
- `hidden_dim = 32` (reduced from the production default of 128 for
  faster iteration during this phase; **not** the production value — flagged
  explicitly, see `LIMITATIONS.md`).
- `dropout = 0.20`, optimizer = Adam, `learning_rate` and `weight_decay`
  at `TrainingConfig` defaults.
- Seed = 42 (single seed — this is a pilot, not the multi-seed study;
  see `LIMITATIONS.md`).
- Evaluation: the existing, unmodified `modeling.evaluate.evaluate_experiment`
  (same threshold-selection policy, same metric computations).
- `prepare()` was called **once** and reused across every architecture/depth
  combination (feature frames and the fitted `FeaturePreprocessor` do not
  depend on model architecture or depth) — a deliberate implementation
  optimization, not a methodological difference from calling it per-config.

## Deliberate deviation from production training config

- `epochs = 15`, `early_stopping_patience = 5` (production default:
  `epochs=100`, `patience=10`). Chosen for turnaround time in this
  environment. One config (`hetero_graphsage`, L=4) hit early stopping at
  epoch 7; all others used the full 15-epoch budget without converging
  (validation loss was still rising in several configs — see
  `EXPERIMENT_RESULTS.md`). **This means none of these numbers should be
  read as this architecture's best achievable performance** — only as a
  same-budget, paired comparison between baseline and residual.

## Model selection discipline

Best checkpoint selected by validation PR-AUC only (`train.py`'s existing,
unmodified early-stopping logic) — test-split results were never consulted
during model selection, consistent with the task's explicit requirement.

## A real bug found and fixed during this phase

The diagnostics module's `layerwise_encode` (Phase 2) reimplemented each
encoder's per-layer loop externally instead of calling the model's own
`encode()`. This silently ignored `HeteroGraphSAGEResidual`'s residual add,
making its reported per-layer embeddings identical to the baseline's —
caught by comparing the first pilot run's `untrained_final_effective_rank`
column (baseline and residual were byte-identical at every depth, which
is only possible if the residual path was never exercised). Fixed by
adding an optional, additive `on_layer` callback to every encoder's
`encode()` (`graphsage.py`, `gat.py`, `gcn.py`, `graphsage_variants.py`) and
rewriting `layerwise_encode` to use it. Confirmed backward-compatible
(549 passed, 2 skipped in the full suite, zero regressions) and confirmed
fixed with a dedicated regression test
(`test_layerwise_encode_reflects_residual_variant_not_baseline_loop`).
**The predictive-performance numbers (PR-AUC/ROC-AUC/F1) were never
affected by this bug** — they come from the model's real `forward()` via
`evaluate_experiment`, not from `layerwise_encode`. Only embedding-
collapse diagnostics needed correcting; the pilot was re-run after the
fix and all numbers in `EXPERIMENT_RESULTS.md` are from that corrected run.
