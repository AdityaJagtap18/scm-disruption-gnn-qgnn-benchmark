# Experiment Report -- Phase 10: Representation Robustness

Filled per `prompts/templates/EXPERIMENT_REPORT_TEMPLATE.md`. Approved
scope: Workstreams A, B, and C. No new training, architectures, datasets,
or hyperparameter tuning. Workstream B reuses Phase 02's existing
artifacts unmodified, as the preserved historical baseline.

## Experiment ID

PHASE10-REPRESENTATION-ROBUSTNESS

## Research Hypothesis

None pre-registered -- diagnostic phase, using only existing frozen
checkpoints (no retraining) plus new, independently-tested descriptive
statistics (Workstream A) and a new combination of existing frozen
artifacts (Workstream C: primary-trained encoder, severity-split
examples).

## Workstream A: Embedding analysis

New module `src/scm_dataset/modeling/representation_analysis.py`:
`embedding_l2_norms`, `normalized_centroid_distance` (class
separability), `embedding_distribution_shift` (reported as a **separate**
statistic from separability, per instruction), `severity_grouped_separability`.
**`normalized_centroid_distance` is explicitly not Cohen's d** -- it
normalizes a vector centroid difference by a scalar pooled per-dimension
variance (no covariance whitening), and is named and documented as its
own statistic throughout. Zero-variance and too-few-examples inputs
return `None` (unit-tested); class imbalance is handled via the same
`(n-1)`-weighted pooled-variance convention `effect_size.cohens_d_unpaired`
already uses (unit-tested explicitly against a constructed small/large,
low/high-variance class pair).

Applied to each encoder's **own-split-trained** frozen embeddings (primary-
trained encoder on primary-split examples; severity-trained encoder on
severity-split examples) -- reusing `scripts/run_phase4_stage1_diagnostics.py`'s
existing, unmodified `load_v4_prepared`/`to_xy`. 5 seeds per
encoder/split; mean, std, median, and IQR reported per instruction.

| Encoder | Split | Train separability | Test separability | Train-test distribution shift |
|---|---|---:|---:|---:|
| GAT | primary | 17.84 +/- 1.37 (median 17.78, IQR 0.78) | 18.03 +/- 1.32 (median 18.09, IQR 1.53) | 0.665 +/- 0.227 (median 0.586, IQR 0.343) |
| GAT | severity | 21.04 +/- 1.54 (median 21.65, IQR 1.37) | **9.14 +/- 1.36** (median 8.44, IQR 2.42) | **1.311 +/- 0.350** (median 1.228, IQR 0.543) |
| GCN | primary | 20.86 +/- 1.49 (median 21.21, IQR 1.49) | 20.19 +/- 0.76 (median 19.93, IQR 1.35) | 0.907 +/- 0.172 (median 0.804, IQR 0.312) |
| GCN | severity | 20.69 +/- 1.03 (median 21.20, IQR 1.11) | **7.57 +/- 0.63** (median 7.64, IQR 0.36) | **1.714 +/- 0.319** (median 1.857, IQR 0.483) |

(All figures: `normalized_centroid_distance`, dimensionless; distribution
shift, same units/formula, reported separately as instructed.)

**Observed pattern**: under the primary split, train and test embedding
separability are close (within ~1 unit, in either direction) and
distribution shift is comparatively small. Under the severity split,
test separability is roughly 2.3-2.7x lower than train separability for
both encoders, and the train-test distribution shift statistic is
roughly 2x larger than its primary-split counterpart. **This is an
observed, descriptive pattern, not a demonstrated cause of anything
downstream** -- see "Observation vs. causal explanation" below.

### Severity-grouped separability (severity-split test examples, grouped by the active severity level at prediction time `t`)

| Encoder | Severity level (at `t`) | n examples (mean/seed) | Separability (mean/seed) |
|---|---:|---:|---:|
| GAT | 2 | 1,200 | 7.26 |
| GAT | 5 | 9,900 | 9.36 |
| GCN | 2 | 1,200 | 5.98 |
| GCN | 5 | 9,900 | 7.76 |

**Important scope note**: this severity level is the max active severity
at the example's own prediction time `t` -- a different measure from
Phase 09's event-attribution analysis, which traced each example's
driving event via its *target window* `(t, t+4]`. The two are not
directly comparable row-for-row. Taken at face value, separability here
is **slightly higher**, not lower, at severity level 5 than at severity
level 2 within the test split -- the opposite direction from a naive
"higher severity -> less separable" expectation. This is reported as
observed, without further interpretation; reconciling it with Phase 09's
event-level finding would require examples individually tagged by both
measures, which this phase did not attempt (scope).

## Workstream B: reuse of existing probe baseline (no new experiments)

Phase 02's `experiments/qgnn_v4/phase4_stage1_{gat,gcn}/representation_diagnostics.csv`
is reused directly, **unmodified, not overwritten**, as the historical
baseline (logistic regression, linear SVM, random forest -- plus MLP,
already present there) for both splits. See
`docs/results/PHASE_02_LINEAR_PROBE_RQ3_EXPERIMENT_REPORT.md` for its own
full writeup. Relevant severity-split figures, restated here for direct
comparison with Workstream C below: GAT best probe PR-AUC 0.4626
(random forest); GCN best probe PR-AUC 0.4538 (linear SVM) -- both using
the **severity-trained** encoder's own embeddings.

## Workstream C: representation transfer (primary-trained encoder, severity-split evaluation)

New script `scripts/run_phase10_representation_analysis.py`
(`load_cross_split_prepared`): extracts embeddings for severity-split
examples using each encoder's **primary-trained** (not severity-trained)
frozen checkpoint and its already-fitted preprocessor (neither retrained
nor refit). New linear probes (logistic regression, linear SVM, random
forest -- the three methods named for Workstream B) are fit **exclusively
on severity-train** rows and evaluated on severity-test.

**Leakage-check evidence** (`experiments/phase10/phase10_workstream_c_leakage_evidence.csv`):
for every encoder/seed, `n_fit_rows=13,200` (matching the severity split's
known train count exactly, confirmed independently in Phase 01) and
`n_eval_rows=11,100` (matching the known test count exactly) -- the probe
`.fit()` call never receives a test row. Preprocessing (embedding
extraction) uses only the frozen, already-fitted `FeaturePreprocessor`
loaded from the **primary** checkpoint's own `preprocessing/` directory,
never refit on any severity-split data of either kind.

| Encoder | Model | PR-AUC (all test rows) | PR-AUC (excluding overlap window, see below) |
|---|---|---:|---:|
| GAT | linear_svm | 0.802 +/- 0.033 | 0.779 +/- 0.034 |
| GAT | logistic_regression | 0.787 +/- 0.050 | 0.763 +/- 0.050 |
| GAT | random_forest | 0.727 +/- 0.054 | 0.700 +/- 0.058 |
| GCN | linear_svm | 0.672 +/- 0.026 | 0.647 +/- 0.025 |
| GCN | logistic_regression | 0.670 +/- 0.031 | 0.644 +/- 0.030 |
| GCN | random_forest | 0.602 +/- 0.089 | 0.572 +/- 0.082 |

**All transfer-probe PR-AUC values are substantially higher than
Workstream B's severity-trained-encoder baseline** (GAT 0.4626, GCN
0.4538) -- roughly 1.3-1.7x higher, and this gap persists (narrowing only
slightly, by about 0.02-0.03 PR-AUC) after excluding the overlap window
below.

### A confirmed caveat on "transfer," disclosed rather than minimized

The primary (temporal) split's train window is `t=0-72`; the severity
split's test window is `t=67-103` (confirmed directly from
`data/benchmark/.../splits/{temporal,severity}_split.csv`). **These
overlap at `t=67-72`** -- 1,800 of the severity-test split's 11,100 rows
(16.2%). The primary-trained encoder's weights received direct training
signal from these exact `(supplier_id, time)` examples' true outcomes
during primary-split training. This does not violate the probe-fitting
leakage guard above (the newly-fit probes never see any severity-test
row, overlapping or not, during `.fit()`) -- but it does mean the
encoder itself is not perfectly naive with respect to this 16.2% subset.
Recomputing the same, already-fit probes' metrics on only the
non-overlapping 9,300 rows (`pr_auc_excluding_overlap` above) shows the
elevated-PR-AUC pattern **persists**, with only a small (~0.02-0.03)
drop -- the transfer finding is not primarily an artifact of this
overlap, though it is not entirely independent of it either.

## Observation vs. causal explanation (explicit, per instruction)

- **Observed**: severity-split test embeddings show substantially lower
  class separability and larger train-test distribution shift than
  primary-split test embeddings, for both encoders.
- **Observed**: a primary-trained encoder's embeddings, evaluated on
  severity-split examples via a freshly severity-train-fit probe,
  achieve higher PR-AUC than a severity-trained encoder's own embeddings
  evaluated the standard way.
- **Observed**: these two patterns are directionally consistent with
  (the severity-trained encoder facing lower-separability test-time
  embeddings could plausibly relate to its downstream head's own known
  underperformance relative to a probe, Phase 02's finding) -- but this
  report does **not** claim the separability drop *causes* the
  probe-vs-head gap, or that primary-split training *causes* better
  severity-split transfer. No controlled intervention was run that would
  isolate a causal mechanism (e.g. training an encoder on a severity
  split with artificially preserved separability, or training on primary
  data truncated to match severity-train's exact time range). The
  consistent direction across three independent observations
  (separability, distribution shift, transfer-probe PR-AUC) is reported
  as a coherent set of descriptive findings, not as a demonstrated causal
  chain.
- **Not observed / not tested**: why primary training produces embeddings
  that generalize better to severity-split periods than severity training
  itself does. Candidate explanations (e.g. primary training sees a wider
  range of dynamic-feature regimes; severity training's deliberately
  restricted severity<=3 window gives the encoder less varied signal to
  learn from) are plausible but untested by this phase and are not
  asserted as established.

## Results summary (mean, std, median, IQR, per instruction)

See the three tables above (Workstream A, severity-grouped, Workstream C)
-- mean +/- std and median/IQR are reported together wherever a
distribution across 5 seeds is summarized.

## Interpretation

**What was observed**: embedding-level separability degrades materially
under severity/OOD but not under the primary split, for both encoders;
a primary-trained encoder's frozen embeddings carry more severity-split-
relevant signal (via a freshly-fit linear probe) than the severity-split-
trained encoder's own embeddings do, even after removing the 16.2% of
test rows where the two splits' time windows overlap.

**What the evidence supports**: representation degradation (lower
separability, larger distribution shift) is present and co-occurs with
the already-known severity-split probe-vs-head gap (Phase 02); it does
not, by itself, establish which direction of causality (if any) connects
them.

**What the evidence does not support**: a claim that training on the
primary split "causes" better representations in general, or that the
severity split's restricted training window is "the" cause of lower
separability -- both are plausible readings consistent with the data but
untested as causal claims here.

**Limitations**: the primary-train/severity-test time overlap (16.2% of
rows) is a genuine complication for Workstream C's "transfer" framing,
disclosed and partially addressed (not eliminated) via the
overlap-excluded recomputation. The severity-grouped analysis uses a
different severity measure (at-`t`) than Phase 09's event-attribution
analysis (target-window-based) and the two are not directly comparable.

## Findings labeling

- Embedding norms, separability, distribution shift (Workstream A):
  **newly generated**, this phase.
- Workstream B's probe metrics: **historical** (Phase 02, reused
  unmodified).
- Workstream C's transfer-probe metrics and the overlap-window
  disclosure/recomputation: **newly generated**, this phase.

## Artifact References

- `src/scm_dataset/modeling/representation_analysis.py`
- `scripts/run_phase10_representation_analysis.py`
- `experiments/phase10/phase10_workstream_a_embedding_analysis.csv`
- `experiments/phase10/phase10_workstream_a_severity_grouped_separability.csv`
- `experiments/phase10/phase10_workstream_c_transfer_probes.csv`
- `experiments/phase10/phase10_workstream_c_leakage_evidence.csv`
- `experiments/qgnn_v4/phase4_stage1_{gat,gcn}/representation_diagnostics.csv` (Phase 02, unmodified, Workstream B baseline)
- `data/benchmark/scm_v1_black_swan_seed43/splits/{temporal,severity}_split.csv` (overlap-window confirmation)
