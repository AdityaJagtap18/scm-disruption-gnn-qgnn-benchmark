# Test Report -- Phase 11: Dataset and Generalization Robustness (Workstreams D, B, and A)

Filled per `prompts/templates/TEST_REPORT_TEMPLATE.md`.

| Test Name | Category | Expected Behavior | Actual Behavior | Status | Log Reference |
|---|---|---|---|---|---|
| `test_severity_split_t3_matches_on_disk_file_exactly` | regression / metric-validation | The in-memory `severity_split(train_max_severity=3)` reconstruction matches the on-disk `severity_split.csv` with zero mismatches, validating the reconstruction approach before trusting other thresholds | Confirmed, 0/104 mismatches | PASS | `tests/test_severity_threshold_sensitivity.py` |
| `test_severity_thresholds_2_3_4_produce_identical_period_split` | data-validation (core Workstream B finding) | `severity_split` at T=2, 3, 4 produces byte-identical period assignment, given this dataset's events have no severity in `(2,4]` | Confirmed identical at all three thresholds; also asserts the severity-gap precondition explicitly so a future change to `events.csv` would fail loudly, not silently | PASS | same |
| `test_per_event_train_test_coverage_identical_across_thresholds` | data-validation | Per-event train/test period-overlap counts are identical across T=2, 3, 4, and exactly 4 of 6 events overlap the test window at every threshold | Confirmed | PASS | same |
| Full regression suite | regression | No existing test broken; no on-disk data file modified | 423 passed, 0 failed (420 + 3 new) | PASS | `pytest tests/ -q` -> `423 passed, 9 warnings in 53.34s` |

## Real-data checks (executed this session, not unit tests)

- **Workstream D survey**: 7 candidate datasets checked via web search
  (`WebSearch` tool), each assessed for real-vs-simulated origin, graph
  structure, native disruption label, scale, and license status; results
  explicitly split into "verified" (confirmed to exist with the stated
  properties via a cited source) and "potential" (named but not
  individually assessed) categories, per instruction.
- **seed44 event composition**: directly inspected
  (`data/benchmark/scm_v1_black_swan_seed44/events/events.csv`) --
  9 events, severities `{1,2,2,3,3,3,3,3,4}`, including a `natural_disaster`
  event type absent from seed43. An initial transcription error (miscounting
  the severity-2/severity-3 events) was caught and corrected by
  re-reading the raw CSV directly before finalizing the report.
- **Orphaned artifact check**: `data/processed/dataco_graph{,_base,_enriched}.pt`
  confirmed gitignored, untracked, with zero referencing script or
  documentation anywhere in the repository (including git history) --
  explicitly not cited as prior validation.

## Workstream A checks (seed44 training, executed after the decision above)

- **Pre-training split-integrity validation**: `severity_split.csv` and
  `temporal_split.csv` for seed44 both reconstructed in-memory from raw
  `events.csv` and matched the on-disk files with 0/104 mismatches each,
  before any config pointed at this dataset.
- **Config-diff check**: `configs/{gat,gcn}[_severity]_seed44.yaml`
  diffed against their seed43 counterparts -- only `dataset.dataset_id`
  differs; no hyperparameter changed.
- **Leakage check**: zero train/validation/test time-period overlap
  confirmed for every one of the 4 new configurations (same check used
  throughout this extension).
- **Artifact completeness**: all 20 approved runs (2 encoders x 2 splits
  x 5 seeds) produced complete `metrics.json`/`predictions.csv`/
  `calibration.json` and a `multiseed_summary_*.json`; 0 missing.
- **Full regression suite, post-training**: 423 passed, 0 failed --
  unchanged from before Workstream A (no new production code was added
  for this workstream, only configs and run artifacts).

## Summary

- Unit/regression tests (new, this phase): 3 -- all passed.
- Full suite: 423 passed, 0 failed (both before and after Workstream A's
  training, confirming no regression).
- Real-data checks: 3 (Workstreams D/B) + 4 (Workstream A) = 7 -- all
  passed (1 required a correction, caught before finalizing the report,
  not a code defect).
- Blocked / not run: 0. No on-disk benchmark file (`events.csv`, any
  `*_split.csv`, or any label) was modified or regenerated, for either
  dataset.
