# QGNN Research Validation: Publication-Ready Result Tables

Stage 6 deliverable. Clean, self-contained versions of Tables A-F for
direct use in a paper/thesis — each with its own caption, units, and
footnotes, independent of the narrative in
`QGNN_FINAL_RESEARCH_VALIDATION_REPORT.md`. Source data:
`QGNN_RESEARCH_RESULTS.csv` (long format) and the per-stage CSVs it
consolidates (see `QGNN_RESEARCH_REPRODUCIBILITY.md` for the full
provenance chain). All encoders trained on
`scm_v1_black_swan_seed43`; all quantum circuits simulated on
PennyLane's `default.qubit` device with the `backprop` gradient method.

---

**Table A. Predictive performance by encoder and training arm.**
Test-split PR-AUC, mean ± standard deviation, n=30 seeds (47-76 for
amplitude on GraphSAGE per Stage 1's namespace; see reproducibility doc
for exact seed lists per arm).

| Encoder | classical_full | matched_classical | angle_quantum | amplitude_quantum |
|---|---:|---:|---:|---:|
| GraphSAGE | 0.818 ± 0.057 | 0.803 ± 0.061 | 0.825 ± 0.129 | 0.860 ± 0.076 |
| GAT | 0.868 ± 0.043 | 0.847 ± 0.052 | 0.892 ± 0.064 | 0.889 ± 0.061 |
| GCN | 0.810 ± 0.060 | 0.785 ± 0.057 | 0.785 ± 0.107 | 0.827 ± 0.097 |

---

**Table B. Paired statistical comparisons (Holm-Bonferroni-corrected,
within-family).** Effect size is Cohen's d (paired). Family 1 =
{amplitude vs. matched_classical, amplitude vs. classical_full,
amplitude vs. angle} x 3 encoders (9 tests). Family 2 = {amplitude vs.
nonlinear3_h1, amplitude vs. nonlinear3_h2, angle vs. nonlinear6_h2} x
3 encoders (9 tests). p-values shown are the permutation-test p-value
after Holm correction within its own family.

| Encoder | Comparison | n | Cohen's d | Holm p | Significant? |
|---|---|---:|---:|---:|---|
| GraphSAGE | amplitude vs. matched_classical | 30 | 0.843 | 0.0016 | Yes |
| GraphSAGE | amplitude vs. classical_full | 30 | 0.643 | 0.0112 | Yes |
| GraphSAGE | amplitude vs. angle | 30 | 0.324 | 0.239 | No |
| GAT | amplitude vs. matched_classical | 30 | 0.874 | 0.0009 | Yes |
| GAT | amplitude vs. classical_full | 30 | 0.543 | 0.0345 | Yes |
| GAT | amplitude vs. angle | 30 | -0.055 | 0.774 | No |
| GCN | amplitude vs. matched_classical | 30 | 0.570 | 0.0234 | Yes |
| GCN | amplitude vs. classical_full | 30 | 0.234 | 0.425 | No |
| GCN | amplitude vs. angle | 30 | 0.448 | 0.0844 | No |
| GraphSAGE | amplitude vs. nonlinear3_h1 (791p) | 30 | 0.824 | 0.0009 | Yes |
| GraphSAGE | amplitude vs. nonlinear3_h2 (801p) | 30 | 0.881 | 0.0009 | Yes |
| GraphSAGE | angle vs. nonlinear6_h2 (813p) | 30 | 0.360 | 0.156 | No |
| GAT | amplitude vs. nonlinear3_h1 (791p) | 30 | 0.778 | 0.0009 | Yes |
| GAT | amplitude vs. nonlinear3_h2 (801p) | 30 | 0.845 | 0.0012 | Yes |
| GAT | angle vs. nonlinear6_h2 (813p) | 30 | 0.522 | 0.0304 | Yes |
| GCN | amplitude vs. nonlinear3_h1 (791p) | 30 | 0.635 | 0.0060 | Yes |
| GCN | amplitude vs. nonlinear3_h2 (801p) | 30 | 0.368 | 0.156 | No |
| GCN | angle vs. nonlinear6_h2 (813p) | 30 | -0.199 | 0.282 | No |

Quantum circuit parameter counts: amplitude_quantum = 796, angle_quantum
= 817, matched_classical = 781 (capacity floor, not parameter-matched).

---

**Table B2. Full statistical battery for Table B's Family 1 comparisons**
(amplitude_quantum vs. matched_classical / classical_full / angle_quantum,
x 3 encoders). PR-AUC, paired, n=30 seeds. p-values are raw (pre-Holm);
see Table B for the Holm-corrected permutation p used for the
significance call. Source: `STATISTICAL_RESULTS.csv`.

| Encoder | Comparison | Mean Δ PR-AUC | Cohen's d | t-stat (p) | Wilcoxon W (p) | Bootstrap 95% CI |
|---|---|---:|---:|---|---|---|
| GraphSAGE | amplitude vs. matched_classical | +0.0562 | 0.843 | 4.618 (7.3e-05) | 40.0 (1.6e-05) | [0.032, 0.079] |
| GraphSAGE | amplitude vs. classical_full | +0.0417 | 0.643 | 3.520 (0.0014) | 69.0 (4.2e-04) | [0.018, 0.063] |
| GraphSAGE | amplitude vs. angle | +0.0342 | 0.324 | 1.775 (0.0864) | 159.0 (0.1347) | [-0.002, 0.073] |
| GAT | amplitude vs. matched_classical | +0.0417 | 0.874 | 4.788 (4.6e-05) | 52.0 (7.1e-05) | [0.025, 0.058] |
| GAT | amplitude vs. classical_full | +0.0212 | 0.543 | 2.973 (0.0059) | 106.0 (0.0081) | [0.007, 0.035] |
| GAT | amplitude vs. angle | -0.0028 | -0.055 | -0.301 (0.7654) | 185.0 (0.3387) | [-0.020, 0.016] |
| GCN | amplitude vs. matched_classical | +0.0424 | 0.570 | 3.121 (0.0041) | 90.0 (0.0026) | [0.015, 0.068] |
| GCN | amplitude vs. classical_full | +0.0173 | 0.234 | 1.281 (0.2105) | 171.0 (0.2129) | [-0.010, 0.043] |
| GCN | amplitude vs. angle | +0.0426 | 0.448 | 2.452 (0.0205) | 130.0 (0.0345) | [0.008, 0.075] |

---

**Table C. Quantum representation quality** (n=30 seeds per cell).
Silhouette score measures class separability of the quantum expectation
values, bounded [-1, 1], comparable across qubit counts (unlike raw
centroid distance). Perturbation sensitivity is the mean change in
expectation values under an eps=0.01 input perturbation (lower =
more robust).

| Encoder | Arm | Silhouette (mean ± std) | Linear-probe ROC-AUC | Final-head ROC-AUC | Probe gap | Perturbation sensitivity |
|---|---|---|---:|---:|---:|---:|
| GraphSAGE | Angle | 0.611 ± 0.138 | 0.985 | 0.985 | 0.0008 | 0.00882 |
| GraphSAGE | Amplitude | 0.778 ± 0.037 | 0.986 | 0.989 | 0.0023 | 0.00583 |
| GAT | Angle | 0.661 ± 0.137 | 0.982 | 0.987 | 0.0046 | 0.00910 |
| GAT | Amplitude | 0.856 ± 0.042 | 0.971 | 0.989 | 0.0171 | 0.00512 |
| GCN | Angle | 0.617 ± 0.116 | 0.981 | 0.982 | 0.0013 | 0.00774 |
| GCN | Amplitude | 0.783 ± 0.028 | 0.979 | 0.984 | 0.0054 | 0.00634 |

---

**Table D. Circuit resources and transpilation cost.** Qiskit-transpiled
gate counts use `CouplingMap.from_line` (linear nearest-neighbor
connectivity). PR-AUC columns are the n=30 test-split means from the
same circuit configuration applied to each encoder's frozen embeddings.

| Configuration | Qubits | Transpiled 2-qubit gates | Transpiled depth | Transpiled total gates | PR-AUC GraphSAGE | PR-AUC GAT | PR-AUC GCN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Native angle | 6 | 38 | 47 | 98 | 0.825 | 0.892 | 0.785 |
| Native amplitude | 3 | 20 | 38 | 63 | 0.860 | 0.889 | 0.827 |
| Controlled amplitude @ 6 qubits | 6 | 217 | 392 | 501 | 0.851 | 0.882 | 0.820 |

---

**Table E. Execution-cost backend benchmarking** (qualitative; from the
separate, earlier "extended roadmap" Phases 13-15 and the Quantum
Encoding extension's device-matrix spot check — included for the
no-hardware-advantage context, not a Stage 5/6 original measurement).

| Comparison | Finding |
|---|---|
| `default.qubit`+backprop vs. `lightning.gpu` | GPU 1.6x-340x slower across tested circuit sizes |
| `lightning.gpu` vs. CUDA-Q | CUDA-Q ~4.4x worse (estimated) for a full training step; no adjoint gradient support |
| Cross-backend recommendation | `default.qubit`+backprop (CPU) fastest and most practical overall |
| `lightning.gpu`, amplitude encoding | Fails outright (norm/NaN error) |
| `lightning.gpu`, angle/basis encoding | Times out at 300s |

---

**Table F. Temporal generalization** (PR-AUC, n=5 seeds per cell — a
documented power limitation, not comparable in statistical confidence
to Tables A-D's n=30).

| Encoder | Arm | Primary split (5-seed) | Rolling1 (train 0-41) | Rolling2 (train 0-55) |
|---|---|---:|---:|---:|
| GraphSAGE | classical_full | 0.799 | 0.028 | 0.546 |
| GraphSAGE | matched_classical | 0.785 | 0.027 | 0.544 |
| GraphSAGE | angle_quantum | 0.826 | 0.041 | 0.521 |
| GraphSAGE | amplitude_quantum | 0.853 | 0.089 | 0.538 |
| GAT | classical_full | 0.883 | 0.023 | 0.541 |
| GAT | matched_classical | 0.874 | 0.024 | 0.546 |
| GAT | angle_quantum | 0.905 | 0.055 | 0.519 |
| GAT | amplitude_quantum | 0.906 | 0.041 | 0.507 |
| GCN | classical_full | 0.818 | 0.026 | 0.527 |
| GCN | matched_classical | 0.804 | 0.027 | 0.512 |
| GCN | angle_quantum | 0.808 | 0.044 | 0.518 |
| GCN | amplitude_quantum | 0.856 | 0.038 | 0.533 |

All 12 within-window amplitude-vs-matched-classical and
amplitude-vs-angle comparisons (2 windows x 3 encoders) are
non-significant after Holm correction (p >= 0.75); see
`TEMPORAL_GENERALIZATION_STATISTICAL_TESTS.csv` for the full battery
(permutation, Wilcoxon, t-test).
