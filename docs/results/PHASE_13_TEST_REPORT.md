# Phase 13 Test Report -- PennyLane NVIDIA GPU Implementation

## Unit tests

`tests/test_phase13_gpu_equivalence.py` -- 4 new tests (one per supported
ansatz: `basic_entangler`, `hardware_efficient_ring`,
`reduced_entanglement`, `strongly_entangling`), skipped automatically if
`lightning.gpu` is unavailable (e.g. a CI machine without this GPU)
rather than failing.

```
tests/test_phase13_gpu_equivalence.py::test_lightning_gpu_matches_default_qubit_within_float64_precision[basic_entangler] PASSED
tests/test_phase13_gpu_equivalence.py::test_lightning_gpu_matches_default_qubit_within_float64_precision[hardware_efficient_ring] PASSED
tests/test_phase13_gpu_equivalence.py::test_lightning_gpu_matches_default_qubit_within_float64_precision[reduced_entanglement] PASSED
tests/test_phase13_gpu_equivalence.py::test_lightning_gpu_matches_default_qubit_within_float64_precision[strongly_entangling] PASSED

4 passed
```

Each test builds two `TorchLayer`s (one `default.qubit`+`backprop`, one
`lightning.gpu`+`adjoint`) from the project's own
`quantum.circuit.build_quantum_layer`, forces identical starting weights
(copied, not merely identically-initialized), runs the same float64 input
batch through both, and asserts the forward output and both input- and
weight-gradients agree to within 1e-6 -- well above the ~1e-8 to 1e-15
agreement actually observed (Section 3 of
`docs/results/PHASE_13_PENNYLANE_GPU_REPORT.md`), so the threshold is
conservative, not tuned to pass.

**Development note on tolerance**: an earlier draft of this check ran in
float32 (the project's default tensor dtype) and showed differences in
the 1e-6-1e-7 range against a 1e-6 threshold -- investigated and
attributed to float32 rounding noise between two different but equally
exact gradient algorithms (`backprop` vs. `adjoint`), not a real
numerical bug. Re-running in float64 (this test's final form) narrowed
the gap to ~1e-8 (output) / ~1e-15 (gradients), confirming the float32
result was precision noise, not a correctness issue -- this is why the
test explicitly promotes both layers' weights and the input tensor to
float64 before comparing.

## Full regression suite

```
cd /home/aditya/Desktop/MtechProjectWork && source .venv/bin/activate && python -m pytest tests/ -q
...
436 passed, 9 warnings in 55.63s
```

432 pre-existing tests (Phase 12's close) + 4 new = 436, 0 failures.

## Real-data / environment validation checks (not pytest, but evidence
gathered per the "independently validated" standard this project uses
throughout)

1. **GPU and plugin availability, confirmed directly**: `nvidia-smi`
   shows an NVIDIA GeForce RTX 5060 Ti (16 GB); `qml.device('lightning.
   gpu', wires=N)` instantiates and executes without error for N up to
   12 (the largest tested in this phase).
2. **`backprop` incompatibility with `lightning.gpu`, confirmed
   directly**: constructing a QNode with `device_name='lightning.gpu'`,
   `diff_method='backprop'` raises `pennylane.exceptions.
   QuantumFunctionError` at construction time, not a silent fallback --
   verified with the exact circuit builder this project uses, not a
   synthetic example.
3. **Native-batching absence, confirmed two independent ways**: (a)
   empirically, via the scaling benchmark's near-linear-in-batch-size
   timing for `lightning.qubit`/`lightning.gpu` vs. `default.qubit`'s
   near-flat timing (Section 4 of the experiment report); (b) via
   PennyLane community/staff guidance (cited with links in the
   experiment report's Sources section).
4. **`default.qubit.torch`'s nonexistence, confirmed directly**:
   `qml.device('default.qubit.torch', wires=4)` raises `DeviceError:
   Device default.qubit.torch does not exist. Make sure the required
   plugin is installed.` in this environment's installed PennyLane
   version (0.45.1).
5. **Benchmark methodology check**: every timing in the scaling benchmark
   includes a warmup pass (excluding one-time device/JIT construction
   cost) before the timed repeats, and `torch.cuda.synchronize()` is
   called before starting and stopping the GPU timer, so the recorded
   times reflect actual GPU compute completion, not asynchronous
   queueing artifacts that would understate GPU latency.

## Tests failed

None.

## Files created this phase

- `scripts/run_phase13_gpu_equivalence.py`
- `scripts/run_phase13_scaling_benchmark.py`
- `tests/test_phase13_gpu_equivalence.py`
- `docs/results/PHASE_13_PENNYLANE_GPU_REPORT.md`
- `docs/results/PHASE_13_TEST_REPORT.md` (this file)
- `docs/results/PHASE_13_SIGNOFF.md`
- `experiments/recalibration/phase13_scaling_benchmark.csv` (45 rows)

No existing file, config, checkpoint, or model was modified. No training
run was executed.
