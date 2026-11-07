# Test Report -- Phase 05: Effect Sizes and Confidence Intervals

Filled per `prompts/templates/TEST_REPORT_TEMPLATE.md`.

| Test Name | Category | Expected Behavior | Actual Behavior | Status | Log Reference |
|---|---|---|---|---|---|
| `test_cohens_d_paired_matches_hand_computed_example` | metric-validation | Matches an independently-spelled-out 5-pair textbook-style example | Exact match (atol 1e-9) | PASS | `tests/test_effect_size.py` |
| `test_hedges_g_correction_factor_matches_hand_computed_value` | metric-validation | J=0.8 for n=5 (df=4): `1 - 3/15` | Exact match | PASS | same |
| `test_hedges_g_paired_matches_hand_computed_example` | metric-validation | `d * J` matches the hand-computed value | Exact match | PASS | same |
| `test_effect_size_paired_uses_hedges_g_below_20_and_cohens_d_above` | unit | Dispatch switches from Hedges' g to Cohen's d at n=20 | Confirmed for n=5 and n=25 | PASS | same |
| `test_cohens_d_paired_zero_variance_returns_none` | edge-case | Zero-variance differences return `None`, not a division error | Confirmed | PASS | same |
| `test_cohens_d_paired_recovers_known_true_effect_size` | synthetic ground truth | Large-n estimate recovers a specified true `d` within 0.1 | Confirmed | PASS | same |
| `test_cohens_d_unpaired_recovers_known_true_effect_size` | synthetic ground truth | Same, unpaired variant | Confirmed | PASS | same |
| `test_cliffs_delta_is_one_when_b_always_greater` | unit | Returns exactly 1.0 when every b-value exceeds every a-value | Confirmed | PASS | same |
| `test_cliffs_delta_is_zero_for_identical_distributions` | unit | Returns ~0 for identical distributions | Confirmed | PASS | same |
| `test_bootstrap_ci_width_shrinks_with_more_samples` | coverage-behavior | CI width at n=200 < CI width at n=5, same underlying distribution | Confirmed | PASS | same |
| `test_bootstrap_ci_contains_true_mean_difference_at_large_n` | coverage-behavior | True mean difference falls inside the CI at n=300 | Confirmed | PASS | same |
| `test_bootstrap_ci_reproducible_with_same_seed` | reproducibility | Identical seed -> identical CI bounds | Confirmed exact match | PASS | same |
| `test_bootstrap_ci_differs_with_different_seed_for_small_n` | sanity | Different seeds produce different bounds (seed argument isn't a no-op) | Confirmed | PASS | same |
| Full regression suite | regression | No existing test broken | 393 passed, 0 failed (380 + 13 new) | PASS | `pytest tests/ -q` -> `393 passed, 9 warnings in 56.08s` |

## Real-data checks (executed this session, not unit tests)

- **Pairing re-verification**: `scripts/run_effect_sizes.py` independently
  re-gathers each arm's seed list from raw artifacts for all 15
  comparisons and asserts element-for-element equality before computing
  anything. Zero `[PAIRING MISMATCH]` messages printed.
- **n matches Phase 04 exactly**: direct merge of Phase 04's and Phase
  05's output CSVs on (family, comparison, metric) -- 0/15 mismatches on
  `n`.
- **Corrected p-value matches Phase 04 exactly**: same merge -- 0/15
  mismatches on `holm_adjusted_p_ttest`, confirming Phase 05 pulled
  (never recomputed) Phase 04's own value.

## Summary

- Total unit/synthetic tests: 13 (new, this phase) -- all passed.
- Full suite: 393 passed, 0 failed.
- Real-data checks: 3 -- all passed.
- Blocked / not run: 0.
