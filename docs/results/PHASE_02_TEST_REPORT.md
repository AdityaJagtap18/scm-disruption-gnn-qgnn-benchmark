# Test Report -- Phase 02: Linear-Probe RQ3 for GAT/GCN

Filled per `prompts/templates/TEST_REPORT_TEMPLATE.md`.

| Test Name | Category | Expected Behavior | Actual Behavior | Status | Log Reference |
|---|---|---|---|---|---|
| Full regression suite, post-edit | regression | `scripts/run_phase4_stage1_diagnostics.py`'s generalization does not break any existing test | 352 passed, 0 failed | PASS | `pytest tests/ -q` -> `352 passed, 9 warnings in 54.05s` |
| Encoder frozen during probe fitting | leakage-check | `load_v4_prepared`'s internal assertion (`all(not p.requires_grad for p in encoder.parameters())`) holds | No `AssertionError` raised across 20 seed/split/encoder combinations (2 encoders x 2 splits x 5 seeds) | PASS | both `--encoder gat`/`gcn --tracks a1` runs completed with exit code 0 |
| Embedding dimension correct | data-validation | Extracted embedding has 128 columns (matching `hidden_dim: 128` in both `configs/gat.yaml`/`gcn.yaml`) | Confirmed: `X_test.shape[1] == 128` | PASS | ad hoc script, this session |
| No test-set leakage in probe fitting | leakage-check | `run_track_a1` calls `.fit()` only on `to_xy(v4prepared, "train")`; test rows only reach `.predict_proba` | Confirmed by reading `run_track_a1`'s source (lines 136-150) | PASS | code read, Step A |
| Label alignment vs. Phase 01 | data-validation | This phase's severity test labels match Phase 01's GAT severity seed-42 `predictions.csv` test rows exactly | 0/11,100 mismatches | PASS | ad hoc script, this session |
| Repeatability (full pipeline) | reproducibility | Rerunning embedding extraction + all 4 probes for the same seed/encoder/split twice produces identical PR-AUC | Identical to 6 decimal places for all 4 models, both runs | PASS | ad hoc script output: `run 0` == `run 1` exactly |
| Probe test set row-identical to competing heads | leakage-check / data-validation | Same (supplier_id, time) key set as Phase 01's GAT severity seed-42 test predictions | Set equality confirmed: both 11,100 rows, identical key sets | PASS | ad hoc script, this session |
| Feature-scaling leakage | leakage-check | If any scaler were used, it must be fit train-only | N/A -- no scaler is used by any of the 4 classifiers (verified by reading `build_a1_models`: none constructs a `StandardScaler`/`Pipeline`) | N/A (no violation possible) | code read, Step A |

## Summary

- Total tests/checks: 8 -- 7 PASS, 1 N/A (no violation possible, by construction).
- Full suite regression: 352 passed, 0 failed.
- Blocked / not run: 0.
