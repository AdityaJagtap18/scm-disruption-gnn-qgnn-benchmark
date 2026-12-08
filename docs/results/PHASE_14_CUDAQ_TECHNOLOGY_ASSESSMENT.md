# Phase 14: NVIDIA CUDA-Q Technology Assessment

Extended roadmap (Phases 08-15), Phase 14. A technology assessment, not
an implementation phase: no new architecture was built into this
project, and `cudaq` was never installed into this project's own
`.venv` -- every hands-on check in this report ran in an isolated,
throwaway virtual environment, confirmed clean (no stray processes, no
residual files) before and after.

## 1. Objective

Assess NVIDIA's CUDA-Q SDK as a possible alternative to the PennyLane
stack evaluated (and found unhelpful at this project's scale) in Phase
13, using hands-on verification rather than documentation alone wherever
feasible -- same standard this project has applied throughout.

## 2. Installation and hardware compatibility

- The `cuda-quantum` PyPI package is deprecated; it refuses to build and
  tells the installer to use `cudaq` instead (confirmed directly: `pip
  install cuda-quantum` raises `Exception: This package is deprecated.
  Please remove the cuda-quantum package and \`pip install cudaq\`
  instead.`).
- `cudaq` 0.17.0 installs cleanly via pip into a fresh Python 3.12 venv
  on this machine (Ubuntu 24.04).
- `cudaq.set_target("nvidia")` recognizes and runs a real circuit on
  this machine's GPU (an NVIDIA GeForce RTX 5060 Ti, the same GPU used in
  Phase 13) via its `custatevec_fp32` simulator -- confirmed by actually
  executing `cudaq.sample`/`cudaq.observe`, not merely by the target
  accepting the name. NVIDIA's own installation docs are internally
  inconsistent about Blackwell-generation (RTX 50-series) support (one
  table requires CUDA 13.x for Blackwell; the issues section separately
  discusses CUDA 12.8 on Blackwell needing extra dependencies), so this
  was verified empirically rather than taken on faith.
- `@cudaq.kernel`-decorated functions must be defined in a real `.py`
  file (`inspect`-recoverable source) -- a one-liner interactive/`python
  -c` kernel definition fails with `RuntimeError: ... non-file context`.
  Noted since it affects how CUDA-Q kernels can be used (e.g. no
  REPL-driven prototyping), not a blocker for a normal script-based
  project like this one.

## 3. Batching and gradient capabilities

Two capabilities matter most for this project's actual use case (a
small variational circuit trained inside a PyTorch model with large
batch sizes), and both were checked directly against CUDA-Q's own docs
(0.17.0) plus, where the docs were ambiguous, hands-on testing:

- **"Circuit Batching" is not input-batching.** CUDA-Q's own multi-GPU
  documentation describes it as a feature of the `mqpu` (multiple
  simulated QPUs) backend: it dispatches different parameter sets to
  *different GPUs* in parallel (the docs' own example splits 10,000
  parameter sets across 4 GPUs for a ~3.19s -> ~1.18s, "up to 4x"
  speedup). There is no documented single-GPU, single-call vectorized
  execution across a batch dimension -- the exact thing that made
  `default.qubit` so much faster than `lightning.gpu` in Phase 13. This
  machine has one GPU, so the multi-GPU batching feature does not apply
  here regardless.
- **No PyTorch-native gradient integration.** `cudaq.gradients` exposes
  only `CentralDifference`, `ForwardDifference`, and `ParameterShift`
  (confirmed directly: `dir(cudaq.gradients)` lists exactly these three
  plus a `gradient` base). None of them is a drop-in replacement for
  `torch.Tensor.backward()` inside an arbitrary `nn.Module` -- they are
  designed to plug into CUDA-Q's own optimizer loop
  (`optimizer.optimize(dimensions=..., function=...)`). Using CUDA-Q
  inside this project's existing PyTorch training loop would require
  hand-writing a `torch.autograd.Function` wrapper around `cudaq.observe`
  calls -- genuine new engineering, not a configuration change.
- Critically, **none of the three gradient methods is an adjoint-style
  method.** All three require a number of circuit evaluations that
  scales with the number of differentiable parameters (central/forward
  difference: 1-2 evaluations per parameter; parameter-shift: 2 per
  parameter for a standard rotation generator) -- unlike PennyLane's
  `adjoint` method (used for `lightning.gpu` in Phase 13), whose cost is
  roughly constant (about 2x a forward pass) regardless of parameter
  count. This distinction turns out to dominate the overall performance
  comparison (Section 4).

## 4. Forward-pass timing benchmark

`scripts/run_phase14_cudaq_benchmark.py` measures mean wall-clock time
for a serial loop of `cudaq.observe` calls (forward pass only -- no
gradient, since CUDA-Q offers no single vectorized call to measure a
true forward+backward step the way Phase 13 did for PennyLane) across
the same qubit-count (4-12) and batch-size (1/32/256) grid Phase 13
used, on a simple RY-per-qubit-per-layer + CNOT-chain circuit (CUDA-Q's
kernel DSL has no built-in ansatz equivalent to
`qml.StronglyEntanglingLayers`; a simpler circuit was used purely to
measure per-call/per-batch overhead, which is structurally independent
of the specific rotation gates used).

**Methodology note**: an earlier run of this benchmark produced
inflated, inconsistent numbers (3-5 ms/sample on GPU instead of the
~0.5-1.0 ms/sample reported below) because three copies of the benchmark
were accidentally left running concurrently, competing for the same
single GPU. That contaminated run was discarded; all numbers below are
from a single clean run confirmed to be the only process active on the
machine at the time.

Mean time per sample (ms/sample), `nvidia` (GPU) target:

| n_qubits | batch=1 | batch=32 | batch=256 |
|---:|---:|---:|---:|
| 4 | 0.60 | 0.53 | 0.52 |
| 6 | 0.53 | 0.65 | 0.63 |
| 8 | 0.88 | 0.73 | 0.74 |
| 10 | 1.00 | 0.85 | 0.86 |
| 12 | 0.99 | 0.99 | 0.96 |

**Observation**: GPU per-sample time stays flat (~0.5-1.0 ms/sample)
regardless of batch size, confirming the serial-loop execution model
from Section 3 -- there is no batching discount. It also stays roughly
flat across qubit count in this range, unlike PennyLane's lightning.gpu
whose Phase 13 numbers grew with qubit count -- suggesting CUDA-Q's
per-call fixed overhead (not the gate-application cost itself) dominates
at this tiny circuit scale, for both SDKs, but CUDA-Q's fixed overhead
per call is substantially *lower*: roughly 0.6-1.0 ms/call here vs. an
implied ~11 ms/call for PennyLane's `lightning.gpu` at 6 qubits (back-
calculated from Phase 13's 2947.5 ms / 256-sample batch figure).

The `qpp-cpu` (CPU) target's numbers were considerably noisier run-to-run
(ranging roughly 3-100+ ms/sample across repeats, with no clear
qubit-count or batch-size trend) -- very likely a per-target/per-circuit
first-use compilation-caching artifact in this measurement rather than a
stable property of CUDA-Q's CPU backend, and are reported in the raw CSV
(`experiments/recalibration/phase14_cudaq_benchmark.csv`) but not
trusted for any specific numeric claim in this report, consistent with
this project's standard of not overstating precision past what the
measurement actually supports.

## 5. Gradient-cost estimate (projected, not measured)

Building a working, trainable `torch.autograd.Function` wrapper around
CUDA-Q's parameter-shift gradients was judged out of scope for a
technology-assessment phase (it would itself be new-architecture-level
engineering). Instead, this section derives an **explicitly estimated**
backward-pass cost from the measured forward-pass numbers (Section 4)
and CUDA-Q's documented parameter-shift mechanics (Section 3) -- labeled
as an estimate throughout, not presented as a second measurement.

This project's actual quantum head (6 qubits, 2-layer
`strongly_entangling` ansatz) has 36 trainable weight parameters
(`(n_layers=2, n_qubits=6, 3)`) plus 6 input encoding angles = **42
differentiable parameters per circuit call**. Standard parameter-shift
needs 2 evaluations per parameter: 84 shifted evaluations, plus the base
forward evaluation = **85 circuit evaluations per sample** for one full
forward+backward step (vs. 1 evaluation for PennyLane's `backprop`/
`adjoint` methods, which do not re-execute the circuit per parameter).

Using the measured 6-qubit GPU per-call time (mean of the three batch
sizes in Section 4's table: ~0.602 ms/call):

- Estimated per-sample forward+backward cost: 85 x 0.602 ms ~= **51.2 ms**
- Estimated batch=256 cost (serial loop, no batching available): 256 x
  51.2 ms ~= **13,107 ms (~13.1 s)**

Compared against Phase 13's *measured* figures at the identical
configuration (6 qubits, batch=256, forward+backward):

| Configuration | Time (batch=256, fwd+bwd) | vs. `default.qubit`+`backprop` |
|---|---:|---:|
| `default.qubit`+`backprop` (measured, Phase 13) | 30.9 ms | 1x (baseline) |
| `lightning.gpu`+`adjoint` (measured, Phase 13) | 2,947.5 ms | ~95x slower |
| CUDA-Q + parameter-shift (**estimated**, this phase) | ~13,107 ms | **~424x slower (estimated)** |

**CUDA-Q's estimated full gradient-step cost is itself roughly 4.4x
slower than PennyLane's already-rejected `lightning.gpu`** (13,107 ms vs.
2,947.5 ms), despite CUDA-Q's per-call forward-pass overhead being
*lower* than PennyLane-Lightning-GPU's. The lower per-call cost is
outweighed by parameter-shift's O(n_params) scaling, which `lightning.
gpu`'s `adjoint` method does not have. This is the single most important
finding of this phase: a cheaper forward pass does not imply a cheaper
training step once the gradient method's own scaling behavior is
accounted for.

## 6. Finding and recommendation

**Negative/explanatory finding**, consistent with and extending Phase
13's conclusion: NVIDIA's CUDA-Q does not offer a path to GPU-accelerated
training for this project's quantum head, for reasons distinct from (and
arguably more fundamental than) PennyLane's `lightning.gpu` shortfall:

1. Its multi-GPU "batching" feature is irrelevant on this project's
   single-GPU machine, and even where applicable, parallelizes across
   GPUs, not within one GPU call.
2. It has no PyTorch-native, backprop/adjoint-equivalent gradient method
   -- only methods whose cost scales with parameter count, which is
   estimated (not measured, but derived transparently from measured
   forward-pass data) to make a full training step roughly 4.4x *more*
   expensive than even the already-rejected PennyLane `lightning.gpu`
   path, despite a lower raw per-call overhead.
3. Adopting it would require building a custom PyTorch-gradient bridge
   from scratch -- new engineering outside a technology-assessment
   phase's scope, and the estimate above suggests that engineering effort
   would not pay off at this project's circuit scale even if completed.

**Recommendation: do not adopt CUDA-Q for this project.** This is not a
general claim that CUDA-Q is not useful -- it is designed for, and
likely performs well at, much larger circuits and multi-GPU/multi-QPU
workloads, neither of which describes this project's 6-qubit, single-GPU
quantum head. `configs/qgnn_v4.yaml`'s existing `default.qubit`+
`backprop` configuration, already confirmed in Phase 13 to be the
fastest validated option, is left unchanged; no project file was
modified by this phase.

## 7. Limitations

- Section 5's gradient-step cost is an **estimate**, not a measurement --
  no working CUDA-Q-to-PyTorch gradient bridge was built. The estimate
  uses the textbook 2-evaluations-per-parameter parameter-shift rule and
  this phase's own measured per-call timing; an actual implementation
  could differ (e.g. CUDA-Q may offer the "Parallel Parameter Shift
  Gradients" feature seen in its docs, which distributes the 84 shifted
  evaluations across multiple GPUs -- but this machine has only one GPU,
  so that specific parallelism would not help here either).
- The `qpp-cpu` target's timing data (Section 4) was too noisy to trust
  for specific claims and is reported only as raw data, not analyzed
  further.
- Only a simple RY+CNOT-chain circuit was benchmarked (CUDA-Q's kernel
  DSL has no off-the-shelf equivalent to `qml.StronglyEntanglingLayers`);
  the gradient-cost estimate in Section 5 uses this project's actual
  parameter count from the real `strongly_entangling` ansatz, but the
  forward-pass timing itself was measured on the simpler circuit.
- As in Phase 13, a theoretical crossover point where GPU-based
  simulation becomes advantageous (likely requiring both many more
  qubits and, per Section 5, a fundamentally different gradient method)
  was not tested, since it is far outside this project's current or
  planned circuit size.

## 8. Research findings summary

1. CUDA-Q (`cudaq` 0.17.0) installs and runs correctly on this project's
   GPU, confirmed by hands-on testing in an isolated environment.
2. CUDA-Q's forward-pass per-call overhead on this project's circuit
   size is lower than PennyLane's `lightning.gpu` (~0.6-1.0 ms/call vs.
   an implied ~11 ms/call), but this advantage does not survive contact
   with gradient computation.
3. CUDA-Q has no PyTorch-native, backprop/adjoint-equivalent gradient
   method; its parameter-shift-family gradients scale with parameter
   count, estimated to make a full training step ~4.4x more expensive
   than even the already-rejected `lightning.gpu` at this project's
   scale.
4. CUDA-Q's dedicated "batching" feature parallelizes across multiple
   GPUs/QPUs, not within one GPU call, and does not apply on this
   project's single-GPU machine.
5. Recommendation: do not adopt CUDA-Q for this project; the existing
   `default.qubit`+`backprop` configuration (confirmed fastest in Phase
   13) remains unchanged.

## Sources

- [NVIDIA CUDA-Q multi-GPU workflows (Circuit Batching)](https://nvidia.github.io/cuda-quantum/latest/using/examples/multi_gpu_workflows.html)
- [NVIDIA CUDA-Q optimizers and gradients](https://nvidia.github.io/cuda-quantum/latest/examples/python/optimizers_gradients.html)
- [NVIDIA CUDA-Q local installation requirements](https://nvidia.github.io/cuda-quantum/latest/using/install/local_installation.html)
