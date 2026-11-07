# Test Report -- Phase 04: Multiple-Comparisons Correction

Filled per `prompts/templates/TEST_REPORT_TEMPLATE.md`.

| Test Name | Category | Expected Behavior | Actual Behavior | Status | Log Reference |
|---|---|---|---|---|---|
| `test_holm_bonferroni_matches_hand_computed_reference_example` | metric-validation | Matches the classic worked Holm example `[0.01..0.05] -> [0.05,0.08,0.09,0.09,0.09]` | Exact match | PASS | `tests/test_significance.py` |
| `test_bonferroni_matches_hand_computed_reference_example` | metric-validation | Matches `[0.05,0.10,0.15,0.20,0.25]` | Exact match | PASS | same |
| `test_holm_bonferroni_preserves_input_order_not_sorted_order` | unit | Shuffled input returns adjusted values in the same shuffled order | Confirmed | PASS | same |
| `test_holm_bonferroni_never_smaller_than_raw_pvalue` | property | adjusted >= raw for 200 random families | Confirmed, 0 violations | PASS | same |
| `test_bonferroni_never_smaller_than_raw_pvalue` | property | Same, for Bonferroni | Confirmed | PASS | same |
| `test_bonferroni_at_least_as_conservative_as_holm` | property | Bonferroni-adjusted >= Holm-adjusted for 100 random families | Confirmed | PASS | same |
| `test_family_size_one_is_a_near_noop` | edge-case | Family of size 1 returns the raw value unchanged | Confirmed | PASS | same |
| `test_family_of_identical_pvalues` | edge-case | 6 identical p=0.02 values -> all become 0.12 after monotonicity enforcement | Confirmed, hand-verified | PASS | same |
| `test_pvalue_exactly_at_conventional_threshold` | edge-case | p=0.05 x3 handled without error, adjusted correctly | Confirmed | PASS | same |
| `test_correction_output_capped_at_one` | edge-case | High raw p-values never produce an adjusted value > 1.0 | Confirmed | PASS | same |
| `test_family_size_matches_input_length` | data-validation | Output length always equals input length, for m in {1,2,5,10,30} | Confirmed | PASS | same |
| `test_paired_t_test_reproduces_n30_gat_comparison` | regression | Reproduces t=3.8849815656914197, p=0.0005462297452901521 from the real 30-seed arrays | Exact match | PASS | same -- resolves the provenance gap |
| `test_wilcoxon_reproduces_n30_gat_comparison` | regression | Reproduces W=68.0, p=0.0003800932317972183 | Exact match | PASS | same |
| `test_wilcoxon_matches_scipy_directly` | unit | Wrapper output matches calling `scipy.stats.wilcoxon` directly | Exact match | PASS | same |
| `test_welch_t_test_matches_scipy_directly` | unit | Wrapper output matches `scipy.stats.ttest_ind(equal_var=False)` directly | Exact match | PASS | same |
| Full regression suite | regression | No existing test broken | 380 passed, 0 failed (365 + 15 new) | PASS | `pytest tests/ -q` -> `380 passed, 9 warnings in 56.06s` |

## Real-data checks (not unit tests, but executed and verified this session)

- **Family membership correctness**: the `FAMILIES` dict in
  `scripts/run_significance_tests.py` is the single declaration read by
  the correction loop; the output CSV's `family`/`family_size` columns
  were inspected and match exactly (4 families, sizes 4/6/1/4 = 15 total
  rows) -- confirmed no comparison was silently dropped or duplicated.
- **n=30 provenance resolution**: independently recomputed from the raw,
  still-on-disk per-seed `metrics.json` files (not copied from the plan
  doc's prose) and found to match the plan doc's previously-untraceable
  figures exactly -- see the experiment report's "Critical provenance gap"
  section.

## Summary

- Total unit/regression tests: 15 (new, this phase) -- all passed.
- Full suite: 380 passed, 0 failed.
- Real-data checks: 2 -- both passed.
- Blocked / not run: 0.
