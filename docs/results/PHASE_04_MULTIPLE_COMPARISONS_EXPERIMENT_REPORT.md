# Experiment Report -- Phase 04: Multiple-Comparisons Correction

Filled per `prompts/templates/EXPERIMENT_REPORT_TEMPLATE.md`, executed per
`prompts/phases/04_MULTIPLE_COMPARISONS.md`.

## Experiment ID

PHASE04-MULTIPLE-COMPARISONS-CORRECTION

## Research Question

Which of this extension's apparent "X beats Y" differences (Phases 01, 02,
06, and the pre-existing n=30 GAT comparison) survive correction for
testing many hypotheses, and what is each comparison's traceable raw test
and comparison family?

## Hypothesis

None pre-registered for most comparisons -- this phase is explicitly about
*correcting* post hoc comparisons, not testing a new directional
hypothesis. The one comparison that was genuinely pre-registered in a
narrow sense is Family C (the n=30 extension), which the extension plan
describes as deliberately run to get more power after Family A's 5-seed
pilot was inconclusive -- documented as a replication/extension, not an
independent new test.

## Critical provenance gap -- resolved

`docs/phases/GAT_GCN_EXTENSION_PLAN.md` reported a paired t-test (p=0.0005)
and Wilcoxon test (p=0.0004) for an n=30 GAT classical-vs-quantum primary
comparison, despite Phase 00's audit finding no committed script producing
these numbers anywhere in the repo (confirmed again at the start of this
phase: `grep` for `wilcoxon|ttest_rel|ttest_ind` across the **entire**
repository, not just `scripts/`/`src/`, found zero `.py`/`.ipynb` hits
outside this phase's own new files).
`docs/results/QGNN_V4_LIMITATIONS.md` independently confirms no formal
significance test had ever been run in this project before.

**Resolution**: the raw per-seed artifacts the plan doc's numbers must
have come from are still on disk
(`experiments/qgnn_v4/20261030T041*_gat_primary_gat_{matched_classical,quantum}_seed{42-46}`
plus `experiments/qgnn_v4/*_gat_primary_ext_all_gat_{matched_classical,quantum}_seed{47-71}`,
30 seeds total). Pulling PR-AUC from each run's `metrics.json` and running
`scipy.stats.ttest_rel`/`wilcoxon` on the resulting 30-element paired
arrays reproduces **exactly** the previously-untraceable figures: paired
t-test t=3.8849815656914197, p=0.0005462297452901521 (matches "p=0.0005");
Wilcoxon W=68.0, p=0.0003800932317972183 (matches "p=0.0004"). This is now
a committed, rerunnable script (`scripts/run_significance_tests.py`,
Family C) and a regression test
(`tests/test_significance.py::test_paired_t_test_reproduces_n30_gat_comparison`,
`test_wilcoxon_reproduces_n30_gat_comparison`) locking in these exact
values against the real source data, not a hardcoded guess.

## Comparison families (declared before computing any correction)

| Family | Scope | Pairing | Confirmatory/Exploratory |
|---|---|---|---|
| A | RQ2 classical-vs-quantum, primary split, standard 5-seed protocol (GAT, GCN x PR-AUC, ROC-AUC) | Strong (shared frozen encoder checkpoint per seed) | Confirmatory |
| B | RQ2 classical-vs-quantum, severity split, standard 5-seed protocol (GAT, GCN, GraphSAGE-historical x PR-AUC, ROC-AUC) | Strong | Confirmatory |
| C | RQ2 classical-vs-quantum, GAT primary, extended n=30 protocol | Strong | Confirmatory power follow-up to one specific Family A row -- not independent of it |
| D | RQ1 cross-architecture ranking (3 pairwise comparisons x primary/severity, PR-AUC) | Weak (shared seed value and data split only, not shared weights) | Confirmatory for RQ1 as a research question; the specific pairwise/metric breakdown is exploratory |

Rationale: A and B are separated because they test the same RQ2 hypothesis
under two different, substantively different experimental conditions
(in-distribution vs. OOD) -- lumping them together would treat "does the
quantum head help on clean data" and "does it help under distribution
shift" as the same question, which they are not. C is isolated because it
is a different sampling protocol (n=30, not the project's standard n=5)
testing the *same specific hypothesis* as one Family A row with far more
power -- correcting it alongside Family A would double-count that
hypothesis in two different-sized tests. D is its own family because it
answers a different research question (RQ1, encoder ranking) with weaker
pairing than A/B/C's strong within-architecture pairing.

## Dataset and Split

Same datasets/splits as Phases 01, 02, 06. No new experiments were run --
every value is pulled from already-saved `metrics.json` files.

## Model Configuration

N/A -- no models trained. Statistical test configuration: paired t-test
(`scipy.stats.ttest_rel`) and Wilcoxon signed-rank
(`scipy.stats.wilcoxon`), both wrapped (not reimplemented) in the new
`src/scm_dataset/modeling/significance.py`.

## Random Seeds

Reuses the exact seeds already used by Phases 01/02/06 (42-46 for the
standard protocol; 42-71 for Family C). No new randomness introduced by
this phase's own code (Holm-Bonferroni/Bonferroni are deterministic given
input p-values).

## Implementation Details

- Files created:
  - `src/scm_dataset/modeling/significance.py` -- `paired_t_test`,
    `wilcoxon_signed_rank`, `welch_t_test` (wrappers), plus
    `holm_bonferroni_correction`/`bonferroni_correction` (implemented
    directly rather than adding a `statsmodels` dependency for two
    short, independently-verifiable algorithms).
  - `tests/test_significance.py` -- 15 tests (see Test Report).
  - `scripts/run_significance_tests.py` -- declares the 4 families above
    and runs every comparison + correction.
  - This report, `docs/results/PHASE_04_TEST_REPORT.md`,
    `docs/results/PHASE_04_SIGNOFF.md`.
- No production model code touched.

## Evaluation Methodology

- Command executed: `python scripts/run_significance_tests.py`
- Correction applied **per family**, never globally across all 15
  comparisons at once -- each family's `holm_bonferroni_correction`/
  `bonferroni_correction` call only sees that family's own raw p-values.
- Family membership and comparison list are declared as a static Python
  data structure (`FAMILIES` dict) read directly by the correction loop --
  not hand-typed twice, so the corrected family size always matches what
  was actually tested.

## Results

Full table: `experiments/significance/phase04_significance_tests.csv` (15
rows). Paired t-test raw and Holm/Bonferroni-adjusted p-values:

| Family | Comparison | Metric | n | raw p (t-test) | Holm-adjusted | Bonferroni-adjusted |
|---|---|---|---:|---:|---:|---:|
| A | GAT: matched-classical vs quantum (primary) | PR-AUC | 5 | 0.346 | 1.000 | 1.000 |
| A | GAT: matched-classical vs quantum (primary) | ROC-AUC | 5 | 0.294 | 1.000 | 1.000 |
| A | GCN: matched-classical vs quantum (primary) | PR-AUC | 5 | 0.988 | 1.000 | 1.000 |
| A | GCN: matched-classical vs quantum (primary) | ROC-AUC | 5 | 0.550 | 1.000 | 1.000 |
| B | GAT: matched-classical vs quantum (severity) | PR-AUC | 5 | 0.286 | 0.332 | 1.000 |
| B | GAT: matched-classical vs quantum (severity) | ROC-AUC | 5 | 0.166 | 0.332 | 0.997 |
| B | GCN: matched-classical vs quantum (severity) | PR-AUC | 5 | 0.027 | 0.110 | 0.164 |
| B | GCN: matched-classical vs quantum (severity) | ROC-AUC | 5 | 0.019 | 0.094 | 0.113 |
| B | GraphSAGE (historical): matched-classical vs quantum (severity) | PR-AUC | 5 | 0.034 | 0.110 | 0.204 |
| B | GraphSAGE (historical): matched-classical vs quantum (severity) | ROC-AUC | 5 | **0.008** | **0.049** | 0.049 |
| C | GAT: matched-classical vs quantum (primary, extended n=30) | PR-AUC | 30 | **0.0005** | **0.0005** | 0.0005 |
| D | GraphSAGE vs GAT (own head, primary) | PR-AUC | 5 | 0.149 | 0.446 | 0.595 |
| D | GraphSAGE vs GCN (own head, primary) | PR-AUC | 5 | 0.695 | 1.000 | 1.000 |
| D | GAT vs GCN (own head, primary) | PR-AUC | 5 | 0.091 | 0.362 | 0.362 |
| D | GAT vs GCN (own head, severity) | PR-AUC | 5 | 0.865 | 1.000 | 1.000 |

(Bold = survives Holm correction at alpha=0.05.)

### Key finding: most apparent severity-split significance does not survive correction

Before correction, 4 of Family B's 6 comparisons had raw p < 0.05 (GCN
PR-AUC, GCN ROC-AUC, GraphSAGE PR-AUC, GraphSAGE ROC-AUC) -- a naive reading
would call several classical-vs-quantum gaps "significant." After
Holm-Bonferroni correction within the family, only **one** survives:
GraphSAGE's historical ROC-AUC comparison (adjusted p=0.049, just inside
alpha=0.05) -- and that is precisely the lower-confidence-tier comparison
(historical, not reconfirmed by Phase 06 under the determinism fix). None
of the GAT/GCN severity comparisons survive. Family A (primary, standard
protocol) and Family D (cross-architecture) show no significant
comparisons either before or after correction.

### Family C: the one robust result in this entire study

The n=30 extended comparison (Family C) remains significant after
correction trivially (family size 1: Holm-adjusted = raw = 0.0005). This
is the only comparison in this whole extension run at sufficient power to
produce a result this project's own pre-study power simulation (noted in
`docs/phases/GAT_GCN_EXTENSION_PLAN.md`) predicted would need ~n=30 to
detect reliably. Every other comparison in this report used the project's
standard n=5 protocol, which the same power simulation predicted gives
only ~15% power for an effect this size -- consistent with why so few of
them reach significance even before correction.

## Statistical Analysis

This entire report *is* the statistical analysis for Phase 04's scope. See
Results above.

## Validation Checks

| Check | Result |
|---|---|
| Adjusted p-values validated against independently calculated reference | PASS -- `holm_bonferroni_correction`/`bonferroni_correction` match a hand-computed classic worked example exactly (`tests/test_significance.py`) |
| Adjusted p-values never smaller than raw | PASS -- property-tested over 200+ random families for each method |
| Bonferroni at least as conservative as Holm | PASS -- property-tested over 100 random families |
| Family size matches documented count | PASS -- `FAMILIES` dict is the single source of truth the script iterates; output `family_size` column matches `len(family_rows)` exactly for all 15 rows |
| Edge cases (family size 1, identical p-values, p at threshold) | PASS -- unit-tested |
| Correct comparisons grouped together | PASS -- family membership is a static declaration read once, not hand-typed twice; verified by inspecting the output CSV's `family` column against `FAMILIES`' keys |
| n=30 GAT comparison reproduces exactly | PASS -- regression-tested to the previously-unverifiable p=0.0005/0.0004 figures |

Full detail in `docs/results/PHASE_04_TEST_REPORT.md`.

## Limitations

- Family D's pairing is weaker than A/B/C's (shared seed value and data
  split, not shared model weights) -- the paired test is still used
  (consistent with this project's "same 5 seeds for every config"
  protocol being designed to enable this), but the interpretation should
  weight this appropriately; Phase 05 will need to make the same
  pairing-strength judgment explicitly for its effect-size work.
- Only PR-AUC and (for Families A/B) ROC-AUC were tested -- F1/precision/
  recall were not included in these families to keep the family sizes
  interpretable; a future phase could add them as additional families if
  needed.
- This phase does not retest Phase 02's RQ3 (linear-probe-vs-head) or
  Phase 03's calibration-correction comparisons for significance -- those
  remain descriptive per their own phase reports. Extending this module to
  them is straightforward but out of this phase's declared scope (Phases
  01/06's RQ1/RQ2 comparisons and the n=30 GAT comparison were the
  explicitly named target).

## Conclusion

Correcting for multiple comparisons substantially changes the honest
picture of this extension's results: most of the apparent classical-vs-
quantum calibration/performance gaps under severity/OOD do not survive
Holm-Bonferroni correction, and the one comparison that does is the
lower-confidence historical GraphSAGE row, not a GAT/GCN result. The only
genuinely robust finding across this entire study is the n=30 extended GAT
primary-split comparison -- which was deliberately run at higher power
specifically because the standard 5-seed protocol is underpowered for
effects this size. This is not a negative outcome for the project: it is
exactly the kind of correction this phase exists to surface before any
paper-facing claim is made.

## Artifact References

- `experiments/significance/phase04_significance_tests.csv`
- `src/scm_dataset/modeling/significance.py`
- `scripts/run_significance_tests.py`
- `experiments/qgnn_v4/20261030T041*_{gat,gcn}_primary_{gat,gcn}_{matched_classical,quantum}_seed<N>/metrics.json`
- `experiments/qgnn_v4/202611*_{gat,gcn}_severity_{gat,gcn}_{matched_classical,quantum}_seed<N>/metrics.json`
- `experiments/qgnn_v4/20260914T142*_severity_{matched_classical,quantum}_seed<N>/metrics.json` (historical, lower-confidence)
- `experiments/qgnn_v4/*_gat_primary_ext_all_gat_{matched_classical,quantum}_seed<N>/metrics.json` (n=30 extension)
- `experiments/classical_gnn/{20261030T0*,202611*,20261107T0*}_{gat,gcn,hetero_graphsage}[_severity]_seed<N>/metrics.json`
