# Phase Sign-off -- Phase 15 (Final)

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`. Phase 15 is
the final phase of the extended roadmap (Phases 08-15).

## Phase ID

15

## Phase Objective

Consolidate Phase 13's and Phase 14's separately-gathered quantum-
circuit backend findings into one cross-backend table, run one
additional lightweight numerical sanity check not covered by either
phase individually, and state one unified final recommendation --
closing the Phase 13-15 GPU/quantum-simulation investigation sub-arc.

## Approval

The user approved the plan presented in this session, including the
explicit scoping note that no detailed Phase 15 prompt file exists in
this repository and that this phase was therefore read as a
consolidation phase for Phases 13-14 (the same role Phase 07 played for
Phases 00-06), given Phase 15's one-line roadmap title and position.

## Files Modified

None. No existing config, checkpoint, model, or result file was changed.

## Files Created

- `scripts/run_phase15_cross_backend_consolidation.py`
- `scripts/run_phase15_cudaq_cross_target_check.py`
- `tests/test_phase15_cudaq_cross_target.py`
- `docs/results/PHASE_15_CROSS_BACKEND_COMPARATIVE_EVALUATION.md`
- `docs/results/PHASE_15_TEST_REPORT.md`
- `docs/results/PHASE_15_SIGNOFF.md` (this file)

(`docs/results/GAT_GCN_FINAL_RESULTS.md` and
`prompts/RESEARCH_EXECUTION_STATUS.md` are updated immediately after this
sign-off, per the project's standard closing sequence.)

## Scripts Executed

```
python scripts/run_phase15_cross_backend_consolidation.py   # reads existing Phase 13/14 CSVs only
python scripts/run_phase15_cudaq_cross_target_check.py       # run in an isolated venv with cudaq installed
pytest tests/ -q                                              # run in this project's own venv
```

`cudaq` was never installed into this project's own `.venv`; the
cross-target check ran in a separate, throwaway virtual environment
created and destroyed for this phase, confirmed to be the only relevant
process running at the time (no repeat of Phase 14's contamination
incident).

## Tests Passed

1 new smoke/numerical test (skipped in this project's own environment by
design, confirmed passing against a real `cudaq` installation), plus 4
real-data/environment validation checks (consolidation-table
traceability, cross-target numerical agreement, contamination-free
execution confirmed by process inspection, estimate-restatement
consistency). Full suite: 437 total (436 pre-existing + 1 new), 436
passed, 2 skipped (this phase's test plus Phase 14's, both `cudaq`-
dependent), 0 failed. See `docs/results/PHASE_15_TEST_REPORT.md`.

## Tests Failed

None.

## Artifacts Generated

- `experiments/recalibration/phase15_cross_backend_table.csv` (105
  rows, consolidating Phase 13's 45 measured rows, Phase 14's 30
  measured rows, and 30 restated-as-estimate rows derived from Phase
  14's own projection).
- No model checkpoint was created, modified, or retrained. No existing
  artifact was changed.

## Research Findings

- `default.qubit`+`backprop` is confirmed the fastest backend across
  every PennyLane and CUDA-Q configuration examined across Phases
  13-15, by 1.6x to nearly three orders of magnitude depending on
  comparison.
- CUDA-Q's own `nvidia` and `qpp-cpu` targets agree numerically with
  each other to ~3e-7 on this project's actual circuit, consistent with
  their documented fp32/fp64 precision difference -- CUDA-Q is
  internally self-consistent, independent of the decision not to adopt
  it.
- **The Phase 13-15 investigation closes with one unified
  recommendation: keep the existing `default.qubit`+`backprop`
  configuration.** No project file needs to change as a result, and no
  further GPU/quantum-simulator-backend work is recommended unless this
  project's circuit scale changes substantially or a new SDK emerges
  with both native input-batching and a PyTorch-compatible
  backprop/adjoint-equivalent gradient method -- neither of which exists
  in the software examined across these three phases.

## Outstanding Risks

- This phase's recommendation rests on Phases 13-14's own measurements
  and estimates; no new independent benchmarking of the core comparison
  was performed here (by design -- Section 1 of the experiment report).
- The CUDA-Q cross-target check establishes internal self-consistency
  only, not cross-SDK (CUDA-Q vs. PennyLane) numerical equivalence --
  judged sufficient given neither SDK is being adopted, but noted as a
  narrower claim than a full cross-SDK check would be.
- As with Phases 13-14, no claim is made about any backend's behavior
  outside the qubit-count/batch-size ranges actually tested, or in a
  multi-GPU configuration this project does not have.

## Final Status

`COMPLETE`

The approved consolidation was carried out in full: a read-only
cross-backend table built from Phases 13-14's existing data, one
additional lightweight numerical check run cleanly (confirmed free of
the contamination that affected Phase 14's benchmark), and a single
unified recommendation stated clearly, distinguishing measured from
estimated figures throughout. No new training, architecture, dataset,
or hyperparameter tuning was introduced; no existing artifact was
modified. This closes the Phase 13-15 GPU/quantum-simulation
investigation sub-arc, and with it, the full extended roadmap
(Phases 08-15).

## Approval to Proceed

Not applicable -- Phase 15 is the final phase of the extended roadmap
(Phases 08-15) as currently defined in
`prompts/RESEARCH_EXECUTION_STATUS.md`. Any further phase would require
a new master-prompt extension and separate explicit approval, as this
roadmap's own phase-gating rules require for any phase not already
listed.
