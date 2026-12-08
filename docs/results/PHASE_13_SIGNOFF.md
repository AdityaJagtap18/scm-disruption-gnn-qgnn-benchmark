# Phase Sign-off -- Phase 13 (Final)

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`.

## Phase ID

13

## Phase Objective

Determine whether, and under what conditions, running this project's
quantum head on an NVIDIA GPU via PennyLane is beneficial, using only
already-available hardware/software -- no new architecture, dataset, or
hyperparameter tuning, and no retraining of any existing model.

## Approval

The user approved the Discover/Audit-informed plan presented in this
session: (1) numerical-equivalence validation of `lightning.gpu` against
the project's actual `default.qubit`+`backprop` configuration, (2) an
honest scaling benchmark across qubit count and batch size (not assuming
a GPU speedup), (3) an investigation of whether a batching fix exists to
close any gap found, and (4) an honest close either way -- a validated
GPU config path, or a negative/explanatory finding, whichever the
evidence supported.

## Files Modified

None. No existing config, checkpoint, model, or result file was changed.

## Files Created

- `scripts/run_phase13_gpu_equivalence.py`
- `scripts/run_phase13_scaling_benchmark.py`
- `tests/test_phase13_gpu_equivalence.py`
- `docs/results/PHASE_13_PENNYLANE_GPU_REPORT.md`
- `docs/results/PHASE_13_TEST_REPORT.md`
- `docs/results/PHASE_13_SIGNOFF.md` (this file)

(`docs/results/GAT_GCN_FINAL_RESULTS.md` and
`prompts/RESEARCH_EXECUTION_STATUS.md` are updated immediately after this
sign-off, per the project's standard closing sequence.)

## Scripts Executed

```
python scripts/run_phase13_gpu_equivalence.py
python scripts/run_phase13_scaling_benchmark.py
pytest tests/ -q
```

## Tests Passed

4/4 new unit tests (numerical equivalence, one per supported ansatz,
float64, machine-precision tolerance), plus 5 real-data/environment
validation checks (GPU/plugin availability, backprop incompatibility,
native-batching absence via two independent methods, `default.qubit.
torch`'s nonexistence, benchmark-methodology correctness). Full suite:
436 passed, 0 failed (432 pre-existing + 4 new). See
`docs/results/PHASE_13_TEST_REPORT.md`.

## Tests Failed

None.

## Artifacts Generated

- `experiments/recalibration/phase13_scaling_benchmark.csv` (45 rows: 5
  qubit counts x 3 batch sizes x 3 devices).
- No model checkpoint was created, modified, or retrained. No existing
  artifact was changed.

## Research Findings

- `lightning.gpu`+`adjoint` is numerically equivalent to `default.
  qubit`+`backprop` (the configuration every prior phase actually trained
  with) on this project's exact circuit, to float64 machine precision,
  across all four supported ansatze.
- `lightning.gpu` is never faster than `default.qubit`+`backprop` for
  this project's circuit across the entire tested range (4-12 qubits,
  batch 1-256) -- between 1.6x and ~340x SLOWER, due to (a) per-call GPU
  kernel-launch/transfer latency exceeding this tiny circuit's CPU cost
  even at batch=1, and (b) the Lightning device family's lack of native
  input-batching, confirmed both empirically (near-linear-in-batch-size
  timing) and via PennyLane community/staff guidance.
- No batching fix exists in the installed PennyLane stack (0.45.1) that
  would close this gap; the one plugin that historically supported
  GPU-resident batched execution (`default.qubit.torch`) no longer
  exists in this version, confirmed directly.
- **Recommendation: do not adopt a GPU-backed PennyLane device for this
  project's quantum head at its current circuit size.** The existing
  `configs/qgnn_v4.yaml` configuration (`default.qubit`+`backprop`)
  remains the fastest validated option and was left unchanged.

## Outstanding Risks

- The scaling benchmark covers 4-12 qubits only; the regime where
  `default.qubit`'s exact dense-statevector simulation is expected to
  eventually become memory/compute-bound (commonly cited as >20-25
  qubits) was not tested, since it is far outside this project's current
  or planned circuit size. No claim is made about GPU benefit in that
  regime.
- This phase's PennyLane-version-specific findings (no native batching,
  `default.qubit.torch`'s nonexistence) could change in a future
  PennyLane release; this report does not claim otherwise and is scoped
  to the versions installed in this environment.
- Only `quantum/circuit.py`'s four ansatze were benchmarked;
  `qgnn.py`'s and `qgnn_v3.py`'s separately hand-rolled circuits were not
  directly tested, though they use the same underlying `qml.device`/
  `diff_method` mechanism.

## Final Status

`COMPLETE`

The approved investigation was carried out in full: numerical
equivalence was validated (not assumed), a scaling benchmark was run
across qubit count and batch size rather than assuming a result, a
genuine attempt was made to find a batching fix (two independent lines
of evidence, both negative), and the phase closes on an honest
negative/explanatory finding with a clear recommendation, consistent
with this project's established practice (Phase 09) of closing on
negative findings rather than forcing a positive result. No new
training, architecture, dataset, or hyperparameter tuning was
introduced; no existing artifact was modified.

## Approval to Proceed

`REQUIRED`

Phase 14 (NVIDIA CUDA-Q technology assessment) is next in the extended
roadmap and requires separate explicit approval before any work begins.
Phase 13's finding (GPU simulation does not help at this project's
current circuit scale via PennyLane-Lightning-GPU) is directly relevant
context for scoping Phase 14's assessment of CUDA-Q as an alternative
technology.
