# Phase 15 Test Report -- Cross-Backend Comparative Evaluation

## Unit test

`tests/test_phase15_cudaq_cross_target.py` -- 1 new smoke/numerical
test, skipped (not failed) in this project's own environment since
`cudaq` is not one of its dependencies. Confirmed to actually PASS
against a real `cudaq` installation in the isolated assessment venv:

```
test_phase15_cudaq_cross_target.py::test_nvidia_and_qpp_cpu_targets_agree_within_fp32_precision PASSED
1 passed in 0.85s
```

In this project's own environment:

```
tests/test_phase15_cudaq_cross_target.py::test_nvidia_and_qpp_cpu_targets_agree_within_fp32_precision SKIPPED (could not import 'cudaq': No module named 'cudaq')
```

## Full regression suite

```
cd /home/aditya/Desktop/MtechProjectWork && source .venv/bin/activate && python -m pytest tests/ -q
...
436 passed, 2 skipped, 9 warnings in 56.03s
```

436 pre-existing tests (Phase 14's close) + 1 new (skipped here, passing
where `cudaq` is available) = 437 total, 0 failures. 2 skipped total
(this phase's new test plus Phase 14's `test_phase14_cudaq_benchmark.py`,
both for the same reason).

## Real-data / environment validation checks (not pytest, but evidence
gathered per this project's "independently validated" standard)

1. **Consolidation table traceability, confirmed directly**: every row
   of `experiments/recalibration/phase15_cross_backend_table.csv` is
   read verbatim from Phase 13's or Phase 14's own saved CSV (no value
   was recomputed or re-measured); the `source_phase` and
   `measurement_type` columns make each row's provenance explicit.
2. **CUDA-Q cross-target numerical check, confirmed directly**: 10
   random parameter sets on the project's actual circuit size (6 qubits)
   compared `nvidia` vs. `qpp-cpu` target outputs; max difference 3.23e-07,
   consistent with the expected fp32 (`nvidia`'s default
   `custatevec_fp32`) vs. fp64 (`qpp-cpu`) precision gap -- not a
   mismatch.
3. **No benchmark contamination this time, confirmed directly**: `ps
   aux` was checked before and after the Phase 15 CUDA-Q check ran,
   confirming it was the only relevant process active, avoiding a repeat
   of Phase 14's mid-phase contamination incident.
4. **Estimate restatement consistency, confirmed directly**: the
   "estimated forward+backward" rows in the consolidated table, computed
   by `scripts/run_phase15_cross_backend_consolidation.py` from Phase
   14's measured forward-only numbers, were cross-checked by hand against
   Phase 14's own reported estimate (~13.1s at batch=256, 6 qubits,
   averaged across batch sizes) and found consistent (13.71s, computed
   per-batch-size rather than averaged) -- the small difference is
   expected and attributed to using each batch size's own measured
   per-sample time rather than an average across batch sizes, not a
   discrepancy in the underlying method.

## Tests failed

None.

## Files created this phase

- `scripts/run_phase15_cross_backend_consolidation.py`
- `scripts/run_phase15_cudaq_cross_target_check.py`
- `tests/test_phase15_cudaq_cross_target.py`
- `docs/results/PHASE_15_CROSS_BACKEND_COMPARATIVE_EVALUATION.md`
- `docs/results/PHASE_15_TEST_REPORT.md` (this file)
- `docs/results/PHASE_15_SIGNOFF.md`
- `experiments/recalibration/phase15_cross_backend_table.csv` (105 rows)

No existing file, config, checkpoint, or model was modified. `cudaq`
itself was never installed into this project's own environment; all
hands-on verification ran in a separate, throwaway virtual environment,
confirmed clean of stray processes before and after.
