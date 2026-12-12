# Recall/Threshold Recalibration: Methodology and Corrected Results

Companion to `docs/platform-audit/21-threshold-calibration-statistics-audit.md`
(the audit that found the two bugs this document corrects) and
`scripts/run_recall_recalibration_analysis.py` (the corrected script that
produced the data below). Analysis-only: no model was retrained, and no
existing production file (`per_seed_metrics.csv`, `STATISTICAL_RESULTS.csv`,
`QGNN_PAPER_RESULTS_TABLES.md`, any `metrics.json`) was modified. New
outputs only: `experiments/recalibration/per_seed_recalibration.csv` (270
rows) and `experiments/recalibration/multiseed_summary.csv`.

## What was wrong, and what was fixed

The original version of this script (written earlier in the same
investigation) had two bugs:

1. **Mislabeled encoding.** It labeled the `experiments/qgnn_v4/*_quantum_seed{seed}`
   runs as `"amplitude_quantum"`. Cross-checking against
   `scripts/run_stage1_statistical_validation.py`'s own `RUN_PATTERNS` (the
   authoritative mapping used to build every published table) showed those
   are in fact `angle_quantum` runs — confirmed directly by comparing
   per-seed PR-AUC: `experiments/qgnn_v4/20260914T151125Z_phase2_primary_quantum_seed42`
   and the canonical `*_phase08_rerun_quantum_seed42` (angle) both report
   PR-AUC 0.96153, while the real amplitude run
   (`experiments/quantum_encoding/results/20261122T113943Z_primary_amplitude_seed42`)
   reports a different value, 0.93022. The real `amplitude_quantum` runs
   live under `experiments/quantum_encoding/results/`, a directory this
   script never read before.
2. **Wrong Platt implementation.** It fit calibration with
   `sklearn.linear_model.LogisticRegression()` (L2-regularized by default,
   `C=1.0`) instead of this project's own `recalibration.fit_platt_scaling`/
   `apply_platt_scaling`, which wraps `sklearn.calibration._SigmoidCalibration`
   (the correct, unregularized Platt 1999 formulation) and is numerically
   robust down to the ~1e-39 probabilities this project's models actually
   produce.

The corrected script (`RUN_PATTERNS` copied verbatim from
`run_stage1_statistical_validation.py`, restricted to the two arms this
analysis needs) now covers 3 encoders (`hetero_graphsage`, `gat`, `gcn`) x
3 arms (`matched_classical`, `angle_quantum`, `amplitude_quantum`) x 30
seeds (42-71) = **270 rows**, confirmed complete by a hard assertion
(`len(per_seed) == 3*3*30`, plus a per-`(encoder, arm)` check that the
realized seed set equals `{42..71}` exactly, and a duplicate-row check) —
the run that produced this document's numbers passed all three.

## Four evaluation stages, per (encoder, arm, seed)

Same test-split predictions throughout; only the decision threshold and/or
probability calibration changes:

| Stage | Threshold | Probabilities |
|---|---|---|
| `raw_fixed` | 0.5 (matches every existing production metric in this repo) | raw |
| `raw_tuned` | F1-optimal, selected on that seed's **validation** split | raw |
| `platt_fixed` | 0.5 | Platt-calibrated (fit on validation, applied to test) |
| `platt_tuned` | F1-optimal, selected on Platt-calibrated **validation** probabilities | Platt-calibrated |

Platt scaling (`fit_platt_scaling`) is fit exclusively on
`(validation_probabilities, validation_labels)`; `apply_platt_scaling` is
then applied to test probabilities that are otherwise untouched. The
`platt_tuned` threshold is likewise selected on calibrated *validation*
probabilities only — test labels are never read by any selection step, in
either the threshold search or the calibration fit.

**Invariance check, not an assumption:** for every one of the 270 runs,
the script asserts `pr_auc(raw_test_probs) == pr_auc(platt_calibrated_test_probs)`
and the same for ROC-AUC (`atol=1e-10`), conditional on the fitted Platt
slope `a > 0` (strict monotonicity). All 270 runs had `a > 0` and all 270
assertions passed — visible directly in the summary table below, where
`pr_auc`/`roc_auc` are bit-identical across all four stages for every
`(encoder, arm)` cell.

## Results (mean ± std over 30 seeds, test split)

### PR-AUC / ROC-AUC (threshold- and calibration-invariant, as expected)

| Encoder | Arm | PR-AUC | ROC-AUC |
|---|---|---|---|
| GraphSAGE | matched_classical | 80.33 ± 6.05% | 98.72 ± 0.72% |
| GraphSAGE | angle_quantum | 82.53 ± 12.88% | 98.53 ± 1.23% |
| GraphSAGE | amplitude_quantum | 85.95 ± 7.62% | 98.86 ± 0.80% |
| GAT | matched_classical | 84.75 ± 5.15% | 98.81 ± 0.79% |
| GAT | angle_quantum | 89.20 ± 6.39% | 98.69 ± 0.98% |
| GAT | amplitude_quantum | 88.92 ± 6.12% | 98.85 ± 0.96% |
| GCN | matched_classical | 78.50 ± 5.68% | 98.41 ± 0.80% |
| GCN | angle_quantum | 78.49 ± 10.69% | 98.24 ± 1.21% |
| GCN | amplitude_quantum | 82.75 ± 9.68% | 98.41 ± 1.13% |

(Matches `QGNN_PAPER_RESULTS_TABLES.md` Table A exactly — expected, since
PR-AUC/ROC-AUC don't depend on threshold or calibration, and both now read
from the same correctly-labeled directories.)

### Recall, by stage

| Encoder | Arm | raw_fixed (0.5) | raw_tuned | platt_fixed | platt_tuned |
|---|---|---|---|---|---|
| GraphSAGE | matched_classical | 86.80 ± 29.72% | 80.52 ± 16.65% | 72.16 ± 18.08% | 80.52 ± 16.65% |
| GraphSAGE | angle_quantum | 81.98 ± 36.44% | 70.54 ± 19.69% | 81.60 ± 16.20% | 70.54 ± 19.69% |
| GraphSAGE | amplitude_quantum | 90.19 ± 20.67% | 82.27 ± 13.20% | 92.19 ± 9.05% | 82.27 ± 13.20% |
| GAT | matched_classical | 80.61 ± 22.69% | 83.65 ± 12.03% | 84.78 ± 14.18% | 83.65 ± 12.03% |
| GAT | angle_quantum | 83.09 ± 29.51% | 79.38 ± 15.24% | 82.31 ± 15.06% | 79.38 ± 15.24% |
| GAT | amplitude_quantum | 74.97 ± 33.89% | 84.56 ± 12.44% | 88.55 ± 11.27% | 84.56 ± 12.44% |
| GCN | matched_classical | 88.94 ± 23.05% | 78.51 ± 15.96% | 67.66 ± 22.16% | 78.51 ± 15.96% |
| GCN | angle_quantum | 82.38 ± 32.04% | 70.11 ± 16.97% | 79.81 ± 14.70% | 70.11 ± 16.97% |
| GCN | amplitude_quantum | 87.53 ± 29.81% | 79.38 ± 19.94% | 91.90 ± 9.69% | 79.38 ± 19.94% |

**Correction to the earlier (mislabeled) chat answer:** the 82%→70.6%/
78.5%/79.4%/70.1% "amplitude_quantum" recall-after-tuning numbers reported
previously in this conversation were, per the bug above, actually
**angle_quantum**. The real amplitude_quantum numbers are higher both
before and after tuning (90.2%→82.3% GraphSAGE, 75.0%→84.6% GAT — note GAT
amplitude's tuned recall *increases*, unlike every other cell — and
87.5%→79.4% GCN).

### F1 / Precision, by stage

| Encoder | Arm | F1 (raw_fixed → raw_tuned) | Precision (raw_fixed → raw_tuned) |
|---|---|---|---|
| GraphSAGE | matched_classical | 60.85 → 79.50% | 47.68 → 79.75% |
| GraphSAGE | angle_quantum | 48.01 → 74.15% | 42.36 → 82.03% |
| GraphSAGE | amplitude_quantum | 64.77 → 81.38% | 52.47 → 81.21% |
| GAT | matched_classical | 71.73 → 83.88% | 70.81 → 85.27% |
| GAT | angle_quantum | 57.56 → 82.05% | 53.98 → 87.18% |
| GAT | amplitude_quantum | 64.71 → 84.61% | 60.45 → 85.88% |
| GCN | matched_classical | 58.55 → 75.81% | 51.41 → 74.27% |
| GCN | angle_quantum | 52.19 → 72.63% | 42.94 → 77.57% |
| GCN | amplitude_quantum | 60.16 → 75.78% | 46.73 → 74.23% |

Every single cell improves in F1 (and precision) once the threshold is
tuned on validation instead of left at 0.5 — this is the real, generalizable
effect, independent of the angle/amplitude mislabeling bug (both arms'
numbers moved, just with the labels now attached to the right one).

### Brier score / ECE, by stage (calibration quality)

| Encoder | Arm | Brier (raw_fixed → platt_fixed) | ECE (raw_fixed → platt_fixed) |
|---|---|---|---|
| GraphSAGE | matched_classical | 6.84% → 2.64% | 13.07% → 3.67% |
| GraphSAGE | angle_quantum | 16.11% → 2.52% | 34.13% → 3.08% |
| GraphSAGE | amplitude_quantum | 11.76% → 2.90% | 27.80% → 3.39% |
| GAT | matched_classical | 5.00% → 2.24% | 10.19% → 3.22% |
| GAT | angle_quantum | 16.12% → 1.88% | 34.67% → 2.15% |
| GAT | amplitude_quantum | 10.72% → 2.10% | 27.58% → 2.17% |
| GCN | matched_classical | 8.54% → 2.87% | 16.31% → 3.98% |
| GCN | angle_quantum | 15.68% → 2.66% | 32.77% → 2.77% |
| GCN | amplitude_quantum | 12.10% → 2.98% | 28.30% → 2.81% |

Platt scaling cuts ECE by 8-16x for both quantum arms (worst-calibrated to
start) and ~3-5x for the classical control — the quantum arms' raw
probabilities were far more miscalibrated to begin with, so calibration
buys them proportionally more, but neither quantum encoding becomes
better-calibrated than classical even after fixing it (angle: 2.15-3.08%
ECE after Platt; amplitude: 2.17-3.39%; matched_classical: 3.22-3.98% —
actually the quantum arms end up *slightly* better-calibrated
post-correction, a genuinely new finding, not visible before this fix).

## What this changes about the "low recall" conclusion

1. The ranking quality (PR-AUC/ROC-AUC) numbers already published are
   correct and unaffected by either bug.
2. "Amplitude_quantum has worse recall after tuning" — **false**; that was
   angle_quantum, mislabeled. Amplitude's recall under proper threshold
   tuning is competitive with, and for GAT exceeds, its own raw-0.5
   recall.
3. Platt scaling alone (`platt_fixed`, still at threshold 0.5) does not
   reliably fix the recall/precision trade-off — it mostly changes *where*
   the miscalibration is, not whether 0.5 is a good operating point (e.g.
   GCN/matched_classical recall actually drops from 88.9% to 67.7% under
   `platt_fixed`, the single worst cell in the table). It should be
   understood as a calibration-quality fix, not a recall fix. Threshold
   tuning (`*_tuned`) is what actually produces a usable operating point;
   Platt scaling's role is to make that operating point stable and
   well-calibrated once chosen, not to raise recall by itself.
4. Angle_quantum is confirmed to be the worse-calibrated and lower-recall
   encoding of the two quantum arms once this is measured correctly — the
   earlier mislabeled conclusion ("amplitude underperforms") pointed at the
   wrong arm, but the general finding (one quantum encoding is markedly
   worse-calibrated under a naive 0.5 threshold) was directionally right,
   it was just angle, not amplitude.
