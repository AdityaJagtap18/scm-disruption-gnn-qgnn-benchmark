# Stage 1: Statistical Validation with 30 Seeds

QGNN Research Validation master prompt. Determines whether amplitude
encoding's apparent primary-split improvement (Stage 0's inventoried
5-seed table) is statistically reliable at n=30, pooling the existing,
read-only seeds 42-46 with 25 newly-trained seeds 47-71.

## 1. What was actually new training (per Stage 0's scope-reduction finding)

Per `EXPERIMENTAL_INTEGRITY_REPORT.md` Section 3: GAT and GCN already
had protocol-verified n=30 data for `classical_full`, `matched_
classical`, and `angle_quantum` (from the main roadmap's Phase 08) --
reused read-only, not retrained. **150 new training runs** were
executed this stage:

- GraphSAGE: `classical_full` (25 new encoder trainings), `matched_
  classical` (25), `angle_quantum` (25), `amplitude_quantum` (25) = 100.
- GAT: `amplitude_quantum` only (25).
- GCN: `amplitude_quantum` only (25).

**Namespace note, refining Stage 0's plan**: rather than introducing a
brand-new `experiments/qgnn_research_validation/` namespace for these
RUN DIRECTORIES, this stage followed the exact precedent GAT/GCN's own
n=30 extension already established -- new runs land in the EXISTING
`experiments/classical_gnn/` and `experiments/qgnn_v4/`/`experiments/
quantum_encoding/results/` namespaces, tagged `_ext_all_` (mirroring
GAT/GCN's own tag) or a seed-range-disjoint suffix, verified collision-
free (`tests/test_qgnn_research_validation_namespace.py`, plus direct
`ls`/`glob` checks before and after each run). The new `experiments/
qgnn_research_validation/` directory holds only this stage's own
DERIVED analysis artifacts (pooled CSVs, plots), not raw per-seed run
directories -- a more consistent application of "dedicated namespace"
than Stage 0's own plan anticipated, since it keeps each comparison's
full seed history (5 existing + 25 new) together in one place rather
than splitting it across two namespaces.

## 2. Pooled data integrity

`experiments/qgnn_research_validation/stage1_statistical_validation/
per_seed_metrics.csv`: 360 rows (3 encoders x 4 arms x 30 seeds), 0
missing values. For every (encoder, comparison) pair, seed alignment
between the two paired arms was asserted programmatically before any
test ran (`run_stage1_statistical_validation.py::run_statistical_
tests`, `assert np.array_equal(seeds_a, seeds_b)`) -- not assumed from
matching array lengths alone.

## 3. Statistical analysis

Full results: `STATISTICAL_RESULTS.csv` (9 rows: 3 encoders x 3
predeclared comparisons). Methodology note on correction-family primacy:
this master prompt's own Section 4.3 lists "permutation tests" first and
explicitly calls the paired t-test "supplementary," differing from the
main roadmap's Phase 04 convention (which used the t-test as its
primary, correction-feeding test). Per this prompt's own ordering, the
permutation test and Wilcoxon signed-rank test are treated as primary
here; all three (including the t-test) are Holm-corrected over their
own full family of 9 and reported side by side -- nothing is
cherry-picked, and the choice of primacy is stated explicitly rather
than left implicit.

| Encoder | Comparison | Mean diff | Permutation p (Holm) | Wilcoxon p (Holm) | t-test p (Holm, supplementary) | Effect size (Cohen's d) |
|---|---|---:|---:|---:|---:|---:|
| GraphSAGE | Amplitude - Matched classical | +0.0562 | **0.0016** | **0.00014** | **0.00059** | 0.843 |
| GraphSAGE | Amplitude - Classical (full) | +0.0417 | **0.0112** | **0.0029** | **0.0101** | 0.643 |
| GraphSAGE | Amplitude - Angle | +0.0342 | 0.2394 | 0.4042 | 0.2593 | 0.324 |
| GAT | Amplitude - Matched classical | +0.0417 | **0.0009** | **0.00056** | **0.00041** | 0.874 |
| GAT | Amplitude - Classical (full) | +0.0212 | **0.0345** | **0.0407** | **0.0294** | 0.543 |
| GAT | Amplitude - Angle | -0.0028 | 0.7741 | 0.4259 | 0.7654 | -0.055 |
| GCN | Amplitude - Matched classical | +0.0424 | **0.0234** | **0.0154** | **0.0243** | 0.570 |
| GCN | Amplitude - Classical (full) | +0.0173 | 0.4250 | 0.4259 | 0.4209 | 0.234 |
| GCN | Amplitude - Angle | +0.0426 | 0.0844 | 0.1381 | 0.0819 | 0.448 |

(Bold = Holm-adjusted p < 0.05. All three test types agree on every
row's significance call -- no disagreement between the parametric and
non-parametric tests here.)

## 4. Headline finding, stated precisely

**Amplitude encoding beats the capacity-matched classical control
(`matched_classical`), with statistical significance surviving Holm
correction, for ALL THREE encoders** -- GraphSAGE (d=0.84), GAT
(d=0.87), GCN (d=0.57). This is the single most important and most
reliable result in this stage: since `matched_classical` shares
amplitude-encoding's exact bottleneck width and is otherwise a plain
`ReLU` with no quantum transformation, this result means the
improvement is NOT merely an artifact of the 3/6-dimensional bottleneck
or of adding a nonlinearity -- something about the quantum
transformation itself is contributing, replicated independently across
three different graph encoder architectures.

**Amplitude vs. the full-capacity classical head**: significant for
GraphSAGE and GAT, not for GCN. A smaller, less consistent effect than
the matched-classical comparison (expected, since the full classical
head has no capacity bottleneck at all).

**Amplitude vs. angle encoding**: **not statistically significant for
any encoder** (GAT's point estimate is even slightly negative, though
not distinguishable from zero). **This means Stage 0's 5-seed
observation that "amplitude looks better than angle" does NOT survive
scrutiny at n=30 power** -- the apparent 5-seed edge was consistent
with sampling noise, not a reliable difference. This is reported
plainly, per the master prompt's "scientific integrity is more
important than obtaining favorable results" instruction: **amplitude
encoding does not have demonstrated superiority over angle encoding**
at this sample size, only over the classical control.

## 5. Additional metrics

`CONFIDENCE_INTERVALS.csv` reports mean/std/median (and, for PR-AUC, a
95% bootstrap CI via `bootstrap_ci_paired` against a zero-array, i.e.
the same tested function applied to recover a single-sample CI without
a second bootstrap implementation) for PR-AUC, ROC-AUC, accuracy,
precision, recall, F1, Brier score, and (where saved) expected
calibration error, for all 12 (encoder, arm) combinations. PR-AUC is
treated as primary throughout this report, per the master prompt's own
instruction; ROC-AUC and the others are secondary and reported for
completeness, not re-tested for significance in this stage (a future
stage could repeat Section 3's test battery on a secondary metric if
specifically requested; not done here to avoid inflating the
predeclared comparison family beyond its stated 9 comparisons).

**Calibration note** (secondary, descriptive): matched_classical and
both quantum arms are substantially worse-calibrated (Brier 0.05-0.16)
than the full-capacity classical heads (Brier 0.02-0.04) across every
encoder -- consistent with, and reproducing at n=30, this project's
established finding (Phase 03 of the main roadmap) that the capacity
bottleneck itself degrades raw calibration, independent of whether a
quantum circuit or a plain ReLU sits inside it.

## 6. Plots

`experiments/qgnn_research_validation/stage1_statistical_validation/
plots/`:

1. `01_pr_auc_by_arm_and_encoder_n30.png` -- mean PR-AUC +/- std, all 4
   arms, all 3 encoders.
2. `02_paired_differences_boxplot.png` -- seed-level paired differences,
   all 9 comparisons.
3. `03_holm_adjusted_pvalues.png` -- all 9 comparisons' Holm-adjusted
   p-values, all 3 test types, with the alpha=0.05 line.
4. `04_effect_sizes.png` -- Cohen's d per comparison, colored by whether
   it survives Holm correction.

## 7. Stage 1 acceptance criteria

- **30 paired seed results per model**: confirmed, 360/360 rows present,
  0 missing (Section 2).
- **No missing or overwritten run artifacts**: confirmed -- every new
  run directory verified to exist exactly once per (encoder, arm, seed)
  before analysis; no existing seeds 42-46 run was touched (read-only,
  `_run_dir` never writes).
- **Reproducible aggregate summaries**: `scripts/run_stage1_statistical_
  validation.py` is fully rerunnable end-to-end from saved artifacts.
- **Statistical tests completed**: permutation, Wilcoxon, paired t-test,
  Cohen's d, bootstrap CI -- all 9 comparisons, all methods.
- **Multiple-comparison correction completed**: Holm, per test type,
  over the full family of 9.
- **All failures documented**: none occurred -- all 150 new runs
  completed and were saved; no run was interrupted or excluded.

## 8. Limitations

- The predeclared family is PR-AUC only (9 comparisons); other metrics
  were not independently tested for significance this stage, to avoid
  silently expanding the corrected family after the fact.
- Basis encoding is explicitly deferred (master prompt Section 11) and
  not included in any Stage 1 comparison.
- GraphSAGE's amplitude-vs-angle non-significance and GAT's
  near-zero/slightly-negative point estimate both deserve a cautious
  reading given only 3 encoder architectures are tested -- this is not
  a claim that no encoder could ever show an angle/amplitude difference,
  only that none of these three does, detectably, at n=30.
- Stage 2 (fair classical control experiments, parameter-matched
  nonlinear control) has not yet been run -- the `matched_classical`
  control used here is capacity-matched in BOTTLENECK WIDTH only (a
  single Linear+ReLU), not in total trainable parameter count against
  the quantum circuit specifically; Stage 2 addresses this directly and
  should be read alongside this stage's Section 4 finding, not as a
  substitute for it.
