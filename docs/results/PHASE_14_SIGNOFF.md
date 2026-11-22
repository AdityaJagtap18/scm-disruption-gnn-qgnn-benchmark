# Phase Sign-off -- Phase 14 (Final)

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`.

## Phase ID

14

## Phase Objective

Assess NVIDIA's CUDA-Q SDK as a possible alternative to the PennyLane
stack evaluated (and rejected at this project's scale) in Phase 13,
using hands-on verification rather than documentation alone.

## Approval

The user approved the Discover/Audit-informed plan presented in this
session: (1) document CUDA-Q installation/compatibility findings, (2) a
forward-pass timing comparison against Phase 13's benchmark grid, (3) an
explicitly-labeled estimate (not a measurement) of parameter-shift
gradient cost at this project's actual parameter count, and (4) a clear
recommendation based on the evidence gathered.

## Files Modified

None. No existing config, checkpoint, model, or result file was changed.

## Files Created

- `scripts/run_phase14_cudaq_benchmark.py`
- `tests/test_phase14_cudaq_benchmark.py`
- `docs/results/PHASE_14_CUDAQ_TECHNOLOGY_ASSESSMENT.md`
- `docs/results/PHASE_14_TEST_REPORT.md`
- `docs/results/PHASE_14_SIGNOFF.md` (this file)

(`docs/results/GAT_GCN_FINAL_RESULTS.md` and
`prompts/RESEARCH_EXECUTION_STATUS.md` are updated immediately after this
sign-off, per the project's standard closing sequence.)

## Scripts Executed

```
python scripts/run_phase14_cudaq_benchmark.py   # run in an isolated venv with cudaq installed
pytest tests/ -q                                 # run in this project's own venv
```

`cudaq` was never installed into this project's own `.venv`; all CUDA-Q
code ran in a separate, throwaway virtual environment created and
destroyed for this phase.

## Tests Passed

1 new smoke test (skipped in this project's own environment by design,
confirmed to actually pass against a real `cudaq` installation in the
isolated assessment venv), plus 6 real-data/environment validation
checks (deprecation redirect, GPU target execution, gradient API
introspection, `default.qubit.torch` nonexistence carried over from
Phase 13, benchmark-contamination detection and correction, benchmark
methodology fix). Full suite: 437 total (436 pre-existing + 1 new),
436 passed, 1 skipped, 0 failed. See
`docs/results/PHASE_14_TEST_REPORT.md`.

## Tests Failed

None.

## Artifacts Generated

- `experiments/recalibration/phase14_cudaq_benchmark.csv` (30 rows: 5
  qubit counts x 2 targets x 3 batch sizes).
- No model checkpoint was created, modified, or retrained. No existing
  artifact was changed.

## Research Findings

- CUDA-Q (`cudaq` 0.17.0) installs and runs correctly on this project's
  GPU; the deprecated `cuda-quantum` PyPI package explicitly redirects
  installers to it.
- CUDA-Q's forward-pass per-call overhead at this project's circuit size
  is lower than PennyLane's `lightning.gpu` (~0.6-1.0 ms/call vs. an
  implied ~11 ms/call from Phase 13's data) -- a genuinely more favorable
  data point than Phase 13's PennyLane finding.
- That advantage does not survive gradient computation: CUDA-Q has no
  PyTorch-native, backprop/adjoint-equivalent gradient method, only
  methods whose cost scales with parameter count (confirmed by direct
  introspection of `cudaq.gradients`). An explicitly-labeled estimate
  (not a measurement -- no gradient bridge was built) projects a full
  training step at ~4.4x more expensive than even the already-rejected
  `lightning.gpu`, at this project's actual parameter count (42
  differentiable parameters).
- CUDA-Q's dedicated "Circuit Batching" feature parallelizes across
  multiple GPUs/QPUs (not within one GPU call) and does not apply on
  this project's single-GPU machine.
- **Recommendation: do not adopt CUDA-Q for this project.** The existing
  `default.qubit`+`backprop` configuration, already confirmed fastest in
  Phase 13, remains unchanged.

## Outstanding Risks

- The core gradient-cost comparison (Section 5 of the experiment report)
  is an estimate derived from measured forward-pass timing and
  documented parameter-shift mechanics, not a measurement of a working
  implementation -- a real implementation could differ, though the
  mechanism (O(n_params) scaling vs. PennyLane's adjoint) is a structural
  property of the gradient method, not an implementation detail likely
  to change the qualitative conclusion.
- CUDA-Q's `qpp-cpu` target's timing data was too noisy to trust for any
  specific numeric claim in this phase and was excluded from analysis
  beyond being retained in the raw CSV.
- As in Phase 13, no claim is made about CUDA-Q's behavior at
  substantially larger qubit counts or multi-GPU configurations, since
  neither applies to this project's current or planned scope.

## Final Status

`COMPLETE`

The approved investigation was carried out in full, entirely in an
isolated environment that never touched this project's own `.venv` or
any existing file. A benchmark-contamination incident (three concurrent
processes competing for one GPU) was caught mid-phase via direct process
inspection, the contaminated data was discarded without being reported,
and the benchmark was re-run cleanly -- consistent with this project's
standard of not reporting numbers that cannot be trusted. The phase
closes on a negative/explanatory finding with a clear recommendation,
consistent with Phase 09's and Phase 13's precedent. No new training,
architecture, dataset, or hyperparameter tuning was introduced; no
existing artifact was modified.

## Approval to Proceed

`REQUIRED`

Phase 15 (cross-backend comparative evaluation) is next in the extended
roadmap and requires separate explicit approval before any work begins.
Phases 13 and 14 together now provide two independently-evaluated
negative findings (PennyLane-Lightning-GPU and CUDA-Q) for Phase 15 to
draw on when deciding what, if anything, remains to compare.
