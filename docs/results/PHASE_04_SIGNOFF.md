# Phase Sign-off -- Phase 04

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`.

## Phase ID

04

## Phase Objective

Audit every significance claim made across this extension, group
comparisons into explicitly pre-declared families, and apply
Holm-Bonferroni (primary) and Bonferroni (reference) correction -- while
first resolving the untraceable provenance of the existing n=30 GAT
comparison's p-values.

## Files Modified

- `docs/phases/GAT_GCN_EXTENSION_PLAN.md` (Phase 04 section appended)
- `prompts/RESEARCH_EXECUTION_STATUS.md`

## Files Created

- `src/scm_dataset/modeling/significance.py`
- `tests/test_significance.py`
- `scripts/run_significance_tests.py`
- `docs/results/PHASE_04_MULTIPLE_COMPARISONS_EXPERIMENT_REPORT.md`
- `docs/results/PHASE_04_TEST_REPORT.md`
- `docs/results/PHASE_04_SIGNOFF.md` (this file)

## Scripts Executed

```
python scripts/run_significance_tests.py
pytest tests/ -q
```

## Tests Passed

15/15 new unit/regression tests. Full suite: 380 passed, 0 failed. See
`docs/results/PHASE_04_TEST_REPORT.md`.

## Tests Failed

None.

## Artifacts Generated

- `experiments/significance/phase04_significance_tests.csv` (15 rows across 4 families)

## Research Findings

- **Resolved the n=30 GAT comparison's provenance gap**: no committed
  script existed, but the raw per-seed artifacts did, and recomputing from
  them reproduces the plan doc's exact previously-unverifiable p=0.0005/
  p=0.0004 figures. Now a committed, regression-tested script.
- **Most apparent severity-split significance does not survive
  correction**: 4/6 raw comparisons in Family B had p<0.05; only 1
  survives Holm-Bonferroni correction (GraphSAGE's historical ROC-AUC
  comparison, adjusted p=0.049) -- and that is the lower-confidence-tier
  row, not a GAT/GCN result. No GAT or GCN severity comparison survives
  correction.
- **No comparison in Family A (primary, standard protocol) or Family D
  (cross-architecture ranking) reaches significance**, before or after
  correction -- consistent with this project's own power analysis showing
  the standard 5-seed protocol is underpowered for effects this size.
- **The n=30 extended comparison (Family C) is the one genuinely robust
  result in this study** -- deliberately run at higher power after the
  5-seed pilot was inconclusive, and the only comparison surviving
  correction trivially (family size 1).

## Outstanding Risks

- Family D's pairing (shared seed value, not shared weights) is weaker
  than A/B/C's -- Phase 05 should make this same judgment explicitly, not
  silently assume stronger pairing.
- F1/precision/recall and Phase 02/03's comparisons (RQ3 linear-probe,
  calibration-correction) were not included in any family -- out of this
  phase's declared scope, flagged as a limitation, not silently omitted.

## Final Status

`COMPLETE`

The provenance gap is resolved with a committed, regression-tested
reproduction. Every comparison family was declared before any p-value was
computed. Holm-Bonferroni and Bonferroni corrections are independently
validated against hand-computed references and applied per family, never
globally. Every result is traceable to a specific source artifact.

## Approval to Proceed

`REQUIRED`

Phase 05 remains available to start next, reusing this phase's family
definitions and pairing judgments per its own prompt's instruction. Phase
07 still needs Phase 05 complete too.
