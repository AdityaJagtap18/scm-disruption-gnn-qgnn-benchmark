# Test Report -- Phase 09: Early Disruption Detection (Workstreams A & D)

Filled per `prompts/templates/TEST_REPORT_TEMPLATE.md`.

| Test Name | Category | Expected Behavior | Actual Behavior | Status | Log Reference |
|---|---|---|---|---|---|
| `test_precision_at_recall_matches_hand_derived_point` | metric-validation | Matches a hand-derived operating point, independently cross-checked against `sklearn.metrics.precision_recall_curve`'s own output | Exact match (atol 1e-3) | PASS | `tests/test_early_warning_metrics.py` |
| `test_precision_at_recall_at_full_recall` | metric-validation | Same, at `target_recall=1.0` | Exact match | PASS | same |
| `test_recall_at_precision_matches_hand_derived_point` | metric-validation | Matches a hand-derived operating point | Exact match | PASS | same |
| `test_recall_at_precision_at_full_precision` | metric-validation | Same, at `target_precision=1.0` | Exact match | PASS | same |
| `test_precision_at_recall_returns_none_for_no_positives` | edge-case | Zero-positive input returns `None`, not a crash | Confirmed | PASS | same |
| `test_recall_at_precision_drives_to_zero_at_high_target_not_crash` | edge-case (caught a real test-design bug) | A target_precision near the base rate's max returns the trivial `0.0` recall point (sklearn's curve always includes it), not `None` | Initial test assumed `None`; failed; root cause diagnosed (sklearn's terminal `(1.0, 0.0)` point) and both the test and the function's docstring were corrected | PASS (after fix) | same |
| `test_recall_at_precision_returns_none_for_invalid_target_above_one` | edge-case | `target_precision > 1.0` (truly unreachable) returns `None` | Confirmed | PASS | same |
| `test_false_alarms_per_window_hand_computed` | metric-validation | Matches a hand-computed 2-window example exactly | Exact match | PASS | same |
| `test_false_alarms_per_window_counts_zero_false_alarm_windows` | edge-case | Windows with zero false alarms are counted as 0, not omitted | Confirmed | PASS | same |
| `test_false_alarms_per_window_respects_split_filter` | unit | Only the requested split's rows are counted | Confirmed | PASS | same |
| Full regression suite | regression | No existing test broken; `evaluate.py` untouched | 409 passed, 0 failed (399 + 10 new) | PASS | `pytest tests/ -q` -> `409 passed, 9 warnings in 53.44s` |

## Real-data checks (executed this session, not unit tests)

- **Fresh-onset/already-ongoing class distribution**: confirmed identical
  (817/84/733) across both encoders and all seeds examined, via direct
  computation using `evaluate.py::disruption_onset_breakdown` on existing
  `predictions.csv` files (function reused unmodified, as required).
- **Risk-probability separation**: computed directly from `predictions.csv`
  for a representative run; zero overlap between caught/missed
  distributions confirmed by comparing `max(missed)` against `min(caught)`.
- **Event-level root-cause tracing**: cross-checked against
  `events.csv`/`event_impact.csv`'s own `affected_suppliers`,
  `start_time`, `duration`, `recovery_delay`, `recovery_periods` fields;
  event windows computed with the same formula `_event_windows`/
  `load_period_severity` already use elsewhere in the repo (not a new,
  divergent definition).
- **Warning lead-time sample-size check**: confirmed only 11/46 raw
  onsets (dataset-wide) produced a non-null warning, all at exactly the
  maximum 4-period lead -- flagged explicitly as a small-sample caveat in
  the report rather than presented as a precise statistic.

## Summary

- Unit tests (new, this phase): 10 -- all passed (1 required a fix to
  the test's own assumption, documented above, not a bug in production
  code: `early_warning_metrics.py`'s behavior was correct and consistent
  with sklearn's own convention; the test's expectation was wrong).
- Full suite: 409 passed, 0 failed.
- Real-data checks: 4 -- all passed.
- Blocked / not run: 0. No new training was executed, per approved scope.
