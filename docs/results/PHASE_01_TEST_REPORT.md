# Test Report -- Phase 01: GAT/GCN Severity and OOD Evaluation

Filled per `prompts/templates/TEST_REPORT_TEMPLATE.md`.

| Test Name | Category | Expected Behavior | Actual Behavior | Status | Log Reference |
|---|---|---|---|---|---|
| `test_severity_split_matches_reconstruction_from_raw_events` | data-validation | On-disk `severity_split.csv` train/test label for every period matches a from-scratch reconstruction from raw `events.csv` via `load_period_severity` | Zero mismatches across all 104 periods | PASS | `tests/test_severity_split_verification.py`; `pytest tests/test_severity_split_verification.py -v` -> `3 passed` |
| `test_severity_split_is_not_equivalent_to_temporal_split` | leakage-check | Severity split's test periods differ from temporal split's test periods; agreement well below 95% | Confirmed distinct partitions | PASS | same run |
| `test_severity_test_periods_have_strictly_higher_severity_than_train` | data-validation | Every train period has max active severity <=3; every test period >3 | Confirmed for all periods | PASS | same run |
| Full regression suite | regression | No existing test broken by this phase's addition | 352 passed, 0 failed (349 previously claimed + 3 new) | PASS | `pytest tests/ -q` -> `352 passed, 9 warnings in 56.26s` |
| GAT own-head metric cross-check (seed 42, test split) | metric-validation | `average_precision_score`/`roc_auc_score`/`brier_score_loss` on raw `predictions.csv` match saved `metrics.json` within 1e-6 | pr_auc, roc_auc, brier_score all exact matches | PASS | ad hoc script, output: `pr_auc: recomputed=0.451211 saved=0.451211 OK` etc. |
| GCN own-head metric cross-check (seed 42, test split) | metric-validation | same | exact matches | PASS | same script run |
| GAT matched-classical metric cross-check (seed 42, test split) | metric-validation | same | exact matches | PASS | same script run |
| GAT quantum head metric cross-check (seed 42, test split) | metric-validation | same | exact matches | PASS | same script run |
| Split time-period leakage check (GAT seed 42) | leakage-check | Zero overlap in `time` values between train/validation/test in `predictions.csv` | 0/0/0 overlap confirmed pairwise across all three splits | PASS | ad hoc script: `train vs validation time overlap: 0`, etc. |
| Threshold-selection code-path check | leakage-check | `select_threshold` is called only with validation-split arrays inside `evaluate_experiment` | Confirmed by reading `src/scm_dataset/modeling/evaluate.py:281-288`; test rows only reach `_finalize_evaluation` after the threshold is fixed | PASS | code read, not executable test (no dynamic threshold selection occurs for these configs since `threshold.policy: fixed`) |
| Reproducibility rerun (GAT severity seed 42) | reproducibility | Independent rerun with the same seed under the determinism fix produces bit-identical model weights, training history, and test metrics | `model.pt` md5 identical (`dbe9c9af33bd44aea8c2e76f8453d726`), `training_history.csv` byte-identical (`diff` empty), `metrics.json` test-split section byte-identical | PASS | `python scripts/run_graphsage_experiment.py --config configs/gat_severity.yaml --seeds 42` (second run), followed by `diff`/`md5sum` comparison against the original seed-42 run |

## Per-test detail (for the three new committed tests)

### `test_severity_split_matches_reconstruction_from_raw_events`
- **Category**: data-validation
- **Expected behavior**: on-disk severity labels match independent reconstruction from raw event windows.
- **Actual behavior**: matched exactly, zero mismatches.
- **Status**: PASS
- **Relevant logs**: `tests/test_severity_split_verification.py::test_severity_split_matches_reconstruction_from_raw_events PASSED`

### `test_severity_split_is_not_equivalent_to_temporal_split`
- **Category**: leakage-check (distinguishing split strategies)
- **Expected behavior**: severity split's test-period set differs from the temporal split's, with agreement well under 95%.
- **Actual behavior**: confirmed distinct.
- **Status**: PASS
- **Relevant logs**: `tests/test_severity_split_verification.py::test_severity_split_is_not_equivalent_to_temporal_split PASSED`

### `test_severity_test_periods_have_strictly_higher_severity_than_train`
- **Category**: data-validation
- **Expected behavior**: train max severity <=3 < test min severity, strictly.
- **Actual behavior**: confirmed (train max =3, test min =4, matching the `severity_split`'s own `train_max_severity=3` threshold).
- **Status**: PASS
- **Relevant logs**: `tests/test_severity_split_verification.py::test_severity_test_periods_have_strictly_higher_severity_than_train PASSED`

## Summary

- Total tests (new, this phase): 3 -- all passed.
- Full suite: 352 passed, 0 failed.
- Ad hoc validation checks (metric cross-check, leakage check, reproducibility rerun): 7 -- all passed.
- Blocked / not run: 0.
