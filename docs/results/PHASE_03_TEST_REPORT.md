# Test Report -- Phase 03: Calibration and Post-hoc Recalibration

Filled per `prompts/templates/TEST_REPORT_TEMPLATE.md`.

| Test Name | Category | Expected Behavior | Actual Behavior | Status | Log Reference |
|---|---|---|---|---|---|
| `test_temperature_scaling_is_noop_at_t_equals_1` | unit | T=1 exactly recovers original probabilities | Exact match (atol 1e-9) | PASS | `tests/test_recalibration.py` |
| `test_temperature_scaling_recovers_known_temperature` | unit | Fitting+applying never increases NLL vs. raw | Confirmed | PASS | same |
| `test_temperature_scaling_preserves_rank_order_and_roc_auc` | unit | ROC-AUC and argsort order unchanged after temperature scaling | Exact match | PASS | same |
| `test_platt_scaling_matches_sklearn_sigmoid_calibration_predict_exactly` | regression | `fit_platt_scaling`/`apply_platt_scaling` reproduce `_SigmoidCalibration.predict` exactly, accounting for its negated sign convention | Exact match (atol 1e-9) | PASS | same -- locks in the sign-convention bug fix |
| `test_platt_scaling_preserves_rank_order_when_slope_positive` | unit | ROC-AUC unchanged when fitted `a > 0` | Confirmed, `a` was positive | PASS | same |
| `test_platt_scaling_recovers_better_calibration_than_raw` | unit | Platt-scaled Brier <= raw Brier on a known-miscalibrated synthetic set | Confirmed | PASS | same |
| `test_probability_outputs_always_valid` | data-validation | All outputs in [0,1], finite, for both methods across several temperatures | Confirmed | PASS | same |
| `test_temperature_scaling_handles_degenerate_constant_predictions_without_crashing` | edge-case | All-identical validation predictions don't crash or diverge the optimizer | Confirmed, T finite, output stays 0.5 | PASS | same |
| `test_temperature_scaling_handles_near_degenerate_extreme_probabilities` | edge-case | Probabilities at 1e-10/1-1e-10 don't produce NaN/Inf | Confirmed | PASS | same |
| `test_clipping_does_not_create_artificial_ties_among_real_extreme_probabilities` | regression | 8 distinct extreme probabilities (down to 1e-39) stay distinct after `logit()` | Confirmed, all 8 distinct | PASS | same -- locks in the epsilon-tightening bug fix |
| `test_recalibration_preserves_roc_auc_on_real_extreme_probability_distribution` | regression | A synthetic dataset mimicking the real extreme-probability distribution preserves ROC-AUC exactly after both transforms | Confirmed exact match | PASS | same |
| `test_brier_and_ece_match_hand_computed_closed_form_example` | metric-validation | Brier/ECE match an independently hand-computed 4-point example | Exact match (atol 1e-9) | PASS | same |
| `test_severe_class_imbalance_matching_severity_split_positive_rate` | edge-case | Fitting succeeds (finite outputs) at the real severity-split positive rate (0.0736) | Confirmed | PASS | same |
| Full regression suite | regression | No existing test broken | 365 passed, 0 failed (352 + 13 new) | PASS | `pytest tests/ -q` -> `365 passed, 9 warnings in 53.81s` |
| ROC-AUC invariance on all 45 real runs | leakage-check / correctness | `max(abs(roc_auc_raw - roc_auc_recalibrated)) == 0.0` for both methods | Confirmed exactly 0.0 for both, after the epsilon fix | PASS | ad hoc script, this session |
| Validation-split size matches Phase 01's known count | data-validation | `n_validation == 2400` for every one of 45 runs | Confirmed | PASS | ad hoc script, this session |
| No NaN in any real-run output | data-validation | Zero NaN across all numeric columns, 45 rows | Confirmed | PASS | ad hoc script, this session |

## Two bugs found during this phase, both fixed and regression-tested

1. **Clipping epsilon too coarse** (`1e-6` -> `1e-300` for the input, plus
   output logit clipped to `[-700, 700]`): real model probabilities on
   this project's severity test split go as low as ~1e-39; the original
   epsilon collapsed many distinct extreme predictions into ties, which
   changed ROC-AUC after a transform that must be exactly rank-preserving.
   Caught by running the real recalibration script before writing this
   report, not by the unit tests alone (the unit tests needed updating
   with a realistic-extremity case afterward to actually catch it going
   forward -- see `test_clipping_does_not_create_artificial_ties_among_real_extreme_probabilities`
   and `test_recalibration_preserves_roc_auc_on_real_extreme_probability_distribution`).
2. **sklearn's `_SigmoidCalibration.predict` sign convention**
   (`sigmoid(-(a_*T+b_))`, not `sigmoid(a_*T+b_)`): caught immediately by
   a unit test (`test_platt_scaling_preserves_rank_order_when_slope_positive`)
   before any real data was touched.

## Summary

- Total unit/regression tests: 13 (new, this phase) -- all passed.
- Full suite: 365 passed, 0 failed.
- Ad hoc validation checks on real data: 3 -- all passed.
- Blocked / not run: 0.
