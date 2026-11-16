# Test Report -- Phase 08: Quantum Advantage Validation

Filled per `prompts/templates/TEST_REPORT_TEMPLATE.md`.

| Test Name | Category | Expected Behavior | Actual Behavior | Status | Log Reference |
|---|---|---|---|---|---|
| `test_median_iqr_matches_hand_computed_example` | metric-validation | `[1..9]` median/Q1/Q3/IQR match exact hand-computed positions | Exact match | PASS | `tests/test_effect_size.py` |
| `test_paired_median_iqr_reports_all_three_distributions` | unit | Reports arm_a/arm_b/diff median-IQR correctly for a known constant-offset pair | Confirmed (diff IQR=0 for a constant +2 offset) | PASS | same |
| `test_jackknife_full_sample_value_matches_plain_mean` | metric-validation | Full-sample jackknife value equals a plain `mean(b-a)` computed independently | Exact match (atol 1e-9) | PASS | same |
| `test_jackknife_detects_a_planted_influential_outlier` | synthetic ground truth | A single planted outlier is correctly identified as most influential by index | Confirmed | PASS | same |
| `test_jackknife_no_sign_flip_for_a_large_consistent_effect` | synthetic ground truth | A large, consistent effect (signal >> noise) shows no sign flip under LOO | Confirmed | PASS | same |
| `test_jackknife_sign_flip_detected_for_a_planted_borderline_case` | synthetic ground truth | A planted borderline case (one point driving the only positive mean) correctly flags a sign flip at the right index | Confirmed | PASS | same |
| Full regression suite | regression | No existing test broken by the new effect_size.py functions | 399 passed, 0 failed (393 + 6 new) | PASS | `pytest tests/ -q` -> `399 passed, 9 warnings in 509.39s` |

## Real-data checks (executed this session, not unit tests)

- **GraphSAGE rerun exact-match verification**: all 5 seeds, both arms
  (classical and quantum), PR-AUC compared programmatically between the
  2026-09-14 historical batch and the new Phase 08 rerun -- 10/10 exact
  matches (Python `==` on the raw floats, not rounded).
- **n=30 provenance re-confirmation**: artifact counts (60 run
  directories), config consistency (1 distinct base config, 1 distinct
  quantum-circuit config across all 30 quantum runs), and checkpoint
  pairing (0/30 mismatches) all verified programmatically this session,
  independent of the equivalent check Phase 04 performed.
- **Family-A-value cross-check**: Phase 08's pulled GAT/GCN 5-seed
  mean/raw-p values match Phase 04's own CSV exactly (same source data,
  same computation functions) -- confirmed by direct comparison of the
  printed values against `experiments/significance/phase04_significance_tests.csv`.

## Summary

- Unit/synthetic tests (new, this phase): 6 -- all passed.
- Full suite: 399 passed, 0 failed.
- Real-data checks: 3 -- all passed.
- Blocked / not run: 0.
- No acceptance criterion failed during this phase; nothing required
  documenting-without-fixing per the approved scope's instruction.
