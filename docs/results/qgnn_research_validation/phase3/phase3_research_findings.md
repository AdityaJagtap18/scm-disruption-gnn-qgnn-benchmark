# Phase 3 — Research Findings: Quantum Entanglement Contribution & Ablation Study

All numbers below are grounded directly in
`experiments/phase3_entanglement_ablation/phase3_statistical_tests.csv`
and `phase3_per_seed_results.csv` (3 encoders x 5 configs x 30 seeds =
450 rows, 0 missing). See
[phase3_comparison_tables.md](phase3_comparison_tables.md) for the full
tables and [phase3_methodology.md](phase3_methodology.md) for the
experimental design and limitations.

## RQ1 — Does adding entanglement to an otherwise-identical amplitude-encoded circuit improve predictive or operational performance?

**No, not detectably.** The cleanest, parameter-matched comparison —
Q3 (amplitude, strongly_entangling, 18 params) vs. Q1 (amplitude, none,
18 params) — shows no statistically significant difference in PR-AUC,
ROC-AUC, precision@90%R, recall@90%R, or FPR@90%R, in any of the three
encoders (Holm-corrected p = 1.000 throughout; |Cohen's d| <= 0.29,
i.e. small-to-negligible). The raw mean differences are tiny and
inconsistent in sign across encoders (e.g. PR-AUC: GraphSAGE -0.0055,
GAT +0.0083, GCN +0.0043) — consistent with noise, not a real effect.

## RQ2 — Does entanglement *topology* (ring vs. strongly-entangling) matter, among circuits that do entangle?

**No.** Q2 (ring) vs. Q3 (strongly_entangling) is not significant for
any metric in any encoder (Holm p = 1.000 throughout). This comparison
is also the one most affected by the parameter-count confound (Q2 has
6 trainable quantum params vs. Q3's 18 — see Limitation 1 in the
methodology doc), so a null result here is the conservative outcome:
even a 3x reduction in parameters alongside a topology change produced
no detectable difference.

## RQ3 — Does adding entanglement help when parameter count is NOT matched (Q2 ring, 6 params vs. Q1 none, 18 params)?

**No** — also not significant (Holm p = 1.000, all encoders, all
metrics). Notably Q2 has *fewer* parameters than Q1 and performs
statistically indistinguishably from it; this strengthens, rather than
weakens, the RQ1 conclusion.

## RQ4 — Does the quantum data *encoding* (angle vs. amplitude) matter, holding entanglement strategy fixed (strongly_entangling)?

**Yes, and this is the clearest significant effect in the whole
ablation.** Q4 (angle) underperforms Q3 (amplitude) on precision@90%R
in all three encoders (Holm p = 0.0015 GraphSAGE, 0.017 GAT, <0.001
GCN; Cohen's d -0.63 to -0.99 — medium-to-large effects), and
correspondingly has a much higher false-positive-rate at the same
90%-recall operating point (Holm p < 0.002 in all three encoders,
d = 0.83-0.94). PR-AUC/ROC-AUC differences point the same direction
but only reach significance for GraphSAGE after Holm correction.
**This means the choice of data encoding, not entanglement, is the
circuit design decision that actually changes measured performance
here.**

## RQ5 — Does the quantum circuit (Q3, amplitude + strongly_entangling) outperform a parameter-matched classical nonlinear control (C1)?

**Yes, consistently.** Q3 beats C1 on precision@90%R in all three
encoders (Holm p = 0.0015 GraphSAGE, 0.013 GAT, 0.0015 GCN; d = 0.66-1.16,
medium-to-large) and on FPR@90%R (Holm p <= 0.056, same direction, large
effect sizes). PR-AUC/ROC-AUC differences are significant for
GraphSAGE and GAT, and for GCN's PR-AUC specifically (Holm p = 0.016),
with ROC-AUC not reaching significance for GCN after correction. This
reproduces, independently, the finding Phase 1/2 already reported for
this same pairing.

## RQ6 — Given RQ1-RQ3 (no entanglement effect) and RQ5 (a real Q3-vs-C1 effect), what is actually driving the quantum arm's advantage over the classical control?

**Not entanglement.** Since Q1 (zero ansatz entanglement) performs
statistically indistinguishably from Q3 (strongly_entangling) on every
metric, whatever separates the amplitude-quantum arm from the
classical control (RQ5) cannot be attributed to entanglement — Q1
itself, which has no entangling gate in its ansatz, *also* beats C1 by
a similar margin (not formally tested here as a predeclared
comparison, but visible directly in Table Q1/Q2: Q1's precision@90%R
is 0.248/0.318/0.211 across GraphSAGE/GAT/GCN vs. C1's 0.155/0.239/0.138
— the same direction and similar magnitude as Q3 vs. C1). The
candidate explanations this phase's data supports are the amplitude
*encoding* itself (which Limitation 2 in the methodology doc shows can
already be entangled/non-separable as a feature representation,
independent of any ansatz) and/or the quantum circuit's nonlinear
transformation of that encoding — not the entangling gates specifically.
This phase cannot further decompose "encoding representation" from
"circuit nonlinearity" with the configurations run; that is a natural
next investigation but is explicitly out of scope ("do not proceed to
a new research phase after Phase 3").

## RQ7 — Does circuit complexity (depth, two-qubit gate count) track with any performance difference?

**No relationship is visible, consistent with RQ1-RQ3.** Q1 (depth 3,
0 two-qubit gates) and Q3 (depth 9, 6 two-qubit gates) are
statistically indistinguishable on every predictive and operational
metric despite a 3x depth difference and a 0-to-6 two-qubit-gate
difference. Measured circuit execution time per call is also
effectively identical (Q1: 2.07ms, Q2: 2.03ms, Q3: 2.53ms) — none of
these circuits is meaningfully more expensive to simulate than the
others at this qubit count (3 qubits).

## Overall conclusion

This phase finds **no statistically significant evidence that
entanglement contributes independently to predictive or operational
performance**, at the one qubit count (3) and depth (2 layers) tested,
across three graph encoder architectures and 30 paired seeds each. The
quantum arm's previously-reported advantage over the parameter-matched
classical control (RQ5, consistent with Phase 1/2) persists even in
the zero-entanglement configuration (RQ6), so it cannot be attributed
to entanglement; it is more likely attributable to the quantum data
encoding and/or the circuit's nonlinear transformation. The one clearly
significant circuit-design effect found is the *encoding type*
(amplitude vs. angle, RQ4), not entanglement. Per the task's explicit
standard — "a rigorous negative result is preferable to an unsupported
claim of quantum superiority" — this phase reports the negative result
on entanglement directly rather than reframing it as inconclusive or
searching further configurations to manufacture significance.

## Reproducibility

All 180 new training runs (3 encoders x 2 entanglement strategies x 30
seeds) and all reused run directories (Q3/Q4/C1) are listed with their
exact paths in `phase3_per_seed_results.csv`'s `run_dir` column. The
new ablation code lives in
`src/scm_dataset/modeling/quantum_encoding/ablation.py`, tested in
`tests/test_phase3_entanglement_ablation.py` (13 tests, all passing).
