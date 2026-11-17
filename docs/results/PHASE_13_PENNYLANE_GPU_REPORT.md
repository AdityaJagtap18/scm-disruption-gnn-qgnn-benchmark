# Phase 13: PennyLane NVIDIA GPU Implementation

Extended roadmap (Phases 08-15), Phase 13. This phase's own Discover/Audit
step (presented to and approved by the user before any implementation)
already surfaced the central finding that structures everything below:
a naive "point the config at a GPU device" migration is a severe
*regression*, not a speedup, for this project's actual circuit. The
approved plan was therefore to investigate, not assume, GPU benefit.

## 1. Objective

Determine whether, and under what conditions, running this project's
quantum head on an NVIDIA GPU via PennyLane (`lightning.gpu`) is
beneficial, using only the hardware and software already available in
this environment -- no new architecture, dataset, or hyperparameter
tuning, and no retraining of any existing model.

## 2. Environment and constraints discovered

- Already installed: `pennylane` 0.45.1, `pennylane_lightning` 0.45.0,
  `pennylane_lightning_gpu` 0.45.0, `torch` 2.14.0+cu130.
- GPU present: NVIDIA GeForce RTX 5060 Ti, 16 GB, driver 580.167.08,
  CUDA 13.0. `qml.device('lightning.gpu', wires=N)` instantiates and
  executes correctly.
- This project's quantum head (`quantum/circuit.py::build_quantum_layer`)
  already exposes `device_name` and `diff_method` as config parameters
  (`configs/qgnn_v4.yaml`: `device: default.qubit`, `diff_method:
  backprop`, `n_qubits: 6`, `n_layers: 2`) -- a backend swap is a config
  change in principle, not a code change.
- **`lightning.gpu` does not support `diff_method: backprop`.**
  PennyLane raises `QuantumFunctionError: Device <lightning.gpu ...> does
  not support backprop with requested circuit` outright. It requires
  `adjoint` (or parameter-shift) differentiation instead -- a different
  algorithm for computing the same analytic gradient, not an approximation.
- **`lightning.gpu` (and `lightning.qubit`) do not support PennyLane's
  native input-batching/broadcasting** that `default.qubit` uses. This
  was independently confirmed two ways: (a) empirically, by this phase's
  own scaling benchmark (Section 4) showing lightning-backend wall time
  scales close to linearly with batch size while `default.qubit`'s barely
  increases; (b) by PennyLane community/staff guidance (PennyLane
  discussion forum, see Sources) stating the high-performance Lightning
  devices execute a broadcasted/batched call as a serial loop over the
  batch, not a single vectorized device call, and that the historical
  `default.qubit.torch` plugin (which did support native GPU-resident
  batched execution via PyTorch CUDA tensors) is the suggested
  alternative for that use case. That plugin device **no longer exists**
  in the installed PennyLane version (`DeviceError: Device
  default.qubit.torch does not exist`) -- confirmed directly in this
  environment, not assumed from the forum post's age.

## 3. Item 1 -- Numerical-equivalence validation

Before any speed comparison can be trusted, confirmed that
`lightning.gpu`+`adjoint` reproduces `default.qubit`+`backprop` --
the configuration every prior phase actually trained with -- on the
project's exact circuit. `scripts/run_phase13_gpu_equivalence.py` builds
two `TorchLayer`s from `build_quantum_layer`, copies one's initial
weights onto the other (identical starting point, not merely
identically-distributed), runs the same batch through both in float64,
and compares forward outputs and both input- and weight-gradients.

| Ansatz | Max output diff | Max input-grad diff | Max weight-grad diff |
|---|---|---|---|
| basic_entangler | 1.4e-08 | 6.0e-16 | 2.3e-15 |
| hardware_efficient_ring | 1.3e-08 | 8.2e-16 | 4.4e-15 |
| reduced_entanglement | 3.0e-08 | 1.6e-15 | 7.1e-15 |
| strongly_entangling | 2.8e-08 | 2.0e-15 | 2.5e-14 |

All four ansatze the frozen-embedding-direct pipeline supports agree to
within float64 machine precision (gradients agree to ~1e-15, the output
agreement is slightly looser at ~1e-8, consistent with accumulated
floating-point error through a ~64-dimensional statevector rather than
any algorithmic discrepancy). An earlier float32 run of the same check
showed differences in the 1e-6 to 1e-7 range -- inspected and attributed
entirely to float32 rounding noise (expected at that precision for two
different numerical algorithms), not a real mismatch; the float64
re-run above is the validation result that is trusted. **Conclusion:
`lightning.gpu`+`adjoint` is numerically correct and interchangeable with
`default.qubit`+`backprop` for this circuit** -- any difference found in
Section 4's timing is a genuine performance characteristic, not a
correctness artifact.

## 4. Item 2 -- Honest scaling benchmark

`scripts/run_phase13_scaling_benchmark.py` measures mean wall-clock time
for one forward+backward pass (one training step's quantum-layer cost)
on the exact circuit builder this project uses, across qubit count
(4/6/8/10/12 -- this project's current config uses 6; 4 and 8 were
already used in Phase 3's historical ansatz sweeps) and batch size
(1/32/256), for `default.qubit`+`backprop`, `lightning.qubit`(CPU)+
`adjoint`, and `lightning.gpu`+`adjoint`.

Mean time (milliseconds) per forward+backward pass:

| n_qubits | batch | default.qubit | lightning.qubit | lightning.gpu |
|---:|---:|---:|---:|---:|
| 4 | 1 | 5.3 | 6.0 | 8.8 |
| 4 | 32 | 4.9 | 59.5 | 264.1 |
| 4 | 256 | 5.6 | 489.9 | 1923.6 |
| 6 | 1 | 6.9 | 9.0 | 12.9 |
| 6 | 32 | 7.6 | 83.3 | 381.9 |
| 6 | 256 | 30.9 | 747.2 | 2947.5 |
| 8 | 1 | 9.4 | 6.3 | 17.7 |
| 8 | 32 | 11.7 | 133.0 | 527.4 |
| 8 | 256 | 38.5 | 941.0 | 4140.5 |
| 10 | 1 | 11.8 | 7.5 | 23.8 |
| 10 | 32 | 29.9 | 163.1 | 721.5 |
| 10 | 256 | 77.5 | 1229.5 | 5695.1 |
| 12 | 1 | 15.0 | 10.0 | 33.2 |
| 12 | 32 | 67.6 | 228.1 | 1008.0 |
| 12 | 256 | 280.4 | 1848.1 | 8056.9 |

Speedup of `lightning.gpu` over `default.qubit` (ratio of default.qubit
time to lightning.gpu time -- values below 1.0 mean `default.qubit` is
faster; **no cell in this table exceeds 1.0**):

| n_qubits | batch=1 | batch=32 | batch=256 |
|---:|---:|---:|---:|
| 4 | 0.60 | 0.019 | 0.003 |
| 6 | 0.53 | 0.020 | 0.010 |
| 8 | 0.53 | 0.022 | 0.009 |
| 10 | 0.50 | 0.041 | 0.014 |
| 12 | 0.45 | 0.067 | 0.035 |

**Conclusion: across the entire tested range (4-12 qubits, batch 1-256),
`lightning.gpu` is never faster than `default.qubit`+`backprop` --
between 1.6x slower (batch=1, 4 qubits) and ~340x slower (batch=256, 4
qubits).** Two separate effects compound against the GPU backend here:
(a) even at batch=1 (no batching involved), per-call GPU kernel-launch
and host/device-transfer latency exceeds `default.qubit`'s CPU/PyTorch
execution cost at this tiny circuit size, so `lightning.gpu` is already
~2x slower with no batching in play; (b) as batch size grows,
`lightning.gpu`'s lack of native batching (Section 2) means its cost
grows close to linearly with batch size while `default.qubit`'s
vectorized execution barely changes, widening the gap by another 1-2
orders of magnitude. The gap narrows (slightly) as qubit count increases
within the tested range (e.g. batch=256's ratio improves from 0.003 at 4
qubits to 0.035 at 12 qubits) because `default.qubit`'s own per-call cost
starts growing too once backprop differentiation starts materializing
larger intermediate statevectors, but the ratio is still two orders of
magnitude below parity at 12 qubits -- there is no sign, within this
range, of an approaching crossover. A crossover could in principle exist
at a qubit count where `default.qubit`'s memory/compute requirements
become prohibitive (commonly cited as a regime starting somewhere past
~20-25 qubits for exact statevector simulation), but that is far beyond
this project's current circuit (6 qubits) and testing it would require
qubit counts this project has no plan to use, so it is noted as a
theoretical caveat, not evaluated further here.

## 5. Item 3 -- Investigating a batching fix

Checked whether a batching API exists in the installed PennyLane
0.45.1 that could close the gap identified in Section 4, rather than
assuming none does:

- `qml.qnn.torch.TorchLayer.forward`/`_evaluate_qnode` passes the whole
  batch directly into the QNode call (`self.qnode(**kwargs)`) -- the
  per-sample loop, if any, happens inside PennyLane's own QNode/device
  execution pipeline, not in `TorchLayer` itself.
- `lightning.gpu`'s `DeviceCapabilities` object (inspected directly in
  this environment) exposes no `supports_broadcasting` flag, and no
  `batch_obs`-style kwarg that applies to input broadcasting (`batch_obs`
  in this plugin concerns batching over multiple *observables*, not
  input data points).
- A PennyLane community/staff reply (PennyLane discussion forum, see
  Sources) confirms: the high-performance Lightning devices (`lightning.
  qubit`, `lightning.gpu`) do not support native parameter broadcasting;
  a broadcasted call to them executes as a serial loop. The suggested
  alternative for GPU-resident *batched* execution was the legacy
  `default.qubit.torch` plugin device, which ran the statevector
  simulation itself as PyTorch CUDA tensor operations (inheriting
  `default.qubit`'s native broadcasting while moving the computation to
  the GPU).
- That device **no longer exists** in this installed version --
  confirmed directly: `qml.device('default.qubit.torch', wires=4)` raises
  `DeviceError: Device default.qubit.torch does not exist. Make sure the
  required plugin is installed.`

**Conclusion: no batching fix is available in the currently-installed
PennyLane stack.** Closing this gap would require either an older
PennyLane version carrying the deprecated `default.qubit.torch` plugin
(itself a dead end, since it predates most of this project's other
dependency versions and is not a forward-looking path), or writing a
custom batched GPU state-vector executor from scratch -- a new
architecture-level undertaking explicitly outside this phase's approved
"no new architectures" scope.

## 6. Finding and recommendation

**Negative/explanatory finding, closed on the same pattern as Phase 09**:
GPU-accelerated quantum circuit simulation via PennyLane's `lightning.
gpu` plugin does **not** benefit this project's quantum head, at any
qubit count tested (4-12) or batch size tested (1-256), and is
substantially slower (1.6x to ~340x) than the already-in-use `default.
qubit`+`backprop` configuration throughout. This is not a claim that GPU
simulation is useless in general -- PennyLane-Lightning-GPU and
cuQuantum-backed simulators are designed for and do help at much larger
qubit counts where `default.qubit`'s exact dense-statevector approach
becomes memory- or compute-bound -- only that it does not help *this
project*, at its actual circuit size, with the tooling currently
installed.

**Recommendation: do not adopt `lightning.gpu` (or any GPU-backed
PennyLane device) for this project's quantum head as currently sized.**
`configs/qgnn_v4.yaml`'s existing `device: default.qubit` / `diff_method:
backprop` is already the fastest validated configuration found in this
phase, and is left unchanged -- no config file was modified by this
phase. Numerical equivalence (Section 3) means a future `lightning.gpu`
migration would remain *correct* if ever revisited (e.g. if a future
phase scales the circuit to substantially more qubits), but based on the
evidence gathered here it would not be *beneficial* at this project's
current scale.

## 7. Limitations

- The scaling benchmark covers 4-12 qubits; it does not test the regime
  (commonly >20-25 qubits for exact simulation) where `default.qubit`'s
  memory/compute cost is expected to eventually make a GPU backend
  competitive -- that regime is far outside this project's current or
  planned circuit size, so it was not tested, and no claim is made about
  behavior there beyond noting it as a theoretical caveat.
- This phase tested only the ansatze and circuit structure this
  project's frozen-embedding-direct pipeline already uses (`quantum/
  circuit.py`'s four ansatz options); `qgnn.py`'s and `qgnn_v3.py`'s
  separately hand-rolled circuits were not benchmarked, though they share
  the same `qml.device`/`diff_method` mechanism and would be expected to
  show the same qualitative pattern.
- The "no batching fix available" finding (Section 5) is scoped to the
  PennyLane/PennyLane-Lightning versions installed in this environment;
  a future PennyLane release could change this, and this report does not
  claim otherwise.

## 8. Research findings summary

1. `lightning.gpu`+`adjoint` is numerically equivalent to `default.
   qubit`+`backprop` on this project's circuit, to float64 machine
   precision, across all four supported ansatze.
2. `lightning.gpu` is never faster than `default.qubit`+`backprop` for
   this project's circuit across the tested range (4-12 qubits, batch
   1-256) -- between 1.6x and ~340x slower, due to per-call GPU latency
   and the lack of native input-batching in the Lightning device family.
3. No batching API exists in the installed PennyLane stack that would
   close this gap; the one plugin that historically supported GPU-
   resident batched execution (`default.qubit.torch`) no longer exists.
4. Recommendation: do not migrate this project's quantum head to a
   GPU-backed PennyLane device at its current circuit size; the existing
   `default.qubit`+`backprop` configuration remains the fastest validated
   option and is left unchanged.

## Sources

- [Circuit execution for batched inputs](https://discuss.pennylane.ai/t/circuit-execution-for-batched-inputs/8548)
- [GPU does not help qml.AngleEmbedding for batched training data](https://discuss.pennylane.ai/t/gpu-does-not-help-qml-angleembedding-for-batched-training-data/2765)
- [lightning.gpu batch circuit](https://discuss.pennylane.ai/t/lightning-gpu-batch-circuit/8484/5)
