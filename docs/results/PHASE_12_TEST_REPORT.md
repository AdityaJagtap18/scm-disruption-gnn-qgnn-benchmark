# Phase 12 Test Report -- Calibration and Risk Prioritization

## Unit tests

`tests/test_calibration_analysis.py` -- 9 new tests validating
`src/scm_dataset/modeling/calibration_analysis.py` against hand-derived
examples, per the user's explicit safeguard.

```
tests/test_calibration_analysis.py::test_calibration_by_group_matches_hand_computed_brier_per_group PASSED
tests/test_calibration_analysis.py::test_calibration_by_group_flags_small_groups PASSED
tests/test_calibration_analysis.py::test_calibration_by_group_reports_all_groups_present PASSED
tests/test_calibration_analysis.py::test_spearman_ranking_correlation_perfect_for_identical_order PASSED
tests/test_calibration_analysis.py::test_spearman_ranking_correlation_perfect_negative_for_reversed_order PASSED
tests/test_calibration_analysis.py::test_spearman_ranking_correlation_preserved_under_monotonic_transform PASSED
tests/test_calibration_analysis.py::test_spearman_ranking_correlation_mismatched_lengths_raises PASSED
tests/test_calibration_analysis.py::test_spearman_ranking_correlation_too_few_points_returns_none PASSED
tests/test_calibration_analysis.py::test_spearman_ranking_correlation_near_zero_for_unrelated_arrays PASSED

9 passed
```

- `test_calibration_by_group_matches_hand_computed_brier_per_group`:
  reuses the Brier=0.085 hand-computed reference example from
  `tests/test_recalibration.py` for one group, plus an all-correct
  (Brier=0.0) second group; verifies `n_examples`/`n_positive` per group.
- `test_calibration_by_group_flags_small_groups`: a 5-row group (below
  `SMALL_GROUP_THRESHOLD=30`) and a 50-row group, confirms
  `small_group_warning` is `True`/`False` respectively.
- `test_calibration_by_group_reports_all_groups_present`: confirms no
  group is silently dropped.
- `test_spearman_ranking_correlation_*`: identical order -> r=1.0;
  reversed order -> r=-1.0; a monotonic (temperature-scaling-like)
  transform of an array against itself -> r=1.0 (the module's own
  documented property); mismatched lengths raise `ValueError`; a single
  point returns `None` rather than a spurious correlation; two
  independent random permutations give |r| < 0.3.

One test-code fix during development: `test_calibration_by_group_flags_
small_groups` initially failed on `assert np.True_ is True` (a pandas/
numpy `np.bool_` is not a Python `bool`, so `is True` fails even when the
value is correct) -- fixed by wrapping with `bool(...)`. This was a test-
code issue only; the production logic (`n < SMALL_GROUP_THRESHOLD`) was
correct throughout and required no change.

## Full regression suite

```
cd /home/aditya/Desktop/MtechProjectWork && source .venv/bin/activate && python -m pytest tests/ -q
...
432 passed, 9 warnings in 53.59s
```

423 pre-existing tests (unchanged from Phase 11's close) + 9 new = 432, 0
failures. Run both before and after all Phase 12 orchestration scripts
executed, confirming no existing artifact or test was disturbed by this
phase's work.

## Real-data validation checks (not pytest, but evidence gathered and
recorded per the "independently validated" requirement)

1. **Row-count / leakage check, Item 1 (primary-split recalibration):**
   every one of the 55 rows in
   `experiments/recalibration/phase12_primary_recalibration.csv` shows
   `n_validation=4500`, `n_test=3600` -- the known, previously-verified
   primary-split validation/test sizes (18600/4500/3600 train/val/test).
   No run was skipped for a degenerate split.
2. **Row-count check, Item 2 (severity-grouped calibration):** per
   (dataset, encoder, arm, seed), the sum of `n_examples` across severity
   groups equals 11100 for every seed43 row and 10500 for every seed44
   row -- matching each dataset's known severity-test size (seed43's
   11,100-row severity-test size is the same figure Phase 10 already
   confirmed; seed44's 10,500 follows from its own severity split, not
   independently re-verified here beyond this internal consistency
   check).
3. **Row-set alignment check, Item 4a (across-seed ranking stability):**
   before computing each seed-pair's Spearman correlation, the two runs'
   test-split (supplier_id, time) pairs are asserted equal; confirmed
   identical for all 220 seed-pair rows (no row-set mismatch was logged).
   A direct check (`pandas.DataFrame.equals` on sorted (supplier_id,
   time) columns, run interactively before writing the orchestration
   script) confirmed this for a GAT primary-split pair (seed42 vs.
   seed45, n=3600, exact match) as the basis for trusting the alignment
   used throughout.
4. **Monotonicity check, Item 4c (before/after recalibration):** Spearman
   r = 1.0 (min = 1.0) for every one of 220 rows, both temperature- and
   Platt-scaled, across every dataset/split/encoder/arm/seed combination
   -- an empirical confirmation (not just the theoretical property) that
   `recalibration.py`'s transforms, as actually implemented and applied
   here, never reorder predictions on any run tested.
5. **Distinguishing calibration from ranking (explicit safeguard):**
   Items 1-3 (calibration: Brier/ECE) and Item 4 (ranking: Spearman) are
   computed by entirely separate functions
   (`calibration_by_group`/`compute_calibration` vs.
   `spearman_ranking_correlation`) and reported in separate tables/files
   throughout the report and the underlying CSVs -- no function or table
   in this phase combines the two.

## Tests failed

None, in the final state (one test-code fix during development, not a
production-code defect, documented above).

## Files created this phase

- `src/scm_dataset/modeling/calibration_analysis.py`
- `tests/test_calibration_analysis.py`
- `scripts/run_recalibration_primary.py`
- `scripts/run_phase12_severity_calibration.py`
- `scripts/run_phase12_calibration_transfer.py`
- `scripts/run_phase12_ranking_stability.py`
- `scripts/run_phase12_consolidated_operational_metrics.py`
- `docs/results/PHASE_12_CALIBRATION_AND_RISK_PRIORITIZATION.md`
- `docs/results/PHASE_12_TEST_REPORT.md` (this file)
- `docs/results/PHASE_12_SIGNOFF.md`
- `experiments/recalibration/phase12_primary_recalibration.csv` (55 rows)
- `experiments/recalibration/phase12_severity_grouped_calibration.csv` (110 rows)
- `experiments/recalibration/phase12_calibration_transfer.csv` (80 rows)
- `experiments/recalibration/phase12_ranking_stability_across_seeds.csv` (220 rows)
- `experiments/recalibration/phase12_ranking_stability_across_splits.csv` (55 rows)
- `experiments/recalibration/phase12_ranking_stability_before_after_recal.csv` (220 rows)
- `experiments/recalibration/phase12_consolidated_operational_metrics.csv` (50 rows)

No existing file (Phase 03's `phase03_severity_recalibration.csv`, Phase
10's `experiments/phase10/*`, or any run directory's own saved outputs)
was modified or overwritten.
