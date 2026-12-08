# Test Report -- Phase 06: GraphSAGE Historical Reproducibility

Filled per `prompts/templates/TEST_REPORT_TEMPLATE.md`.

| Test Name | Category | Expected Behavior | Actual Behavior | Status | Log Reference |
|---|---|---|---|---|---|
| Config consistency (primary) | data-validation | Current `configs/graphsage.yaml` functionally identical to the historical run's saved `config.yaml` | Identical except comments/formatting; no field-level functional difference | PASS | `diff` output, this session |
| Config consistency (severity) | data-validation | Same, for `configs/graphsage_severity.yaml` | Identical except comments/formatting and two confirmed-dead fields | PASS | `diff` output + grep confirming `severity_train_max`/`scenario_test_event_types` unused anywhere in `config.py`/`pipeline.py` |
| Historical source correctly identified | data-validation | Per-seed PR-AUC values in `QGNN_V4_CLASSICAL_BASELINE.md` match exactly one run directory per seed | Exact match found for all 5 primary seeds and all 5 severity seeds | PASS | ad hoc script matching per-seed PR-AUC to run directories |
| Reproducibility, primary split, all 5 seeds | reproducibility | New run's `model.pt` bit-identical (md5) to historical run's `model.pt`, for each seed | All 5 seeds: md5 match = True | PASS | ad hoc script output, this session |
| Reproducibility, severity split, all 5 seeds | reproducibility | Same, severity split | All 5 seeds: md5 match = True | PASS | ad hoc script output, this session |
| Metric exact-match, primary split | metric-validation | New run's PR-AUC equals historical PR-AUC to floating-point precision | diff = 0.00e+00 for all 5 seeds | PASS | same script |
| Metric exact-match, severity split | metric-validation | Same, severity split | diff = 0.00e+00 for all 5 seeds | PASS | same script |
| Aggregate mean/std exact-match | metric-validation | Multi-seed summary JSON's mean/std match `QGNN_V4_CLASSICAL_BASELINE.md`'s stated values | Primary: 0.8070+/-0.0655 / 0.9871+/-0.0083 exact. Severity: 0.4487+/-0.0131 / 0.7275+/-0.0156 exact | PASS | `experiments/classical_gnn/multiseed_summary_seeds_42-43-44-45-46.json`, `multiseed_summary_severity_seeds_42-43-44-45-46.json` |
| No forward-pass code change since historical runs | regression | `graphsage.py`'s forward/encode logic unchanged between the commit predating this extension and now | Confirmed via `git diff 780187b -- src/scm_dataset/modeling/graphsage.py`: only a `**_ignored` kwarg and docstring added, no logic change | PASS | `git diff` output, this session |
| 0.8478 severity batch confirmed as artifact, not a competing valid result | data-validation | The discarded batch's seed-42 PR-AUC (0.8593) should NOT match the now-confirmed-correct value (0.4430) | Confirmed mismatch -- the discarded batch remains discarded, not revived | PASS | Phase 01's and this phase's comparisons agree |

## Summary

- Total tests/checks: 10 -- all passed.
- Blocked / not run: 0.
- No new committed test file was needed for this phase -- all checks were
  one-off reproducibility comparisons against existing artifacts, not
  reusable assertions about ongoing code behavior (unlike Phase 01's
  committed `test_severity_split_verification.py`, which guards an
  invariant that could silently break later).
