# Phase Sign-off -- Phase 05

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`.

## Phase ID

05

## Phase Objective

Compute an effect size and seed-level 95% confidence interval for every
comparison Phase 04 declared, reusing its exact family definitions and
pairing judgments, and pulling (not recomputing) its corrected p-values.

## Files Modified

- `docs/phases/GAT_GCN_EXTENSION_PLAN.md` (Phase 05 section appended)
- `prompts/RESEARCH_EXECUTION_STATUS.md`

## Files Created

- `src/scm_dataset/modeling/effect_size.py`
- `tests/test_effect_size.py`
- `scripts/run_effect_sizes.py`
- `docs/results/PHASE_05_EFFECT_SIZES_CONFIDENCE_INTERVALS_EXPERIMENT_REPORT.md`
- `docs/results/PHASE_05_TEST_REPORT.md`
- `docs/results/PHASE_05_SIGNOFF.md` (this file)

## Scripts Executed

```
python scripts/run_effect_sizes.py
pytest tests/ -q
```

## Tests Passed

13/13 new unit/synthetic tests, plus 3/3 real-data cross-checks against
Phase 04's output. Full suite: 393 passed, 0 failed. See
`docs/results/PHASE_05_TEST_REPORT.md`.

## Tests Failed

None.

## Artifacts Generated

- `experiments/effect_sizes/phase05_effect_sizes.csv` (15 rows, one per Phase 04 comparison)

## Research Findings

- **Several severity-split classical-vs-quantum comparisons show large
  nominal effect sizes (Hedges' g from 1.1 to 1.7) that do not survive
  Phase 04's multiple-comparisons correction** -- a clear, concrete
  illustration of why correction matters: a striking-looking 5-seed
  difference is not automatically statistically well-supported evidence.
- **The one comparison with both a substantial effect size and
  significance that survives correction is the separately-powered n=30
  extension** (Cohen's d=0.71, 95% CI [0.022, 0.066] excluding zero,
  corrected p=0.0005) -- this remains the single most defensible finding
  in the entire extension.
- **Bootstrap CIs at n=5 can disagree with the corresponding corrected
  t-test p-value** (e.g. Family D's "GAT vs GCN primary": CI excludes
  zero, corrected p=0.362) -- documented as a known limitation of
  small-sample bootstrap resampling (only ~126 distinct possible resample
  means at n=5), not resolved in favor of either reading.
- Pairing was independently re-verified (not assumed from Phase 04) for
  every one of the 15 comparisons, with zero mismatches.

## Outstanding Risks

- None of this phase's effect sizes/CIs have been reconciled with a
  bias-corrected or BCa bootstrap variant, which might narrow the
  disagreement noted above -- left as a possible refinement, not required
  by this phase's scope.
- Family D's weaker pairing justification (inherited from Phase 04)
  continues to apply to this phase's output for that family.

## Final Status

`COMPLETE`

Every comparison Phase 04 declared now has an effect size and CI,
computed with an explicitly re-verified pairing assumption, validated
against hand-computed and synthetic-ground-truth examples, and
cross-checked to match Phase 04's n and corrected p-values exactly.

## Approval to Proceed

`REQUIRED`

All of Phases 01-06 are now complete. Phase 07 (final results
consolidation) may begin once the user approves.
