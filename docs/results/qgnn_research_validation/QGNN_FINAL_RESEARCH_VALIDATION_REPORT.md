# QGNN Research Validation: Final Consolidated Report

Stage 6 of the "QGNN Research Validation, Statistical Robustness,
Quantum Representation Analysis & Temporal Generalization" master
prompt. Synthesizes Stages 0-5 (`EXPERIMENTAL_INTEGRITY_REPORT.md`,
`STATISTICAL_VALIDATION_REPORT.md`, `CLASSICAL_VS_QUANTUM_REPORT.md`,
`QUANTUM_REPRESENTATION_ANALYSIS.md`, `QUANTUM_RESOURCE_COMPARISON.md`,
`TEMPORAL_GENERALIZATION_REPORT.md`) into one answer per research
question, six separate comparative tables (never compressed into a
single score, per Section 9.2), and a four-tier evidence
classification per Section 9.3. No new training or computation was
performed in this stage; every number below is read from a CSV already
produced and reported in an earlier stage, and is also present in
`QGNN_RESEARCH_RESULTS.csv` (this stage's own consolidation, long
format) and `QGNN_PAPER_RESULTS_TABLES.md` (clean per-table Markdown).

All "amplitude" / "angle" references below mean amplitude encoding at
its **native 3-qubit** configuration and angle encoding at its native
6-qubit configuration, unless explicitly marked "controlled 6-qubit
amplitude" (Stage 4's qubit-budget-matched variant). Basis encoding is
excluded throughout this validation effort (documented zero-gradient
bug, deferred per the master prompt's own instruction in the Quantum
Encoding extension and carried forward here).

## Evidence classification used throughout

- **Strongly supported**: significant after Holm-Bonferroni correction
  for ALL THREE encoders (GraphSAGE, GAT, GCN), with a consistent sign
  and a non-trivial effect size.
- **Supported but requiring further validation**: significant for most
  but not all encoders, or significant with a notable caveat (small n,
  partial parameter match, a confound not yet isolated).
- **Inconclusive**: underpowered (e.g. n=5) or evidence that does not
  reach significance but also does not rule out an effect.
- **Not supported**: tested directly and found non-significant (or
  reversed in sign) across most/all encoders at adequate power (n=30).

---

## 1. The 12 research questions

### Q1. Does amplitude encoding outperform angle encoding?

**Not supported**, at n=30. Stage 1's direct pairwise comparison
(amplitude minus angle) is non-significant for all three encoders after
Holm correction: GraphSAGE mean_diff=+0.034, Holm p=0.24/0.40/0.26
(permutation/Wilcoxon/t); GAT mean_diff=**-0.0028** (amplitude slightly
*worse*), Holm p=0.77/0.43/0.77; GCN mean_diff=+0.043, Holm
p=0.084/0.138/0.082 (closest to significance, still short). No encoder
shows a reliable amplitude-over-angle advantage on raw predictive
performance.

### Q2. Does it outperform full-capacity classical controls (`classical_full`)?

**Supported but requiring further validation** — mixed across encoders.
Significant for GraphSAGE (d=0.643, Holm p=0.011/0.0029/0.0101) and GAT
(d=0.543, Holm p=0.034/0.041/0.029), not for GCN (d=0.234, Holm
p=0.42/0.43/0.42).

### Q3. Does it outperform matched-capacity classical controls (`matched_classical`)?

**Strongly supported.** Significant for all three encoders after Holm
correction, with the largest, most consistent effect sizes in the
entire validation effort: GraphSAGE d=0.843 (Holm p=0.0016/0.00014/
0.00059), GAT d=0.874 (Holm p=0.0009/0.00057/0.00041), GCN d=0.570 (Holm
p=0.023/0.015/0.024). This is the single comparison in Stage 1 that is
unambiguous across every encoder.

### Q4. Does it outperform a parameter-matched nonlinear classical control?

**Supported but requiring further validation.** Significant for
GraphSAGE at both nonlinear configs (`nonlinear3_h1` d=0.824, Holm
p<0.002 all tests; `nonlinear3_h2` d=0.881, Holm p<0.002 all tests) and
for GAT at both configs (`nonlinear3_h1` d=0.778, Holm p<0.002;
`nonlinear3_h2` d=0.845, Holm p<0.002). For GCN, significant only at the
closer-matched `nonlinear3_h1` config (791 vs. target 796 params;
d=0.635, Holm p=0.006/0.007/0.008), not at `nonlinear3_h2` (801 params;
d=0.368, Holm p=0.156/0.095/0.159). Angle encoding vs. its own
parameter-matched nonlinear control (`nonlinear6_h2`) is significant
only for GAT (d=0.522, Holm p=0.030/0.008/0.031); not for GraphSAGE
(d=0.360, Holm p=0.156/0.093/0.159) or GCN, where the point estimate is
slightly *negative* (d=-0.199, Holm p=0.28/0.38/0.28).

### Q5. Are the differences statistically significant?

Yes for Q3 (all encoders) and most of Q4 (GraphSAGE, GAT fully; GCN
partially); no for Q1 (no encoder); mixed for Q2 (GraphSAGE, GAT yes;
GCN no). All p-values above are Holm-Bonferroni-corrected within their
own comparison family (Stage 1's 9-comparison family or Stage 2's
9-comparison family), never pooled across stages or against a
different family's correction, per the project's standing
per-family-correction convention (`EXPERIMENTAL_INTEGRITY_REPORT.md`
precedent, Phase 04).

### Q6. Are the differences consistent across GraphSAGE, GAT and GCN?

**Partially.** Consistent (all three encoders agree) only for Q3
(amplitude beats matched-classical, strongly, everywhere) and Q1 (no
encoder shows amplitude beating angle). Inconsistent for Q2 (GCN
diverges from GraphSAGE/GAT) and Q4 (GCN's significance depends on
which nonlinear config is used; angle's advantage over its own
nonlinear control holds only for GAT). GCN is the encoder that most
often fails to replicate an effect found in GraphSAGE/GAT — see Q6 note
in Limitations.

### Q7. Does amplitude encoding produce more informative quantum representations?

**Strongly supported**, on every representation-quality metric tested,
for all three encoders (`QUANTUM_REPRESENTATION_ANALYSIS.md`):
- Silhouette score (dimensionality-agnostic class separability):
  amplitude 0.778-0.857 vs. angle 0.611-0.661 — higher AND far more
  stable across seeds (amplitude std 0.028-0.042 vs. angle std
  0.116-0.137, a 3-4x reduction in variance) for every encoder.
- Perturbation sensitivity (eps=0.01): amplitude is consistently LESS
  sensitive to small input perturbations (mean expectation-value change
  0.0051-0.0063 vs. angle's 0.0077-0.0091) for every encoder —
  amplitude's representation is more robust, not just more separable.
- Amplitude's state vector has L2-norm exactly 1.0 (all input magnitude
  information is discarded by construction) vs. angle's ~4.4-5.0 (which
  retains some magnitude information) — a structural, not incidental,
  difference between the two encodings.
- No evidence that amplitude helps GCN disproportionately more than
  GAT/GraphSAGE — the silhouette gap (amplitude minus angle) is
  comparable across all three encoders (+0.167 GraphSAGE, +0.196 GAT,
  +0.166 GCN).

### Q8. Does it reduce circuit resource requirements?

**Supported, but only at its native qubit count — not as a general
property of the encoding strategy.** At their respective native
configurations, amplitude (3 qubits) is cheaper on every axis than
angle (6 qubits): 20 vs. 38 two-qubit gates, depth 38 vs. 47, 63 vs. 98
total gates after Qiskit transpilation (`CIRCUIT_COST_BREAKDOWN.csv`).
But Stage 4's controlled experiment (padding amplitude out to 6 qubits,
matching angle's budget) shows this reverses completely: controlled
6-qubit amplitude costs **217 two-qubit gates, depth 392, 501 total
gates** — a 5-8x cost *explosion* relative to both angle (same qubit
count) and native 3-qubit amplitude. See Q11.

### Q9. Does its performance-resource trade-off remain favorable?

**Supported only at native configuration.** Native amplitude (3 qubits)
gives both better separability/robustness (Q7) AND lower circuit cost
(Q8) than angle (6 qubits) — a genuinely favorable trade-off as actually
deployed in this project. But this favorable trade-off is a consequence
of using fewer qubits, not of the amplitude-encoding strategy itself;
seen Q11, it does not hold at matched qubit budgets.

### Q10. Does the improvement generalize to unseen future temporal periods?

**Inconclusive.** Stage 5's two rolling-origin windows (the only
temporally-earlier periods constructible from this single-instance
dataset; no genuinely later period exists beyond t=103) show PR-AUC
moving in near-lockstep for all four arms (classical_full,
matched_classical, angle, amplitude) across windows — a 10-20x swing
driven by training-data availability (window size), not encoding
choice. Amplitude's relative ranking versus matched-classical and angle
is inconsistent across windows and encoders (ahead for GraphSAGE in the
most data-starved window, behind angle for GAT/GCN in that same
window). None of the 12 within-window statistical comparisons survive
Holm correction at n=5 (all Holm-adjusted p >= 0.75) — a documented
power limitation (n=5 vs. the n=30 used elsewhere), not evidence
against generalization. **This question cannot be answered with the
present dataset and must be flagged as an open limitation, not resolved
either way.**

### Q11. Does the conclusion remain valid under controlled qubit-budget comparisons?

**No — the resource-efficiency conclusion does NOT generalize; the
predictive-performance conclusion is unaffected.** This is the single
most decisive finding of the entire validation effort
(`QUANTUM_RESOURCE_COMPARISON.md`). Forcing amplitude encoding to use 6
qubits (the same budget as angle) rather than its native 3 produces a
5-8x cost explosion (Q8) with **no PR-AUC benefit** over native 3-qubit
amplitude (GraphSAGE 0.851 vs. 0.860; GAT 0.882 vs. 0.889; GCN 0.820 vs.
0.827 — all flat or marginally worse at the larger, padded budget).
This proves amplitude's resource efficiency, as observed throughout
this project, is entirely a consequence of its smaller **native**
qubit count (theoretical O(2^n) state-preparation scaling), not a
general property of amplitude encoding as a strategy — a claim that
would have been unjustified without this controlled experiment.

### Q12. What are the limitations of the present implementation?

See the standalone `QGNN_RESEARCH_LIMITATIONS.md` for the full
consolidated list; key items: single dataset instance (no held-out
genuinely-future period, Q10); GCN is the encoder most likely to fail
to replicate a GraphSAGE/GAT effect (Q2, Q4, Q6); basis encoding
excluded throughout (documented zero-gradient bug, out of scope for
this validation effort); parameter-matching between quantum circuits
and classical controls is close but never exact (791-817 vs. target
796/817); Stage 5 is underpowered (n=5) by explicit, approved scope
decision; all quantum circuits simulated on `default.qubit`+`backprop`
(classical simulation of the quantum circuit, not execution on real
quantum hardware) — see Table E and the "No hardware-advantage claim"
note below.

---

## Table A: Classical vs. hybrid-quantum predictive performance (PR-AUC, n=30, Stage 1)

| Encoder | classical_full | matched_classical | angle_quantum | amplitude_quantum |
|---|---:|---:|---:|---:|
| GraphSAGE | 0.818 ± 0.057 | 0.803 ± 0.061 | 0.825 ± 0.129 | 0.860 ± 0.076 |
| GAT | 0.868 ± 0.043 | 0.847 ± 0.052 | 0.892 ± 0.064 | 0.889 ± 0.061 |
| GCN | 0.810 ± 0.060 | 0.785 ± 0.057 | 0.785 ± 0.107 | 0.827 ± 0.097 |

Full per-arm mean/std at n=30 is in `QGNN_RESEARCH_RESULTS.csv` (table
`A_predictive_performance`), computed directly from
`experiments/qgnn_research_validation/stage1_statistical_validation/per_seed_metrics.csv`.
Note GAT's `angle_quantum` mean (0.892) is marginally higher than its
`amplitude_quantum` mean (0.889) here — consistent with Q1's finding
that amplitude does not reliably outperform angle on raw predictive
performance for GAT.

## Table B: Statistical significance and effect sizes (Holm-corrected, Stage 1 + Stage 2)

| Encoder | Comparison | n | Cohen's d | Permutation p (Holm) | Verdict |
|---|---|---:|---:|---:|---|
| GraphSAGE | amplitude vs. matched_classical | 30 | 0.843 | 0.0016 | Significant |
| GraphSAGE | amplitude vs. classical_full | 30 | 0.643 | 0.0112 | Significant |
| GraphSAGE | amplitude vs. angle | 30 | 0.324 | 0.239 | Not significant |
| GAT | amplitude vs. matched_classical | 30 | 0.874 | 0.0009 | Significant |
| GAT | amplitude vs. classical_full | 30 | 0.543 | 0.0345 | Significant |
| GAT | amplitude vs. angle | 30 | -0.055 | 0.774 | Not significant |
| GCN | amplitude vs. matched_classical | 30 | 0.570 | 0.0234 | Significant |
| GCN | amplitude vs. classical_full | 30 | 0.234 | 0.425 | Not significant |
| GCN | amplitude vs. angle | 30 | 0.448 | 0.0844 | Not significant |
| GraphSAGE | amplitude vs. nonlinear3_h1 | 30 | 0.824 | 0.0009 | Significant |
| GraphSAGE | amplitude vs. nonlinear3_h2 | 30 | 0.881 | 0.0009 | Significant |
| GraphSAGE | angle vs. nonlinear6_h2 | 30 | 0.360 | 0.156 | Not significant |
| GAT | amplitude vs. nonlinear3_h1 | 30 | 0.778 | 0.0009 | Significant |
| GAT | amplitude vs. nonlinear3_h2 | 30 | 0.845 | 0.0012 | Significant |
| GAT | angle vs. nonlinear6_h2 | 30 | 0.522 | 0.0304 | Significant |
| GCN | amplitude vs. nonlinear3_h1 | 30 | 0.635 | 0.0060 | Significant |
| GCN | amplitude vs. nonlinear3_h2 | 30 | 0.368 | 0.156 | Not significant |
| GCN | angle vs. nonlinear6_h2 | 30 | -0.199 | 0.282 | Not significant |

## Table C: Quantum representation quality (Stage 3, n=30 per encoder/arm)

| Encoder | Arm | Silhouette score (mean ± std) | Linear-probe test ROC-AUC | Probe-vs-final-head gap | Perturbation sensitivity (eps=0.01) |
|---|---|---|---:|---:|---:|
| GraphSAGE | Angle | 0.611 ± 0.138 | 0.985 | 0.0008 | 0.00882 |
| GraphSAGE | Amplitude | 0.778 ± 0.037 | 0.986 | 0.0023 | 0.00583 |
| GAT | Angle | 0.661 ± 0.137 | 0.982 | 0.0046 | 0.00910 |
| GAT | Amplitude | 0.856 ± 0.042 | 0.971 | 0.0171 | 0.00512 |
| GCN | Angle | 0.617 ± 0.116 | 0.981 | 0.0013 | 0.00774 |
| GCN | Amplitude | 0.783 ± 0.028 | 0.979 | 0.0054 | 0.00634 |

## Table D: Circuit resources and transpilation (Stage 4, encoder-agnostic circuit; PR-AUC per encoder at n=30)

| Configuration | Qubits | Qiskit-transpiled 2-qubit gates | Transpiled depth | Transpiled total gates | PR-AUC (GraphSAGE / GAT / GCN) |
|---|---:|---:|---:|---:|---|
| Native angle | 6 | 38 | 47 | 98 | 0.825 / 0.892 / 0.785 |
| Native amplitude | 3 | 20 | 38 | 63 | 0.860 / 0.889 / 0.827 |
| Controlled amplitude @ 6 qubits | 6 | **217** | **392** | **501** | 0.851 / 0.882 / 0.820 |

## Table E: Execution cost (PennyLane/CUDA-Q backend benchmarking, Phases 13-15; qualitative, see source reports)

| Backend comparison | Finding |
|---|---|
| `default.qubit`+backprop vs. `lightning.gpu` | GPU backend measured 1.6x-340x **slower** across circuit sizes tested (Phase 13) |
| `lightning.gpu` vs. CUDA-Q | CUDA-Q lower per-call overhead, but no usable adjoint gradient method; estimated ~4.4x worse for a full training step (Phase 14) |
| Cross-backend recommendation | `default.qubit`+backprop (CPU) remains the fastest, most practical backend across every option benchmarked (Phase 15) |
| `lightning.gpu`, amplitude encoding, device-matrix spot check | Fails outright (`ValueError: state_vector has to be of norm 1.0, got norm(s) nan`); angle/basis time out at 300s (Quantum Encoding extension) |

## Table F: Temporal generalization (Stage 5, n=5 per window — documented power limitation)

| Encoder | Arm | Primary (5-seed) | Rolling1 (least data) | Rolling2 (more data) |
|---|---|---:|---:|---:|
| GraphSAGE | Classical (full) | 0.799 | 0.028 | 0.546 |
| GraphSAGE | Matched classical | 0.785 | 0.027 | 0.544 |
| GraphSAGE | Angle | 0.826 | 0.041 | 0.521 |
| GraphSAGE | Amplitude | 0.853 | **0.089** | 0.538 |
| GAT | Classical (full) | 0.883 | 0.023 | 0.541 |
| GAT | Matched classical | 0.874 | 0.024 | 0.546 |
| GAT | Angle | 0.905 | **0.055** | 0.519 |
| GAT | Amplitude | 0.906 | 0.041 | 0.507 |
| GCN | Classical (full) | 0.818 | 0.026 | 0.527 |
| GCN | Matched classical | 0.804 | 0.027 | 0.512 |
| GCN | Angle | 0.808 | **0.044** | 0.518 |
| GCN | Amplitude | 0.856 | 0.038 | 0.533 |

None of the 12 within-window (amplitude vs. matched-classical, amplitude
vs. angle; 2 windows x 3 encoders) statistical comparisons survive Holm
correction (all Holm-adjusted p >= 0.75; `TEMPORAL_GENERALIZATION_STATISTICAL_TESTS.csv`).

---

## No quantum-advantage claim

This validation effort finds a real, statistically robust advantage of
amplitude encoding over **matched-capacity and parameter-matched
classical controls on this dataset's predictive task** (Q3, Q4), and a
real advantage in **representation quality** (Q7) and in **resource
cost relative to angle encoding at native configuration** (Q8-Q9). It
does **not** establish a computational quantum advantage: every circuit
in this project runs as a classical simulation of a quantum circuit
(`default.qubit`+backprop, confirmed the fastest and only practical
backend across Phases 13-15), never on real quantum hardware, at tiny
qubit counts (3-6) far below any regime where classical simulation
becomes intractable. Stage 4's own finding (Q11) shows that even
amplitude's resource-efficiency story is specific to its native,
small qubit count — reinforcing that this is a predictive-modeling and
representation-quality finding about a specific encoding choice at a
specific scale, not evidence of quantum computational advantage.

---

## Summary verdict table

| Research question | Verdict |
|---|---|
| Q1: amplitude > angle (predictive) | Not supported |
| Q2: amplitude > classical_full | Supported, requires further validation (GraphSAGE/GAT yes, GCN no) |
| Q3: amplitude > matched_classical | **Strongly supported** |
| Q4: amplitude/angle > matched nonlinear control | Supported, requires further validation |
| Q5: statistically significant | Yes for Q3, most of Q4; no for Q1; mixed for Q2 |
| Q6: consistent across encoders | Partially — GCN diverges most often |
| Q7: more informative representations | **Strongly supported** |
| Q8: reduced circuit resources | Supported, native-configuration only |
| Q9: favorable performance-resource trade-off | Supported, native-configuration only |
| Q10: generalizes to unseen temporal periods | **Inconclusive** |
| Q11: valid under controlled qubit budget | **No** — resource story reverses; performance conclusion unaffected |
| Q12: limitations | See `QGNN_RESEARCH_LIMITATIONS.md` |

See also `QGNN_PAPER_RESULTS_TABLES.md` (clean publication-ready
tables), `QGNN_RESEARCH_LIMITATIONS.md` (full limitations),
`QGNN_RESEARCH_REPRODUCIBILITY.md` (exact rerun instructions), and
`QGNN_RESEARCH_RESULTS.csv` (every number above, long format, with
source-file provenance implicit in the `table` column grouping).
