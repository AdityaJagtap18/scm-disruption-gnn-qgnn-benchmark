# Phase 2 — Comparison Tables

Source: `experiments/phase2_fixed_recall_evaluation/phase2_per_seed_fixed_recall.csv`
(720 rows) and `phase2_statistical_tests.csv` (96 rows). All test-split,
n=30 seeds per cell, 100% feasible (no infeasible cells at either target).
Values are the **raw** (uncalibrated) fixed-recall evaluation — the
primary operational configuration; Platt-calibrated values are in the
per-seed CSV (`platt_*` columns) and discussed in `phase2_methodology.md`
2D.

## Table P1 — Target recall 80%

| Encoder | Arm | Precision | Recall | F1 | FPR | Threshold |
|---|---|---|---|---|---|---|
| GraphSAGE | classical_full | 82.18 ± 8.41% | 71.83 ± 14.91% | 76.05 ± 10.82% | 1.12 ± 0.56% | 0.896 ± 0.045 |
| GraphSAGE | matched_classical | 79.71 ± 8.85% | 70.73 ± 17.01% | 73.75 ± 10.81% | 1.37 ± 0.98% | 0.712 ± 0.176 |
| GraphSAGE | angle_quantum | 81.58 ± 15.17% | 65.74 ± 17.30% | 70.82 ± 12.37% | 1.36 ± 1.76% | 0.604 ± 0.109 |
| GraphSAGE | amplitude_quantum | 79.97 ± 11.12% | 80.96 ± 11.03% | 80.17 ± 10.15% | 1.53 ± 1.05% | 0.645 ± 0.109 |
| GAT | classical_full | 90.64 ± 4.01% | 72.59 ± 13.63% | 79.84 ± 8.33% | 0.56 ± 0.32% | 0.807 ± 0.146 |
| GAT | matched_classical | 87.28 ± 6.88% | 71.80 ± 11.91% | 78.14 ± 7.75% | 0.80 ± 0.64% | 0.682 ± 0.178 |
| GAT | angle_quantum | 90.99 ± 5.85% | 67.60 ± 19.13% | 75.48 ± 15.56% | 0.54 ± 0.43% | 0.591 ± 0.095 |
| GAT | amplitude_quantum | 89.28 ± 7.47% | 79.63 ± 15.87% | 83.22 ± 11.56% | 0.72 ± 0.60% | 0.618 ± 0.121 |
| GCN | classical_full | 79.82 ± 10.28% | 71.18 ± 15.57% | 74.34 ± 11.11% | 1.35 ± 0.85% | 0.880 ± 0.058 |
| GCN | matched_classical | 74.46 ± 10.12% | 71.16 ± 14.76% | 72.01 ± 10.65% | 1.82 ± 0.88% | 0.678 ± 0.170 |
| GCN | angle_quantum | 78.89 ± 11.08% | 62.53 ± 15.71% | 68.50 ± 11.71% | 1.30 ± 0.92% | 0.609 ± 0.119 |
| GCN | amplitude_quantum | 76.05 ± 11.59% | 75.83 ± 18.27% | 75.15 ± 14.43% | 1.71 ± 0.89% | 0.650 ± 0.112 |

**No statistically significant precision difference anywhere at 80%
target recall** (all Holm-corrected permutation p = 1.0 for precision,
every encoder, every comparison — see `phase2_statistical_tests.csv`
filtered to `metric=="test_precision" & target_recall==0.8`). Amplitude
and GraphSAGE/GAT do show significantly *higher recall and F1* at this
target (amplitude vs matched_classical: GraphSAGE +10.2pt recall, Holm
p=0.0046; +6.4pt F1, Holm p=0.0084; GAT +7.8pt recall, Holm p=0.0220) —
i.e. amplitude catches more disruptions at the same nominal 80% floor
without a corresponding precision penalty, but doesn't exceed classical's
precision outright at this operating point.

## Table P2 — Target recall 90%

| Encoder | Arm | Precision | Recall | F1 | FPR | Threshold |
|---|---|---|---|---|---|---|
| GraphSAGE | classical_full | 19.44 ± 5.11% | 100.0 ± 0.00% | 32.27 ± 6.80% | 31.97 ± 8.78% | 0.0010 ± 0.0023 |
| GraphSAGE | matched_classical | 18.15 ± 3.55% | 100.0 ± 0.00% | 30.57 ± 4.99% | 33.92 ± 7.63% | 0.1286 ± 0.1624 |
| GraphSAGE | angle_quantum | 16.28 ± 5.30% | 99.86 ± 0.45% | 27.67 ± 7.35% | 40.64 ± 12.39% | 0.3686 ± 0.1078 |
| GraphSAGE | amplitude_quantum | 23.72 ± 5.85% | 99.92 ± 0.38% | 37.98 ± 7.63% | 25.42 ± 10.77% | 0.2921 ± 0.1046 |
| GAT | classical_full | 30.51 ± 6.36% | 99.02 ± 1.62% | 46.26 ± 7.36% | 17.43 ± 6.15% | 0.0108 ± 0.0249 |
| GAT | matched_classical | 28.38 ± 6.05% | 99.10 ± 1.51% | 43.76 ± 7.13% | 19.27 ± 6.40% | 0.1409 ± 0.1637 |
| GAT | angle_quantum | 23.36 ± 12.19% | 98.58 ± 2.40% | 36.25 ± 14.39% | 30.95 ± 16.74% | 0.3820 ± 0.1269 |
| GAT | amplitude_quantum | 30.98 ± 8.44% | 98.62 ± 2.30% | 46.49 ± 9.44% | 17.59 ± 6.88% | 0.2931 ± 0.1027 |
| GCN | classical_full | 13.53 ± 3.47% | 100.0 ± 0.00% | 23.68 ± 5.30% | 49.39 ± 14.05% | 0.0001 ± 0.0002 |
| GCN | matched_classical | 13.32 ± 4.91% | 100.0 ± 0.00% | 23.22 ± 7.08% | 52.30 ± 17.22% | 0.1428 ± 0.1737 |
| GCN | angle_quantum | 15.14 ± 3.79% | 99.85 ± 0.58% | 26.12 ± 5.60% | 43.05 ± 11.62% | 0.3547 ± 0.1253 |
| GCN | amplitude_quantum | 21.26 ± 7.25% | 99.55 ± 1.05% | 34.47 ± 9.65% | 30.72 ± 13.46% | 0.3009 ± 0.0934 |

**Significant precision gains for amplitude_quantum at 90% target
recall**, Holm-corrected (`permutation_p_holm`):

| Encoder | Comparison | Mean Δ precision | Cohen's d | Holm p (permutation) | 95% bootstrap CI |
|---|---|---|---|---|---|
| GCN | amplitude vs matched_classical | **+7.94 pts** | 0.92 | **0.0046** | [4.90, 10.88] |
| GCN | amplitude vs classical_full | **+7.73 pts** | 1.14 | **0.0024** | [5.36, 10.06] |
| GraphSAGE | amplitude vs matched_classical | **+5.57 pts** | 0.84 | **0.0046** | [3.23, 7.93] |
| GraphSAGE | amplitude vs classical_full | +4.27 pts | 0.57 | 0.0980 (n.s.) | [1.62, 6.84] |
| GAT | amplitude vs matched_classical | +2.59 pts | 0.32 | 1.0 (n.s.) | [-0.27, 5.44] |
| GAT | amplitude vs classical_full | +0.47 pts | 0.06 | 1.0 (n.s.) | [-2.38, 3.40] |
| GAT | angle vs classical_full | **-7.15 pts** | -0.67 | **0.0231** | [-10.69, -3.22] |
| GAT | angle vs matched_classical | -5.02 pts | -0.47 | 0.3006 (n.s.) | [-8.55, -1.14] |

Every other precision comparison at 90% target recall (angle_quantum vs.
either classical arm for GraphSAGE/GCN) is **not** Holm-significant.

Amplitude also shows significantly better **recall**, **F1**, and
**false-positive rate** vs. matched_classical at 90% target recall for
GraphSAGE and GCN (e.g. GCN amplitude FPR -21.6pt vs. matched_classical,
d=-1.04, Holm p=0.0024) — a consistent, multi-metric operational
improvement for those two encoders, not an artifact of optimizing one
metric. GAT does not show this pattern, and angle_quantum is
significantly *worse* than classical_full on both precision and FPR for
GAT.

## Table P3 — Calibration (raw vs. Platt-calibrated, 90% target recall)

| Encoder | Arm | Raw ECE | Platt ECE | Raw Brier | Platt Brier |
|---|---|---|---|---|---|
| GraphSAGE | matched_classical | 13.07 ± 11.36% | 3.67 ± 0.92% | 6.84 ± 4.70% | 2.64 ± 0.43% |
| GraphSAGE | angle_quantum | 34.13 ± 8.73% | 3.08 ± 0.82% | 16.11 ± 6.47% | 2.52 ± 0.71% |
| GraphSAGE | amplitude_quantum | 27.80 ± 8.83% | 3.39 ± 1.02% | 11.76 ± 5.35% | 2.90 ± 0.48% |
| GAT | matched_classical | 10.19 ± 10.87% | 3.22 ± 0.96% | 5.00 ± 4.87% | 2.24 ± 0.70% |
| GAT | angle_quantum | 34.67 ± 10.10% | 2.15 ± 0.85% | 16.12 ± 7.40% | 1.88 ± 0.57% |
| GAT | amplitude_quantum | 27.58 ± 9.12% | 2.17 ± 0.62% | 10.72 ± 5.50% | 2.10 ± 0.70% |
| GCN | matched_classical | 16.31 ± 14.25% | 3.98 ± 0.92% | 8.54 ± 7.94% | 2.87 ± 0.49% |
| GCN | angle_quantum | 32.77 ± 9.70% | 2.77 ± 0.66% | 15.68 ± 6.82% | 2.66 ± 0.57% |
| GCN | amplitude_quantum | 28.30 ± 7.77% | 2.81 ± 0.66% | 12.10 ± 4.99% | 2.98 ± 0.46% |

(Identical to Phase 1's Table P3-equivalent, as expected — calibration
is computed from the same raw predictions, and Phase 2 just confirms the
invariance assertion held for every one of the 720 rows here too, not
only the 270 in Phase 1.)
