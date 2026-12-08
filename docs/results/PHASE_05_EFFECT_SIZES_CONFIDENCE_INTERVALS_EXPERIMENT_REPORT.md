# Experiment Report -- Phase 05: Effect Sizes and Confidence Intervals

Filled per `prompts/templates/EXPERIMENT_REPORT_TEMPLATE.md`, executed per
`prompts/phases/05_EFFECT_SIZES_CONFIDENCE_INTERVALS.md`.

## Experiment ID

PHASE05-EFFECT-SIZES-CONFIDENCE-INTERVALS

## Research Question

For every comparison Phase 04 tested, what is the effect size and
uncertainty interval -- and do any comparisons turn out to have a large
practical effect despite not surviving multiple-comparisons correction
(or vice versa)?

## Hypothesis

None pre-registered -- this phase computes effect sizes/CIs for
comparisons Phases 01/02/06 already made; it does not introduce new
comparisons.

## Dataset and Split

Identical to Phase 04 -- same 15 comparisons, same artifacts, no new
experiments run.

## Model Configuration

N/A -- no models trained. This phase reuses Phase 04's exact `FAMILIES`
declaration (imported directly from `scripts/run_significance_tests.py`,
not copy-pasted) and pairing judgments, per that phase's own instruction
and this phase's own prompt's requirement not to re-derive a different
family structure.

## Random Seeds

Reuses Phase 04's seeds. Bootstrap resampling uses a fixed `seed=0` for
every comparison's CI (reproducibility confirmed -- see Validation
Checks), not a new seed per run.

## Implementation Details

- Files created:
  - `src/scm_dataset/modeling/effect_size.py` -- `cohens_d_paired`,
    `hedges_g_paired` (with the standard small-sample bias-correction
    factor), `effect_size_paired` (dispatches to Hedges' g for n<20, plain
    Cohen's d otherwise), `cohens_d_unpaired`, `cliffs_delta`,
    `bootstrap_ci_paired`, `bootstrap_ci_unpaired`.
  - `tests/test_effect_size.py` -- 13 tests (see Test Report).
  - `scripts/run_effect_sizes.py` -- imports Phase 04's `FAMILIES` and
    per-run resolution helpers directly, re-verifies pairing independently
    for every comparison, computes effect size + bootstrap CI, and pulls
    (not recomputes) Phase 04's Holm-adjusted p-value for each row.
  - This report, `docs/results/PHASE_05_TEST_REPORT.md`,
    `docs/results/PHASE_05_SIGNOFF.md`.
- No production model code touched.

## Evaluation Methodology

- Command executed: `python scripts/run_effect_sizes.py`
- **Pairing design**: every comparison uses the SAME paired design Phase
  04 used (strong pairing for Families A/B/C -- shared frozen encoder
  checkpoint per seed; weaker pairing for Family D -- shared seed value
  and data split only, not shared weights). This script independently
  re-verifies pairing by re-gathering each arm's seed list from the raw
  artifacts and asserting element-for-element equality before computing
  anything -- not assumed from Phase 04's prior declaration. Zero pairing
  mismatches found across all 15 comparisons.
- **Effect size**: Hedges' g (bias-corrected Cohen's d) for every n<20
  comparison (14 of 15, all n=5); plain Cohen's d for the one n=30
  comparison (Family C) -- the correction's effect is negligible above
  n~20, so the dispatch in `effect_size_paired` switches there.
- **Confidence interval**: paired percentile bootstrap (10,000 resamples,
  resampling pair INDICES with replacement so each resample preserves its
  arm-a/arm-b correspondence), seed-level throughout -- this is uncertainty
  in the mean difference across the 5 or 30 seeds actually run, **not** a
  per-example interval over any single run's test predictions (no function
  in this phase computes that second kind).
- **Corrected p-value**: pulled directly from
  `experiments/significance/phase04_significance_tests.csv` by
  (family, comparison, metric) key -- never recomputed, confirmed to match
  exactly for all 15 rows (see Validation Checks).

## Results

Full table: `experiments/effect_sizes/phase05_effect_sizes.csv` (15 rows).

| Family | Comparison | Metric | n | Mean diff (b-a) | Effect size | 95% CI (bootstrap) | Holm-adj. p (Phase 04) |
|---|---|---|---:|---:|---:|---:|---:|
| A | GAT primary classical-vs-quantum | PR-AUC | 5 | +0.026 | g=0.38 | [-0.018, 0.066] | 1.000 |
| A | GAT primary classical-vs-quantum | ROC-AUC | 5 | -0.002 | g=-0.43 | [-0.006, 0.001] | 1.000 |
| A | GCN primary classical-vs-quantum | PR-AUC | 5 | -0.001 | g=-0.01 | [-0.080, 0.078] | 1.000 |
| A | GCN primary classical-vs-quantum | ROC-AUC | 5 | -0.002 | g=-0.23 | [-0.007, 0.003] | 1.000 |
| B | GAT severity classical-vs-quantum | PR-AUC | 5 | -0.021 | g=-0.44 | [-0.055, 0.004] | 0.332 |
| B | GAT severity classical-vs-quantum | ROC-AUC | 5 | -0.052 | g=-0.60 | [-0.102, 0.004] | 0.332 |
| B | GCN severity classical-vs-quantum | PR-AUC | 5 | -0.051 | **g=-1.21** | **[-0.076, -0.025]** | 0.110 |
| B | GCN severity classical-vs-quantum | ROC-AUC | 5 | -0.039 | **g=-1.37** | **[-0.058, -0.022]** | 0.094 |
| B | GraphSAGE (historical) severity classical-vs-quantum | PR-AUC | 5 | -0.049 | **g=-1.13** | **[-0.074, -0.020]** | 0.110 |
| B | GraphSAGE (historical) severity classical-vs-quantum | ROC-AUC | 5 | -0.104 | **g=-1.74** | **[-0.141, -0.067]** | **0.049** |
| C | GAT primary classical-vs-quantum (n=30) | PR-AUC | 30 | +0.045 | d=0.71 | **[0.022, 0.066]** | **0.0005** |
| D | GraphSAGE vs GAT (primary) | PR-AUC | 5 | +0.074 | g=0.64 | [0.006, 0.151] | 0.446 |
| D | GraphSAGE vs GCN (primary) | PR-AUC | 5 | +0.020 | g=0.15 | [-0.058, 0.105] | 1.000 |
| D | GAT vs GCN (primary) | PR-AUC | 5 | -0.054 | **g=-0.79** | **[-0.095, -0.011]** | 0.362 |
| D | GAT vs GCN (severity) | PR-AUC | 5 | -0.003 | g=-0.06 | [-0.032, 0.024] | 1.000 |

(Bold = effect size magnitude >=0.8 ["large" by Cohen's conventional
threshold] AND/OR bootstrap CI excludes zero.)

### Headline finding: several "practically large" effects are not statistically robust after correction

Four of Family B's five comparisons show **large** Hedges' g (|g| > 0.8,
up to 1.74 for the historical GraphSAGE row) and bootstrap CIs excluding
zero -- yet none of the GAT/GCN rows survive Holm-Bonferroni correction
(Phase 04), and even the one that does (GraphSAGE historical ROC-AUC,
corrected p=0.049) is the lower-confidence-tier row. This is the exact
tension this phase exists to surface: a nominally large effect at n=5 is
not the same as a statistically well-supported one once corrected for
testing many hypotheses. The quantum-vs-classical severity gap looks
large in every one of these comparisons, but the evidence for it (beyond
descriptive effect size) is weak.

Family D's "GAT vs GCN (primary)" comparison shows the same pattern: g=
-0.79 (borderline large) with a bootstrap CI excluding zero, yet Phase
04's corrected p=0.362 (not significant). See Limitations below for why
these two readings can legitimately disagree at n=5.

### The one comparison where effect size and correction agree

Family C (the n=30 extension) is the only comparison where a substantial
effect size (d=0.71, medium-to-large) coincides with a corrected p-value
that survives correction (p=0.0005) and a bootstrap CI that excludes zero
comfortably ([0.022, 0.066]). This is the single comparison in this
entire extension with both descriptive and inferential support.

## Statistical Analysis

This entire report *is* the statistical analysis for Phase 05's scope.
See Results above and Limitations below for how to reconcile the
bootstrap CI and corrected-p-value readings.

## Validation Checks

| Check | Result |
|---|---|
| Pairing independently re-verified for every comparison | PASS -- zero `[PAIRING MISMATCH]` messages printed across all 15 comparisons; each arm's seed list re-gathered from raw artifacts and compared element-for-element |
| Effect-size calculation matches hand-computed example | PASS -- `tests/test_effect_size.py` validates Cohen's d and Hedges' g against an independently-computed 5-pair textbook-style example |
| Bootstrap CI coverage behavior | PASS -- CI width confirmed to shrink substantially from n=5 to n=200 on synthetic data with a known true mean difference; the true value falls inside the CI at n=300 |
| Bootstrap CI reproducibility | PASS -- same seed produces identical CI bounds; different seeds produce (slightly) different bounds, confirming the seed argument is not a no-op |
| Pairing assumption not confused with unpaired | N/A for this phase's real data -- all 15 comparisons use the same paired design Phase 04 declared; `cohens_d_unpaired`/`bootstrap_ci_unpaired` exist and are unit-tested but not needed for any real comparison here |
| n matches Phase 04 exactly | PASS -- 0/15 mismatches on a direct merge |
| Corrected p-value matches Phase 04 exactly (never recomputed) | PASS -- 0/15 mismatches on a direct merge |
| Synthetic known-effect-size recovery | PASS -- both paired and unpaired Cohen's d recover a specified true effect size within 0.1 at large n |

Full detail in `docs/results/PHASE_05_TEST_REPORT.md`.

## Limitations

- **Bootstrap CIs at n=5 are coarse by construction**: with only 5 paired
  observations, there are at most C(9,4)=126 distinct possible bootstrap
  resample means, so the percentile CI is built from a discrete,
  relatively coarse empirical distribution -- not the smooth continuous
  approximation bootstrap CIs rely on at larger n. This is the likely
  reason some n=5 bootstrap CIs (e.g. Family D's "GAT vs GCN primary")
  exclude zero while the corresponding paired t-test's corrected p-value
  is not significant: the two methods make different distributional
  assumptions and can legitimately disagree at this sample size. Neither
  reading should be treated as more authoritative than the other without
  more seeds -- both are reported, deliberately, rather than picking
  the more favorable one.
- Hedges' g's small-sample correction (J=0.8 at n=5) only partially
  compensates for the known upward bias of Cohen's d at small n; even
  corrected, a single-digit-n effect size estimate carries substantial
  uncertainty of its own, which the CI column is meant to communicate --
  the point estimate alone should not be read as precise.
- Family D's pairing is weaker than A/B/C's (shared seed value, not shared
  model weights) -- its effect sizes/CIs are reported with the same
  methodology as the others but under a different, more tentative pairing
  justification, exactly as Phase 04 already flagged.

## Conclusion

Every comparison Phase 04 tested now has an effect size and a seed-level
95% CI. The central finding is a cautionary one: several severity-split
classical-vs-quantum comparisons and one cross-architecture comparison
show large nominal effect sizes that do not survive multiple-comparisons
correction -- exactly the gap between "looks like a big difference in 5
numbers" and "statistically supported" that this phase exists to make
visible. The one exception, where a substantial effect size and a
corrected significant p-value agree, is the separately-powered n=30
extension.

## Artifact References

- `experiments/effect_sizes/phase05_effect_sizes.csv`
- `experiments/significance/phase04_significance_tests.csv` (source of the corrected p-values)
- `src/scm_dataset/modeling/effect_size.py`
- `scripts/run_effect_sizes.py`
- `scripts/run_significance_tests.py` (source of the `FAMILIES` declaration this phase reuses)
