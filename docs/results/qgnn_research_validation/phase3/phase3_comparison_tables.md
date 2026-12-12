# Phase 3 — Comparison Tables

All values: mean (std) over 30 paired seeds (42-71). Full per-seed data:
`experiments/phase3_entanglement_ablation/phase3_per_seed_results.csv`.
Full statistics: `experiments/phase3_entanglement_ablation/phase3_statistical_tests.csv`.

## Table Q1 — PR-AUC and ROC-AUC (fixed threshold, raw probabilities)

| Encoder | Q1 (none) | Q2 (ring) | Q3 (strongly_entangling, amplitude) | Q4 (strongly_entangling, angle) | C1 (classical control) |
|---|---|---|---|---|---|
| **GraphSAGE** PR-AUC | 0.865 (0.084) | 0.851 (0.098) | 0.860 (0.076) | 0.825 (0.129) | 0.782 (0.092) |
| **GraphSAGE** ROC-AUC | 0.9898 | 0.9902 | 0.9906 | 0.9873 | 0.9862 |
| **GAT** PR-AUC | 0.881 (0.073) | 0.883 (0.071) | 0.889 (0.061) | 0.892 (0.064) | 0.826 (0.097) |
| **GAT** ROC-AUC | 0.9886 | 0.9874 | 0.9905 | 0.9886 | 0.9816 |
| **GCN** PR-AUC | 0.823 (0.105) | 0.836 (0.097) | 0.827 (0.097) | 0.785 (0.107) | 0.758 (0.099) |
| **GCN** ROC-AUC | 0.9808 | 0.9818 | 0.9806 | 0.9790 | 0.9769 |

## Table Q2 — Operating point at 90%-target validation-selected recall (test split)

Feasibility: **100% of seeds, all configurations, all encoders** (90/90 runs feasible).

| Encoder | Config | Precision@90%R | Recall (achieved) | FPR | F1 |
|---|---|---|---|---|---|
| GraphSAGE | Q1_none | 0.248 (0.077) | 0.9966 | 0.252 (0.127) | — |
| GraphSAGE | Q2_ring | 0.239 (0.066) | 0.9992 | 0.259 (0.122) | — |
| GraphSAGE | Q3_strongly_entangling | 0.237 (0.058) | 0.9992 | 0.254 (0.108) | — |
| GraphSAGE | Q4_angle_strongly_entangling | 0.163 (0.053) | 0.9986 | 0.406 (0.124) | — |
| GraphSAGE | C1_nonlinear_classical | 0.155 (0.053) | 1.0000 | 0.448 (0.193) | — |
| GAT | Q1_none | 0.318 (0.073) | 0.9799 | 0.166 (0.069) | — |
| GAT | Q2_ring | 0.306 (0.063) | 0.9802 | 0.170 (0.049) | — |
| GAT | Q3_strongly_entangling | 0.310 (0.084) | 0.9862 | 0.176 (0.069) | — |
| GAT | Q4_angle_strongly_entangling | 0.234 (0.122) | 0.9858 | 0.309 (0.167) | — |
| GAT | C1_nonlinear_classical | 0.239 (0.100) | 0.9876 | 0.306 (0.234) | — |
| GCN | Q1_none | 0.211 (0.065) | 0.9959 | 0.307 (0.141) | — |
| GCN | Q2_ring | 0.203 (0.064) | 0.9960 | 0.321 (0.141) | — |
| GCN | Q3_strongly_entangling | 0.213 (0.073) | 0.9955 | 0.307 (0.135) | — |
| GCN | Q4_angle_strongly_entangling | 0.151 (0.038) | 0.9985 | 0.431 (0.116) | — |
| GCN | C1_nonlinear_classical | 0.138 (0.053) | 0.9975 | 0.514 (0.206) | — |

## Table Q3 — Circuit complexity (amplitude encoding, measured via `qml.specs`)

| Config | n_qubits | n_layers | Trainable quantum params | Total gates | Two-qubit gates | Depth |
|---|---|---|---|---|---|---|
| Q1 (none) | 3 | 2 | 18 | 7 | **0** | 3 |
| Q2 (ring) | 3 | 2 | **6** | 13 | 6 | 9 |
| Q3 (strongly_entangling) | 3 | 2 | 18 | 13 | 6 | 9 |
| C1 (classical control) | — | — | 0 (796 classical params total) | n/a | n/a | n/a |

## Table Q4 — Statistical significance (precision@90%R, the primary operational metric; Holm-corrected over the 5-comparison x 3-encoder = 15-test family)

| Comparison | GraphSAGE p (Holm) | GAT p (Holm) | GCN p (Holm) | Direction (all 3 encoders) |
|---|---|---|---|---|
| Q2 (ring) vs. Q1 (none) | 1.000 | 1.000 | 1.000 | not significant |
| Q3 (strong, amplitude) vs. Q1 (none) | 1.000 | 1.000 | 1.000 | not significant |
| Q2 (ring) vs. Q3 (strong) | 1.000 | 1.000 | 1.000 | not significant |
| Q4 (angle) vs. Q3 (amplitude) | **0.0015** | **0.017** | **0.000** | Q4 lower, all 3 encoders |
| Q3 (amplitude quantum) vs. C1 (classical) | **0.0015** | **0.013** | **0.000** | Q3 higher, all 3 encoders |

(p-values are the permutation-test p, Holm-corrected; Wilcoxon and
paired-t Holm-corrected p's agree in direction and significance for
every row above — see the full CSV for all three.)

The same pattern (no significant entanglement effect; significant
encoding-type and quantum-vs-classical effects) holds across PR-AUC,
ROC-AUC, recall@90%R, and false-positive-rate@90%R — see
`phase3_statistical_tests.csv` for all 75 rows.
