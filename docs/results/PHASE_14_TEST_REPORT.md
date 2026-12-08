# Phase 14 Test Report -- NVIDIA CUDA-Q Technology Assessment

## Unit test

`tests/test_phase14_cudaq_benchmark.py` -- 1 smoke test, skipped (not
failed) in this project's own environment since `cudaq` is not one of
its dependencies (by design -- see
`docs/results/PHASE_14_CUDAQ_TECHNOLOGY_ASSESSMENT.md` Section 6).
Confirmed to actually PASS when run against a real `cudaq` installation
in the isolated assessment venv used throughout this phase:

```
test_phase14_cudaq_benchmark.py::test_make_circuit_and_time_batch_run_without_error PASSED
1 passed in 1.42s
```

In this project's own environment:

```
tests/test_phase14_cudaq_benchmark.py::test_make_circuit_and_time_batch_run_without_error SKIPPED (could not import 'cudaq': No module named 'cudaq')
```

## Full regression suite

```
cd /home/aditya/Desktop/MtechProjectWork && source .venv/bin/activate && python -m pytest tests/ -q
...
436 passed, 1 skipped, 9 warnings in 58.05s
```

436 pre-existing tests (Phase 13's close) + 1 new (skipped here, passing
where `cudaq` is available) = 437 total, 0 failures.

## Real-data / environment validation checks (not pytest, but evidence
gathered per this project's "independently validated" standard)

1. **Deprecation redirect, confirmed directly**: `pip install
   cuda-quantum` raises `Exception: This package is deprecated. Please
   remove the cuda-quantum package and \`pip install cudaq\` instead.`
   rather than silently installing a stale package.
2. **GPU target execution, confirmed directly**: `cudaq.set_target
   ("nvidia")` followed by `cudaq.sample(...)` and `cudaq.observe(...)`
   on a real kernel executed successfully on this machine's RTX 5060 Ti,
   not merely accepted as a valid target string.
3. **Gradient API surface, confirmed directly**: `dir(cudaq.gradients)`
   lists exactly `CentralDifference`, `ForwardDifference`,
   `ParameterShift`, `gradient` -- no adjoint-style method, checked by
   direct introspection rather than assumed from documentation.
4. **`default.qubit.torch` nonexistence (carried over from Phase 13,
   re-confirmed relevant here)**: still absent in the PennyLane version
   used in this project, closing off that alternative route for either
   SDK.
5. **Benchmark contamination caught and corrected**: an initial benchmark
   run produced inflated, inconsistent per-sample timings (3-5 ms/sample
   on GPU) because three copies of the same benchmark script were
   accidentally left running concurrently, competing for the single GPU
   -- caught via `ps aux` (showing 3 processes with >900% CPU each), all
   killed, and the benchmark re-run once, alone, confirmed via `ps aux`
   to be the only relevant process running. The contaminated run's
   numbers were discarded entirely and do not appear in the final report
   -- only the clean, single-process run's numbers (Section 4 of the
   experiment report) are reported as measured data.
6. **Benchmark methodology check**: `run_phase14_cudaq_benchmark.py`
   builds each circuit once per (qubit count, target) pair rather than
   rebuilding it for every batch size, avoiding a re-JIT-compilation
   artifact that inflated and destabilized an earlier draft of this
   benchmark's numbers (observed directly: the same (qubits, batch)
   configuration gave very different, inconsistent timings across
   repeated ad hoc runs before this structural fix).

## Tests failed

None.

## Files created this phase

- `scripts/run_phase14_cudaq_benchmark.py`
- `tests/test_phase14_cudaq_benchmark.py`
- `docs/results/PHASE_14_CUDAQ_TECHNOLOGY_ASSESSMENT.md`
- `docs/results/PHASE_14_TEST_REPORT.md` (this file)
- `docs/results/PHASE_14_SIGNOFF.md`
- `experiments/recalibration/phase14_cudaq_benchmark.csv` (30 rows)

No existing file, config, checkpoint, or model was modified. `cudaq`
itself was never installed into this project's own environment; all
hands-on verification ran in a separate, throwaway virtual environment,
confirmed clean of stray processes before and after.
