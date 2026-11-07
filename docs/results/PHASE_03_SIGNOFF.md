# Phase Sign-off -- Phase 03

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`.

## Phase ID

03

## Phase Objective

Determine whether the classical-vs-quantum calibration gap observed in
Phase 01 can be corrected using simple post-hoc recalibration (temperature
scaling, Platt scaling), fit on validation predictions only and never
retraining anything.

## Files Modified

- `docs/phases/GAT_GCN_EXTENSION_PLAN.md` (Phase 03 section appended)
- `prompts/RESEARCH_EXECUTION_STATUS.md`

## Files Created

- `src/scm_dataset/modeling/recalibration.py`
- `tests/test_recalibration.py`
- `scripts/run_recalibration.py`
- `docs/results/PHASE_03_CALIBRATION_RECALIBRATION_EXPERIMENT_REPORT.md`
- `docs/results/PHASE_03_TEST_REPORT.md`
- `docs/results/PHASE_03_SIGNOFF.md` (this file)

## Scripts Executed

```
python scripts/run_recalibration.py
pytest tests/ -q
```

Plus ad hoc verification scripts (not committed): ROC-AUC invariance check
across all 45 real runs, validation-split-size check, NaN check.

## Tests Passed

13/13 new unit/regression tests, plus 3/3 ad hoc real-data checks. Full
suite: 365 passed, 0 failed. See `docs/results/PHASE_03_TEST_REPORT.md`.

## Tests Failed

None in the final state. Two implementation bugs were found and fixed
during this phase (clipping epsilon too coarse; sklearn's
`_SigmoidCalibration` sign convention) -- both are documented in the test
report and locked in by dedicated regression tests, not silently patched.

## Artifacts Generated

- `experiments/recalibration/phase03_severity_recalibration.csv` (45 rows: 9 encoder/arm combinations x 5 seeds, before/after Brier/ECE/ROC-AUC, fitted parameters)

## Research Findings

- **Platt scaling (2 free parameters) nearly closes the entire
  classical-vs-quantum calibration gap** under severity/OOD, for all three
  encoders tested: the raw ECE gap (quantum head minus own classical head)
  of 0.22-0.25 shrinks to 0.001-0.006 after Platt scaling.
- **Temperature scaling (1 free parameter) is insufficient** -- it
  improves calibration but leaves the quantum heads 2-4x worse than the
  classical heads even after correction, and its fit hits the search
  bound in 18% of runs (concentrated in the worse-calibrated arms).
- Both transforms are confirmed exactly rank-preserving (ROC-AUC
  unchanged) on all 45 real runs, as required -- this took fixing a real
  numerical bug first (see below).
- **The quantum heads' fitted Platt slope is large and highly unstable
  across seeds** (std larger than the mean, in two of three encoders) --
  the correction's average effect is a clean, real result, but its
  per-seed stability is not, and this should temper any "calibration is a
  solved problem for the quantum head" reading.
- Two real implementation bugs were found and fixed while building this
  phase's own tooling (not in any upstream model code): a too-coarse
  probability-clipping epsilon that broke rank-preservation on this
  project's own real extreme-probability predictions, and sklearn's
  `_SigmoidCalibration` sign convention. Both are now regression-tested.

## Outstanding Risks

- The two GraphSAGE matched-classical-control/quantum-head context rows
  are historical and not independently reconfirmed under the determinism
  fix -- do not cite them with the same confidence as the GAT/GCN rows or
  the GraphSAGE own-head row in Phase 07's consolidation.
- No significance test applied to any before/after difference -- Phase
  04/05's job before any claim here is treated as statistically
  established.
- The Platt-scaling slope instability for quantum heads (noted above) is
  itself worth a dedicated look if time allows, though it is out of this
  phase's required scope.

## Final Status

`COMPLETE`

The required calibration-correction methods were implemented, applied
correctly (validation-only fitting, confirmed by exact split-size checks),
independently validated (hand-computed Brier/ECE example, rank-preservation
confirmed on real data after fixing two real bugs), and compared
before/after with appropriate limitations stated.

## Approval to Proceed

`REQUIRED`

Phases 04 and 05 remain available to start next; 07 still needs both of
those complete.
