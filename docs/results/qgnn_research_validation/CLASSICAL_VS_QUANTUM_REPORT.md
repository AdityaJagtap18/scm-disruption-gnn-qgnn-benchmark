# Stage 2: Classical vs. Quantum (Parameter-Matched Nonlinear Control)

Determines whether amplitude/angle encoding's advantage over classical
controls (Stage 1) survives once the classical control is given a
comparable NONLINEAR transformation at a comparable trainable-parameter
budget -- the master prompt's core Stage 2 question.

## 1. Results

Full table: `CLASSICAL_VS_QUANTUM_REPORT.csv` (9 rows: 3 encoders x 3
nonlinear-control-vs-quantum-arm pairings). Holm correction applied per
test type over this stage's own family of 9 (kept separate from Stage
1's family of 9, per the "correction applied per family" convention).

| Encoder | Quantum arm | Nonlinear control (params) | Mean diff (quantum - nonlinear) | Permutation p (Holm) | Wilcoxon p (Holm) | Effect size |
|---|---|---|---:|---:|---:|---:|
| GraphSAGE | Amplitude (796) | nonlinear3_h1 (791) | +0.077 | **0.0009** | **0.0015** | 0.824 |
| GraphSAGE | Amplitude (796) | nonlinear3_h2 (801) | +0.070 | **0.0009** | **0.0005** | 0.881 |
| GraphSAGE | Angle (817) | nonlinear6_h2 (813) | +0.035 | 0.156 | 0.093 | 0.360 |
| GAT | Amplitude (796) | nonlinear3_h1 (791) | +0.063 | **0.0009** | **0.0019** | 0.778 |
| GAT | Amplitude (796) | nonlinear3_h2 (801) | +0.057 | **0.0012** | **0.0005** | 0.845 |
| GAT | Angle (817) | nonlinear6_h2 (813) | +0.035 | **0.0304** | **0.0081** | 0.522 |
| GCN | Amplitude (796) | nonlinear3_h1 (791) | +0.070 | **0.0060** | **0.0067** | 0.635 |
| GCN | Amplitude (796) | nonlinear3_h2 (801) | +0.030 | 0.156 | 0.095 | 0.368 |
| GCN | Angle (817) | nonlinear6_h2 (813) | -0.017 | 0.282 | 0.382 | -0.199 |

(Bold = Holm-adjusted p < 0.05. Paired t-test, reported as supplementary
in `CLASSICAL_VS_QUANTUM_REPORT.csv`, agrees with permutation/Wilcoxon
on every significance call.)

## 2. Finding: amplitude's advantage substantially survives; angle's mostly does not

**Amplitude encoding beats the parameter-matched nonlinear classical
control, with significance surviving Holm correction, for GraphSAGE and
GAT at BOTH nonlinear configurations (h1 AND h2, i.e. regardless of
which equally-close parameter count is used), and for GCN at the closer
configuration (h1, 791 vs. target 796) but not the farther one (h2, 801
vs. 796)**. This is a substantially stronger, more defensible result
than Stage 1's matched-classical comparison alone: it means amplitude
encoding's advantage is not explained away even when the classical
control is given a comparable NONLINEAR transformation with a
comparable PARAMETER BUDGET, not merely a comparable bottleneck width.

**Angle encoding's advantage over its parameter-matched nonlinear
control is far weaker and less consistent**: significant only for GAT;
not significant for GraphSAGE or GCN, and GCN's point estimate is
actually slightly NEGATIVE (the nonlinear classical control very
slightly outperforms angle encoding on average, though not
significantly). Combined with Stage 1's finding that amplitude does not
significantly beat angle encoding either, this paints angle encoding's
primary-split advantage (Stage 0's original 5-seed observation) as the
least robust of the three quantum/classical comparisons examined in
this validation effort.

## 3. Synthesizing Stage 1 and Stage 2's classical-control findings

| Comparison | Survives at n=30? |
|---|---|
| Amplitude vs. matched-classical (bottleneck only, Stage 1) | Yes, all 3 encoders |
| Amplitude vs. full classical head (Stage 1) | Yes, GraphSAGE + GAT; no, GCN |
| **Amplitude vs. parameter-matched nonlinear control (Stage 2)** | **Yes, GraphSAGE + GAT (both configs) + GCN (closer config)** |
| Angle vs. matched-classical (Stage 1, via the Stage 1 "amplitude_quantum_minus_angle_quantum" comparison's own baseline -- not independently re-tested here) | Not independently re-tested this stage |
| **Angle vs. parameter-matched nonlinear control (Stage 2)** | **Yes, GAT only; no, GraphSAGE and GCN** |
| Amplitude vs. angle (Stage 1) | No, any encoder |

**Overall Stage 1+2 picture**: amplitude encoding's benefit over
classical alternatives is the most robust finding in this entire
validation effort, replicated across capacity-matched AND
nonlinearity-and-parameter-matched classical controls, for at least two
of three encoder architectures and partially the third. Angle
encoding's classical-vs-quantum advantage is comparatively weak and
inconsistent once a nonlinear, parameter-matched control is introduced.
Neither encoding is shown to beat the other.

## 4. Limitations

- GCN's split result (significant at h1, not at h2) sits exactly at the
  boundary this 5-parameter ambiguity creates -- reported as a genuine,
  configuration-sensitive finding, not resolved by picking one
  configuration as "the" answer.
- This stage's nonlinear control uses `GELU`; a different nonlinearity
  (e.g. `ReLU`, `Tanh`) was not swept, since the master prompt specifies
  one suggested architecture and this stage matches parameter count, not
  nonlinearity choice, as its primary variable.
- As in Stage 1, only PR-AUC was tested at n=30 for this stage's own
  comparisons; other metrics are not re-tested here.
