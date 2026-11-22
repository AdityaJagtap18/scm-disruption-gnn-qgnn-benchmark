# Stage 3: Quantum Representation Analysis

Determines whether amplitude encoding produces more informative quantum
representations than angle encoding -- investigating the actual quantum
circuit outputs, not just final classification metrics. All data comes
from re-running the FORWARD PASS of Stage 1/2's already-trained head
checkpoints (`model.pt`); no new training occurred this stage.

## 1. Measurement mode (stated explicitly, per the master prompt's instruction)

Every quantum expectation value in this analysis is the EXACT,
deterministic statevector expectation (`qml.expval(qml.PauliZ(...))` on
PennyLane's `default.qubit`) -- the same analytic, `backprop`-
differentiable path used throughout this project and confirmed
(Phases 13-15 of the main roadmap) to be this project's only quantum
execution mode. No finite-shot sampling is used anywhere in this
project, so there is no measurement-mode mixing to guard against in
practice -- stated explicitly rather than left implicit, per the
master prompt's own instruction.

## 2. Extraction, verified exact

`qgnn_research_validation/representation_extraction.py` reads each
trained head's own public submodules (`.reduce`, `.encode` where it
exists, `.quantum`, `.out`) to recompute every intermediate value --
confirmed (`tests/test_qgnn_research_validation_representation_
extraction.py`) to reproduce the model's own `forward()` output exactly
(not merely approximately), and independently cross-checked against a
real saved run's own `predictions.csv` (max abs difference 3e-8,
floating-point-only). Covers all 3 encoders x 2 arms (angle, amplitude
-- basis excluded per the master prompt's deferral) x 30 seeds = 180
combinations, all completed.

Representative (not exhaustive) raw per-sample expectation-value
exports: `QUANTUM_EXPECTATION_VALUES/{encoder}_{arm}_seed42_test_
expectation_values.csv` (one seed per encoder/arm -- exporting all 30
seeds' full per-sample data was judged unnecessary for this analysis's
actual conclusions, which rest on the aggregated statistics below, and
would have added ~170k rows x 6 files without additional analytical
value; the full per-seed data remains reproducible from the saved
`model.pt` checkpoints via the same extraction script at any time).

## 3. Feature distribution analysis (reduced 6-dim embedding), Section 6.3

Full data: `REPRESENTATION_FEATURE_STATISTICS.csv`. Key summary (test
split, mean over 30 seeds):

| Encoder | Arm | Reduced embedding mean L2 norm | Encoded input mean L2 norm |
|---|---|---:|---:|
| GraphSAGE | Angle | 4.40 | 4.58 |
| GraphSAGE | Amplitude | 3.84 | **1.00** |
| GAT | Angle | 6.58 | 5.01 |
| GAT | Amplitude | 4.82 | **1.00** |
| GCN | Angle | 3.82 | 4.42 |
| GCN | Amplitude | 2.74 | **1.00** |

**Amplitude's L2-normalization discards ALL magnitude information by
construction** -- every encoded input has norm exactly 1.0, regardless
of the reduced embedding's own scale. Angle encoding's `tanh` bounding
compresses but does not fully normalize magnitude (encoded-input norms
still vary, 4.4-5.0 across encoders). **This directly answers one of
the master prompt's own research questions (Section 6.6): yes,
amplitude encoding's normalization step removes magnitude information
that angle encoding's own encoding step retains some of** -- yet
amplitude still reaches equal-or-better predictive performance (Stages
1-2) and separability (Section 4 below), suggesting the DIRECTION
information the normalized vector retains is more useful here than the
discarded magnitude.

**Do the three encoders' own reduced-embedding distributions differ
substantially?** The reduce layer's own trained scale differs
noticeably BY ARM within the same encoder (e.g. GAT: 6.58 for its
angle-trained reduce layer vs. 4.82 for its independently-trained
amplitude-trained reduce layer) -- each arm trains its own `Linear(128,
6)` from scratch, so this is expected, not a GNN-encoder-specific
finding. Across encoders within the same arm, GAT's reduced embeddings
have the largest norm for both arms (6.58 angle, 4.82 amplitude) and
GCN's the smallest (3.82, 2.74) -- a real, descriptive difference
between encoders' learned embedding scales, not investigated further
for a causal explanation here.

## 4. Quantum representation analysis, Section 6.4

Full data: `QUANTUM_REPRESENTATION_STATISTICS.csv`.

### Class separability (silhouette score -- dimensionality-agnostic, the primary comparison metric)

| Encoder | Angle (mean +/- std, n=30) | Amplitude (mean +/- std, n=30) |
|---|---:|---:|
| GraphSAGE | 0.611 +/- 0.137 | **0.778 +/- 0.037** |
| GAT | 0.661 +/- 0.137 | **0.857 +/- 0.042** |
| GCN | 0.617 +/- 0.116 | **0.783 +/- 0.028** |

**Amplitude encoding produces a MORE separable AND substantially MORE
STABLE class representation than angle encoding, for all three
encoders** -- higher mean silhouette score (0.78-0.86 vs. 0.61-0.66) and
3-4x lower cross-seed standard deviation (0.03-0.04 vs. 0.12-0.14).
This is a genuinely new finding beyond anything Stages 1-2 could show:
it is not just that amplitude PREDICTS slightly better on average, its
internal representation is reliably well-separated, run after run,
while angle encoding's separability varies considerably seed to seed.
This is measured in the circuit's OWN output space (3 dimensions for
amplitude, 6 for angle) -- silhouette score is bounded [-1, 1]
regardless of dimensionality, so this comparison is NOT confounded by
the two arms' different qubit counts, unlike a raw distance metric
would be.

### Class separability (normalized centroid distance -- reported, but flagged as not directly comparable across dimensionalities)

| Encoder | Angle (mean, 6-dim space) | Amplitude (mean, 3-dim space) |
|---|---:|---:|
| GraphSAGE | 7.73 | 6.94 |
| GAT | 9.10 | 9.44 |
| GCN | 7.67 | 6.96 |

Mixed, inconsistent direction (angle higher for GraphSAGE/GCN, amplitude
higher for GAT) and NOT treated as a reliable cross-arm comparison here
-- per the master prompt's own instruction not to treat raw
representation dimensions as directly equivalent, a Euclidean centroid
distance computed in a 6-dimensional space is not on the same scale as
one computed in a 3-dimensional space, so this metric is reported for
completeness but the silhouette score (Section 4 above) is treated as
the primary, dimensionality-agnostic separability measure.

### Sensitivity to input perturbations

`REPRESENTATION_PERTURBATION_SENSITIVITY.csv` (one representative seed,
42; 200 test samples; 10 repeats of a fixed-epsilon=0.01 Gaussian
perturbation of the reduced embedding):

| Encoder | Angle mean expval change | Amplitude mean expval change |
|---|---:|---:|
| GraphSAGE | 0.00882 +/- 0.00040 | **0.00583 +/- 0.00054** |
| GAT | 0.00910 +/- 0.00053 | **0.00512 +/- 0.00030** |
| GCN | 0.00774 +/- 0.00026 | **0.00634 +/- 0.00040** |

**Amplitude encoding's quantum expectation values are consistently LESS
sensitive to small input perturbations than angle encoding's, for all
three encoders** -- plausibly because L2-normalization partially
absorbs small additive perturbations (a small noise vector added to an
already-unit-norm-bound representation changes the normalized direction
less, proportionally, than the same noise added to an unnormalized
`tanh`-bounded one). This is directionally consistent with, and
plausibly explanatory of, the lower cross-seed silhouette variance found
above -- both point to amplitude encoding's representation being more
robust/stable, not merely more discriminative on average.

## 5. Probe experiments, Section 6.5

Linear probe (`LogisticRegression`) and small nonlinear probe
(`MLPClassifier`, one 8-unit hidden layer) fit on the TRAIN split's
frozen quantum expectation values only, validation-split-monitored (no
test leakage), evaluated ONCE on test. Full data: `REPRESENTATION_
PROBE_RESULTS.csv`.

| Encoder | Arm | Linear probe test ROC-AUC | Nonlinear probe test ROC-AUC | Final head test ROC-AUC |
|---|---|---:|---:|---:|
| GraphSAGE | Angle | 0.985 | 0.984 | 0.985 |
| GraphSAGE | Amplitude | 0.986 | 0.987 | 0.989 |
| GAT | Angle | 0.982 | 0.982 | 0.987 |
| GAT | Amplitude | 0.971 | 0.977 | 0.989 |
| GCN | Angle | 0.981 | 0.981 | 0.982 |
| GCN | Amplitude | 0.979 | 0.982 | 0.984 |

**The linear probe already nearly matches the final head's own ROC-AUC
for every encoder/arm combination** (gap of 0.001-0.018) -- and the
small nonlinear probe adds essentially nothing further over the linear
probe in most cases. This directly answers the master prompt's research
question "does the classical prediction head account for most of the
final improvement?": **no -- most of the discriminative information is
already present in the raw quantum expectation values themselves,
linearly accessible, before the trained `Linear(n_qubits, 1)` output
layer does anything.** The final head's small residual advantage over
the linear probe (most visible for GAT's amplitude arm: 0.971 probe vs.
0.989 head, an 0.018 gap) suggests the trained output layer's main
contribution is a modest additional linear/near-linear calibration on
top of an already highly-informative quantum representation, not a
qualitatively different kind of discrimination.

## 6. Research interpretation (Section 6.6, answered directly)

1. **Does amplitude encoding preserve useful feature relationships?**
   Partially -- it discards ALL magnitude information (Section 3) but
   evidently preserves enough directional/relational structure to reach
   higher, more stable separability (Section 4) and comparable-to-better
   predictive performance (Stages 1-2).
2. **Does normalization remove useful magnitude information?** Yes, by
   construction (every encoded vector has norm exactly 1.0) -- but this
   project's evidence does not show that lost magnitude information was
   NEEDED; amplitude's representation is more separable and more stable
   despite discarding it.
3. **Does the quantum transformation increase class separability?**
   Yes, both encodings separate classes well above chance (silhouette
   0.61-0.86), and amplitude encoding does so MORE and more STABLY than
   angle encoding, for all three encoders.
4. **Does amplitude help GCN more than GAT?** No -- the silhouette-score
   gap (amplitude minus angle) is comparable across all three encoders
   (GraphSAGE +0.167, GAT +0.196, GCN +0.166); if anything GAT shows the
   LARGEST gap, not GCN. No encoder-specific amplitude advantage is
   found on this metric.
5. **Does the classical prediction head account for most of the final
   improvement?** No -- a simple linear probe on frozen quantum
   expectation values already nearly matches the final head's own
   performance (Section 5); most of the discriminative work happens
   inside the quantum circuit's measurement outputs, not the classical
   output layer.
6. **Is the observed benefit stable across seeds?** Yes, and MORE
   stable for amplitude than angle -- amplitude's silhouette score has
   3-4x lower cross-seed standard deviation (Section 4), consistent
   with its lower perturbation sensitivity (also Section 4).

## 7. Limitations

- Silhouette score and the linear/nonlinear probes operate on the
  quantum expectation values (post-measurement, classical numbers) --
  this analysis does not and cannot inspect the actual quantum STATE
  (which is not classically accessible at this scale without full
  statevector introspection, itself only meaningful on a simulator, not
  real hardware).
- Perturbation sensitivity (Section 4) used one representative seed and
  a single perturbation scale (epsilon=0.01) -- not a full
  sensitivity-vs-scale sweep.
- The raw per-sample expectation-value export covers only seed 42 per
  encoder/arm (Section 2) -- a representative sample, not the full
  180-combination dataset, which remains reproducible on demand.
- As in Stages 1-2, this analysis does not attempt a causal explanation
  for WHY amplitude's representation is more stable/separable (e.g. the
  L2-normalization hypothesis in Section 3/4 is plausible and consistent
  with the evidence, but not independently verified by an ablation that
  isolates normalization from the amplitude-encoding circuit structure
  itself).

## 8. Plots

`experiments/qgnn_research_validation/stage3_representation_analysis/
plots/`: `01_silhouette_by_encoder_arm.png`, `02_linear_probe_vs_final_
head.png`, `03_perturbation_sensitivity.png`.
