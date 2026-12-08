# Test Report -- Phase 10: Representation Robustness

Filled per `prompts/templates/TEST_REPORT_TEMPLATE.md`.

| Test Name | Category | Expected Behavior | Actual Behavior | Status | Log Reference |
|---|---|---|---|---|---|
| `test_embedding_l2_norms_matches_hand_computed_example` | metric-validation | `[[3,4],[0,0],[1,1]]` -> norms `[5, 0, sqrt(2)]` | Exact match | PASS | `tests/test_representation_analysis.py` |
| `test_normalized_centroid_distance_matches_hand_derived_example` | metric-validation | Matches an independently-spelled-out pooled-variance computation | Exact match (atol 1e-9) | PASS | same |
| `test_normalized_centroid_distance_returns_none_for_zero_variance` | edge-case | Identical embeddings in both classes return `None`, not a division error | Confirmed | PASS | same |
| `test_normalized_centroid_distance_returns_none_for_too_few_examples` | edge-case | A class with 1 example (variance undefined) returns `None` | Confirmed | PASS | same |
| `test_normalized_centroid_distance_class_imbalance_weighting` | unit (class-imbalance requirement) | Pooled variance is weighted toward the larger class's own variance via `(n-1)` weighting, not a naive unweighted average | Confirmed, both the weighting direction and the exact resulting value | PASS | same |
| `test_normalized_centroid_distance_large_for_well_separated_clusters` | synthetic ground truth | Well-separated clusters give a large value; closer clusters give a smaller one | Confirmed, ordering correct | PASS | same |
| `test_embedding_distribution_shift_is_small_for_identical_distributions` | synthetic ground truth | Same generating distribution -> small shift value | Confirmed | PASS | same |
| `test_embedding_distribution_shift_is_large_for_shifted_distributions` | synthetic ground truth | Shifted distributions -> large shift value | Confirmed | PASS | same |
| `test_embedding_distribution_shift_returns_none_for_zero_variance` | edge-case | Identical, zero-variance groups return `None` | Confirmed | PASS | same |
| `test_shift_and_separability_are_independent_functions_not_interchangeable` | unit (separate-reporting requirement) | The two statistics are separate, independently-callable functions, not an alias of one another | Confirmed | PASS | same |
| `test_severity_grouped_separability_hand_computed` | metric-validation (caught a real detail during development) | A fully-overlapping severity group returns `NaN` (not a crash) once stored in the output DataFrame | Initial test asserted `is None`; failed because pandas stores `None` as `NaN` in a float column; fixed to check `pd.isna(...)`, and the function's own docstring was updated to document this explicitly for future readers | PASS (after fix) | same |
| Full regression suite | regression | No existing test broken | 420 passed, 0 failed (409 + 11 new) | PASS | `pytest tests/ -q` -> `420 passed, 9 warnings in 54.36s` |

## Leakage-check evidence (Workstream C, real-data check, not a unit test)

`experiments/phase10/phase10_workstream_c_leakage_evidence.csv`, for
every one of 10 encoder/seed combinations (GAT/GCN x seeds 42-46):

- `n_fit_rows = 13,200` exactly, every row -- matching the severity
  split's independently-confirmed train count (Phase 01) exactly. The
  probe `.fit()` call never receives more rows than this.
- `n_eval_rows = 11,100` exactly, every row -- matching the severity
  split's independently-confirmed test count exactly.
- `n_eval_rows_clean = 9,300` exactly, every row -- `11,100 - 1,800`,
  confirming the overlap-window exclusion removed exactly the expected
  count.

## Preprocessing-fit check (real-data check)

Confirmed by code inspection of `load_cross_split_prepared`
(`scripts/run_phase10_representation_analysis.py`): the `FeaturePreprocessor`
is loaded via `FeaturePreprocessor.load(...)` from the **primary**
checkpoint's saved `preprocessing/` directory and never refit -- the same
`prepare_frozen_encoder_input` function Phase 02 already used unmodified,
not a new, parallel implementation.

## Temporal-overlap disclosure check (real-data check)

Confirmed directly from `data/benchmark/scm_v1_black_swan_seed43/splits/{temporal,severity}_split.csv`:
primary-train spans `t=0-72`; severity-test spans `t=67-103`; overlap
`t=67-72` = 1,800 of 11,100 severity-test rows (16.2%) -- computed
programmatically, not estimated.

## Summary

- Unit/synthetic tests (new, this phase): 11 -- all passed (1 required a
  test-assumption fix, not a production-code defect, documented above).
- Full suite: 420 passed, 0 failed.
- Real-data checks: 3 -- all passed (leakage evidence, preprocessing-fit
  source confirmation, temporal-overlap quantification).
- Blocked / not run: 0. No new training was executed.
