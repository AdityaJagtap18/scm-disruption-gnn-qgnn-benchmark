# Phase F (2/2): Statistical Comparison

Source: [`experiments/cudaq_predictive/statistical_analysis.py`](../../experiments/cudaq_predictive/statistical_analysis.py).
Reuses the project's existing, unmodified statistical stack
(`src/scm_dataset/modeling/significance.py`, `effect_size.py` — paired
t-test, Wilcoxon signed-rank, Holm-Bonferroni correction, Cohen's
d/Hedges' g, percentile bootstrap CI) — the same functions
`experiments/significance/phase04_significance_tests.csv` and
`experiments/effect_sizes/phase05_effect_sizes.csv` already use, applied
here to a **new** set of comparisons at **n=30** throughout (those existing
files are untouched). Primary metric: PR-AUC, paired by seed. Full table:
[`statistical_comparison.csv`](../../experiments/cudaq_predictive/results/statistical_comparison.csv).

**No CUDA-Q arm is included** — Phase C's measured feasibility pilot
concluded CUDA-Q cannot be trained at practical cost (see
`PREDICTIVE_EXPERIMENT_PROTOCOL.md` Section 7), so there is no CUDA-Q
`predictions.csv` to compare against. Every comparison below is **within**
the PennyLane `default.qubit`+backprop results, two families, each
independently Holm-corrected:

## Family 1: encoding effect (amplitude vs. angle, within architecture) — 3 comparisons

| Comparison | n | Mean (angle) | Mean (amplitude) | Raw p (t-test) | Holm-adjusted p | Effect size (Cohen's d) |
|---|---|---|---|---|---|---|
| GraphSAGE | 30 | 0.825 | 0.860 | 0.086 | 0.162 | 0.324 |
| GAT | 30 | 0.848 | 0.889 | 0.081 | 0.162 | 0.330 |
| **GCN** | 30 | 0.754 | 0.827 | **0.007** | **0.022** | 0.528 |

Only the GCN encoding effect survives Holm correction at alpha=0.05.
GraphSAGE and GAT show the same direction and a similar effect-size
magnitude (~0.32-0.33, "small-to-medium") but do not clear the corrected
threshold at n=30 — descriptively real (visible in every mean, every seed
range), not yet distinguishable from noise at this sample size for those
two architectures specifically.

## Family 2: architecture effect (within encoding) — 6 comparisons

| Comparison | n | Mean (A) | Mean (B) | Raw p (t-test) | Holm-adjusted p | Effect size |
|---|---|---|---|---|---|---|
| angle: GAT vs GraphSAGE | 30 | 0.825 | 0.848 | 0.499 | 0.499 | 0.125 |
| angle: GCN vs GraphSAGE | 30 | 0.825 | 0.754 | 0.059 | 0.238 | -0.358 |
| **angle: GCN vs GAT** | 30 | 0.848 | 0.754 | **0.005** | **0.029** | -0.557 |
| amplitude: GAT vs GraphSAGE | 30 | 0.860 | 0.889 | 0.149 | 0.299 | 0.270 |
| amplitude: GCN vs GraphSAGE | 30 | 0.860 | 0.827 | 0.091 | 0.274 | -0.319 |
| **amplitude: GCN vs GAT** | 30 | 0.889 | 0.827 | **0.008** | **0.042** | -0.516 |

**GAT significantly outperforms GCN under both encodings** (the only
architecture pair that survives Holm correction in either encoding).
GraphSAGE is statistically indistinguishable from both GAT and GCN at
n=30 after correction, despite GCN's raw (uncorrected) p=0.059 against it
under angle encoding — a reminder that the Holm-corrected column, not the
raw p-value column, is the one to read for a genuine claim at this family
size.

## What this does and does not establish

**Does**: GCN benefits significantly more from amplitude encoding than
angle encoding (the one encoding-effect comparison that survives
correction); GAT is a significantly stronger architecture than GCN
regardless of encoding. These are genuine, Holm-corrected, n=30 findings
about PennyLane `default.qubit`+backprop on this project's primary
benchmark.

**Does not**: say anything about CUDA-Q, since no CUDA-Q arm exists to
compare — Phase C's feasibility result (not these statistics) is this
project's answer to the CUDA-Q side of the master prompt's research
question. See `FINAL_PREDICTIVE_EVALUATION.md`.
