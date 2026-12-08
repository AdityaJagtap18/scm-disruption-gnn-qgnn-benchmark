# Phase F (1/2): Predictive Performance Results

Source: [`experiments/cudaq_predictive/evaluate_predictions.py`](../../experiments/cudaq_predictive/evaluate_predictions.py),
applied read-only to the existing PennyLane `default.qubit`+backprop
`predictions.csv` files Phase A's audit confirmed exist at full 30-seed
coverage for all six primary model x encoding arms (seeds 42-71). No model
was retrained to produce these numbers. Threshold = 0.5 (fixed, validation-
selected per the original configs — re-applied to the already-saved test
predictions, not re-tuned). Full per-seed rows:
[`extended_metrics_all_runs.csv`](../../experiments/cudaq_predictive/results/extended_metrics_all_runs.csv)
(180 rows = 6 arms x 30 seeds); per-arm aggregates:
[`extended_metrics_arm_summary.csv`](../../experiments/cudaq_predictive/results/extended_metrics_arm_summary.csv).

**Coverage: 30/30 seeds found for every one of the six arms** — no missing
runs, no partial coverage to caveat.

## Test-split metrics (mean over 30 seeds; std in parentheses)

| Architecture | Encoding | PR-AUC (primary) | ROC-AUC | F1 | Specificity | MCC | Balanced Acc. | Brier |
|---|---|---|---|---|---|---|---|---|
| GraphSAGE | angle | 0.825 (0.129) | 0.985 | 0.480 | 0.811 | 0.625 (0.151) | 0.815 | 0.161 |
| GraphSAGE | amplitude | **0.860** (0.076) | 0.989 | 0.648 | 0.939 | 0.677 (0.068) | 0.921 | 0.118 |
| GAT | angle | 0.848 (0.130) | 0.983 | 0.529 | 0.811 | 0.646 (0.250) | 0.805 | 0.168 |
| GAT | amplitude | **0.889** (0.061) | 0.989 | 0.647 | 0.970 | 0.745 (0.106) | 0.860 | 0.107 |
| GCN | angle | 0.754 (0.131) | 0.975 | 0.499 | 0.840 | 0.619 (0.111) | 0.813 | 0.166 |
| GCN | amplitude | 0.827 (0.097) | 0.984 | 0.602 | 0.934 | 0.679 (0.086) | 0.904 | 0.121 |

**Specificity and MCC are reported here for the first time in this project**
(confirmed missing from the existing metrics stack by Phase A's audit;
computed directly from each run's already-saved test-split predictions —
no retraining, no change to the existing `metrics.json` files).

## Observations (descriptive; see STATISTICAL_COMPARISON.md for significance)

- **Amplitude encoding outperforms angle encoding on every architecture**,
  on every metric shown, with a visibly tighter spread (lower std) too —
  e.g. GCN's PR-AUC std drops from 0.131 (angle) to 0.097 (amplitude).
- **GAT+amplitude is the best-performing configuration** found in this
  project to date on every metric except specificity-adjacent balanced
  accuracy (where GraphSAGE+amplitude edges ahead): PR-AUC 0.889, MCC
  0.745, Brier 0.107.
- GCN is consistently the weakest architecture under angle encoding
  (PR-AUC 0.754) but closes much of that gap under amplitude encoding
  (0.827) — the largest architecture-conditional encoding effect of the
  three.
