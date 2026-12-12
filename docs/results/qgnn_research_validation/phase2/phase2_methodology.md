# Phase 2 — Fixed-Recall Operational Evaluation: Methodology

Companion to Phase 1 (`docs/platform-audit/21-threshold-calibration-statistics-audit.md`,
`docs/results/qgnn_research_validation/RECALL_RECALIBRATION_METHODOLOGY.md`).
Produced by `scripts/run_phase2_fixed_recall_evaluation.py`; tested by
`tests/test_phase2_fixed_recall.py` (8 tests, all passing). Read-only /
analysis-only: no model was retrained, and no existing production file,
Phase 1 deliverable, or `metrics.json` was modified. All outputs below are
new files under `experiments/phase2_fixed_recall_evaluation/` and
`docs/results/qgnn_research_validation/phase2/`.

## Research question

*At equivalent disruption-detection recall requirements (80% and 90%,
chosen independently per model on validation data), do quantum-enhanced
graph models (angle_quantum / amplitude_quantum) achieve better precision
than classical graph models (classical_full / matched_classical)?*

This is an operational framing: in a real deployment, the decision isn't
"which model has the best PR-AUC" but "given we must catch at least X% of
disruptions, which model gives the fewest false alarms while doing so."

## 2A — Dataset and implementation audit (completed before any code was written)

- All 3 encoders (`hetero_graphsage`/GraphSAGE, `gat`, `gcn`) x 4 arms
  (`classical_full`, `matched_classical`, `angle_quantum`,
  `amplitude_quantum`) x 30 seeds (42-71) = **360 combinations**, all
  resolved successfully against `run_stage1_statistical_validation.py`'s
  own `RUN_PATTERNS` (imported directly, not copy-pasted, so this script
  cannot silently drift from the authoritative, already-corrected
  mapping). Zero missing runs.
- `predictions.csv` schema (`supplier_id, time, risk_probability,
  actual_disruption, split, predicted_disruption`) confirmed identical
  across all 12 encoder-arm combinations sampled.
- Confirmed, not assumed: for a sampled seed, every arm's test split has
  the **exact same size and positive count** (3600 examples, 242
  positives at seed 42; identical again at seed 55) — the temporal split
  is derived from `(dataset, seed)`, not from the model arm, so pairing
  across arms is a real seed-level pairing, not a nominal one.
- No missing predictions or labels were found for any of the 30 seeds in
  any of the 12 combinations. Nothing in this phase was blocked or
  substituted.

## 2B — Fixed-recall threshold selection

For every `(encoder, arm, seed, target_recall)`, independently:

1. `select_fixed_recall_threshold(val_y, val_p, target_recall)` scans
   every distinct observed validation probability as a candidate
   threshold, keeps only candidates whose **validation** recall is `>=`
   the target, and returns the one with the highest validation
   **precision** among those. This is the exact "highest threshold
   compatible with the recall floor" selection the task specifies,
   computed exhaustively rather than approximated from
   `precision_recall_curve`'s coarser knot set.
2. **Deterministic tie-break:** when multiple candidate thresholds tie on
   maximum precision, the **largest** threshold is selected (the more
   conservative operating point — fewest false positives among
   equally-precise choices). Verified by
   `test_fixed_recall_threshold_tie_break_picks_largest_threshold`.
3. The selected threshold is applied to the **test** split's
   probabilities only; test labels are never read during selection. This
   is enforced structurally: `select_fixed_recall_threshold`'s signature
   is `(val_y, val_p, target_recall)` — it cannot accept a test array —
   and `test_fixed_recall_threshold_never_reads_test_labels` locks that
   signature so a future edit can't quietly add one.
4. If no validation threshold reaches the target recall (e.g., a
   validation split with zero positives, or a target recall exceeding
   what any threshold can achieve short of predicting everything
   positive), the result is marked `feasible=False` with a `reason`
   string — **never silently substituted** with a default threshold like
   0.5. Verified by `test_fixed_recall_threshold_infeasible_not_silently_substituted`.

**Result:** all 720 `(encoder, arm, seed, target_recall)` cells were
feasible on validation data — 100% feasibility at both 80% and 90% target
recall, for every encoder and every arm. No infeasible cases to report.

## 2C — Metrics

For every seed and target recall: selected validation threshold, achieved
validation recall, test recall/precision/F1/accuracy/specificity,
confusion-matrix counts (TP/FP/FN/TN), false positive rate, plus PR-AUC
and ROC-AUC (computed from the continuous probabilities, independent of
any threshold — included as a sanity cross-check against Phase 1, not as
a new measurement). All computed via
`scm_dataset.modeling.metrics.compute_classification_metrics`, unmodified.

PR-AUC/ROC-AUC per `(encoder, arm)` match `QGNN_PAPER_RESULTS_TABLES.md`
Table A and the Phase 1 methodology doc exactly, as expected (both are
threshold-independent and both now read from the same correctly-labeled
run directories).

## 2D — Calibration analysis

`fit_platt_scaling`/`apply_platt_scaling` (the project's own
implementation; the same functions whose correct usage Phase 1's audit
required) are fit exclusively on validation probabilities/labels and
applied to otherwise-untouched test probabilities, for every seed. Per
run: `raw_ece`, `platt_ece`, `raw_brier`, `platt_brier`,
`calibration_improvement_ece = raw_ece - platt_ece`, the raw-space
threshold, and the corresponding calibrated-space threshold (found by an
independent `select_fixed_recall_threshold` call on the calibrated
validation probabilities).

**Monotonicity is asserted, not assumed**, for every one of the 720 rows:
`platt_a > 0` (true for all 720 fits, confirmed in
`per_seed_recalibration.csv`'s `platt_monotonic` column) triggers an
`assert np.isclose(pr_auc(raw), pr_auc(platt), atol=1e-10)` and the same
for ROC-AUC — both held for every run, confirming raw and
Platt-calibrated probabilities always induce the identical PR-AUC/ROC-AUC
(as they must under a strictly monotonic transform). This is additionally
covered by two unit tests on synthetic data independent of this project's
real predictions: `test_platt_scaling_preserves_ranking_metrics` and
`test_fixed_recall_threshold_selection_identical_partition_raw_vs_platt_when_monotonic`
(the latter checks that the raw-space and calibrated-space fixed-recall
threshold searches select the *same partition* of examples, not merely
the same metric values).

**Per the task's requirement, raw and Platt-calibrated evaluations are
not counted as independent model configurations** — they are two views
of the same underlying model/seed/arm, reported side by side
(`raw_*`/`platt_*` column prefixes in `phase2_per_seed_fixed_recall.csv`)
rather than as additional rows in the 720-row table.

## 2E — Statistical comparison

Four predeclared comparisons, matching the task exactly:
`amplitude_quantum vs matched_classical`, `amplitude_quantum vs
classical_full`, `angle_quantum vs matched_classical`, `angle_quantum vs
classical_full` — each at both 80% and 90% target recall, for each of 3
encoders, on 4 outcome metrics (precision as primary; recall, F1, false
positive rate as secondary) = **96 predeclared tests**
(`phase2_statistical_tests.csv`, 96 rows, confirmed).

- All comparisons are **paired by seed**: `paired_arrays` only pairs a
  seed if the fixed-recall threshold was feasible on **both** arms for
  that seed (never applicable in this run, since all 720 cells were
  feasible — confirmed `n_valid_pairs == 30` for every one of the 96
  tests).
- Per comparison: paired t-test, Wilcoxon signed-rank, a 10,000-draw
  paired permutation test, Cohen's d (paired), and a 10,000-resample
  paired bootstrap 95% CI — all via
  `scm_dataset.modeling.significance`/`effect_size`/
  `qgnn_research_validation.statistics`, unmodified.
- **Multiple-comparison correction:** Holm-Bonferroni applied **per
  metric**, over that metric's own full predeclared family of 24 tests
  (4 comparisons x 3 encoders x 2 target recalls) — never mixed across
  metrics, and never mixed with Phase 1's own families. This mirrors the
  project's established "per test-type, full predeclared family" Holm
  convention (`run_stage1_statistical_validation.py`).
- Significance is read **only** from the Holm-corrected p-values, never
  inferred from overlapping/non-overlapping standard deviations (the
  task's explicit instruction) — the comparison tables below report Holm
  p and the bootstrap CI together for exactly this reason.

## 2F — Visualizations

Seven charts in `experiments/phase2_fixed_recall_evaluation/charts/`:
precision at 80%/90% target recall (01, 02), actual-vs-target recall
(03), false-positive-rate comparison (04), per-seed precision-difference
distributions for amplitude vs matched_classical (05), threshold
distributions across seeds (06), and the precision-recall operating-point
scatter (07).

## Known limitations

- The 90%-target-recall operating point pushes several arms (especially
  `classical_full`/`matched_classical` on GCN) to recall=100% with very
  low selected thresholds close to 0 — meaning the "fixed recall" search
  essentially degenerates to "predict almost everything positive" for
  those arms at that target, and precision there is a weak, noisy
  signal (precision std up to 0.09 on a mean of 0.13). This is visible
  directly in `raw_threshold` being near-zero for several `classical_full`
  cells at 90% target recall, and is reported honestly rather than
  smoothed over.
- 30 seeds gives adequate but not large power for a paired test with
  Cohen's d in the 0.3-0.5 range; several comparisons with a visually
  large mean difference are not Holm-significant (e.g. GAT amplitude vs
  matched_classical at 90% recall, d=0.32, Holm p=1.0) precisely because
  of this — reported as non-significant, not as a trend.
- This evaluation reuses the existing 30-seed, single-dataset
  (`scm_v1_black_swan_seed43`) benchmark; it is not a new, independently
  resampled dataset, so it inherits whatever dataset-level idiosyncrasies
  the earlier phases already documented (see
  `QGNN_RESEARCH_LIMITATIONS.md`).
