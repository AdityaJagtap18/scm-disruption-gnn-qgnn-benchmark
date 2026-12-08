# Final qBraid Integration & Feasibility Evaluation

Master prompt: "qBraid Integration & Feasibility Evaluation for Hybrid
QGNN." Final deliverable, synthesizing Phases A-F (`docs/qbraid/PHASE_A_REPOSITORY_AUDIT.md`
through `PHASE_F_GRADIENT_VALIDATION.md`). Phase G (the real QGNN
feasibility pilot) was **not run** — Phase F's own measured numbers
already produced a decisive NO-GO against Phase G's explicit gate
("estimated training time is reasonable"), and the user confirmed
proceeding straight to this report rather than running Phase G anyway.

**No quantum or GPU computational-advantage claim is made anywhere in
this evaluation. Every number below comes from classical simulation —
PennyLane's and qBraid's own — on circuits of 3-6 qubits.**

---

## Answers to the ten required questions

### 1. What qBraid capabilities were actually verified?

Verified **experimentally**, not merely read from documentation:

- Both of this project's primary circuits (angle, 6 qubits; amplitude,
  3 qubits) execute correctly on qBraid's real, free CPU simulator
  (`qir-sv`), matching PennyLane's exact output within shot noise once
  a bit-endianness correction (amplitude encoding only) is applied —
  **Phase D**.
- qBraid accepts OpenQASM 2/3 and Qiskit `QuantumCircuit` objects
  (confirmed via a real, working install — **Phase C**) but has **no
  native parameter-binding, no expectation-value API, and no exact
  statevector readback** — every result is sampled counts, confirmed
  both from documentation (**Phase B**) and from every real job run in
  Phases D-F.
- `qir-sv` has `batch_job_support: False` and a **2,000-shot hard cap**
  per job — discovered experimentally (an API error, not a doc read) —
  **Phase D**.
- `gpu-sv` genuinely supports native batch submission (`as_batch=True`,
  one job ID for multiple circuits) — confirmed by actually running it —
  but this amortizes only submission/queueing overhead, not compute:
  batching cut per-circuit time by ~32%, not by orders of magnitude —
  **Phase E**.
- qBraid has **zero differentiation API** at any level (no
  parameter-shift, no adjoint, no backprop, no PyTorch/JAX/TensorFlow
  integration) — confirmed from the published package's own dependency
  metadata (no `torch`/`jax`/`tensorflow` in any of its 20 extras —
  **Phase B**) and from the complete absence of any such primitive in
  the installed SDK's runtime module (**Phase C**).
- A hand-built parameter-shift gradient bridge, calling qBraid for real,
  produces numerically correct gradients (within 1.14σ of expected shot
  noise) for both a circuit weight and an encoded input — **Phase F**.

### 2. Which simulators and backends were tested?

- `qbraid:qbraid:sim:qir-sv` — free CPU state-vector simulator, 30
  qubits, remote (not this machine). Used in Phases D, E, F.
- `qbraid:qbraid:sim:gpu-sv` — GPU exact state-vector simulator, 35
  qubits, remote on qBraid's own NVIDIA GH200 cluster (**never this
  project's local RTX 5060 Ti**). Used in Phases E, F.
- `qbraid:qbraid:sim:gpu-tn` (tensor-network simulator) — **not run**:
  this project's circuits are dense, highly-entangled, 3-6 qubit
  circuits, the opposite of the "wide, low-entanglement" workload this
  simulator targets (**Phase A/B**); spending its separate daily
  allowance to test an irrelevant configuration was not justified.
- Real quantum hardware (IonQ, Rigetti, IQM, Quantinuum, etc.) — **not
  run**, out of scope per this project's own standing rule against
  implying quantum advantage and the master prompt's own classical-
  simulation-only framing.
- PennyLane `default.qubit`+backprop (primary reference),
  `lightning.qubit`+adjoint, `lightning.gpu`+adjoint (local RTX 5060
  Ti) — benchmarked throughout as the comparison baseline, reusing this
  project's own already-measured data where it existed (**Phase E**).

### 3. Were both project circuits reproduced correctly?

**Yes, both, verified at `atol=1e-6` offline and within shot noise on
the real cloud device.** Angle encoding ported with no convention
correction needed. Amplitude encoding needed the SAME bit-reversal
endianness correction this project's own CUDA-Q work had already
discovered and fixed (PennyLane's `AmplitudeEmbedding` is big-endian;
Qiskit/qBraid, like CUDA-Q, is little-endian) — reused, not re-derived,
and confirmed to resolve the mismatch on the real qBraid simulator too,
not just locally (**Phase D**).

### 4. Did qBraid support practical batching?

**No, not in any sense that matters for this project's training
workload.** `qir-sv` (the free, primary reference device) supports
**no batching mechanism at all** — every circuit is its own separate
network round trip. `gpu-sv` supports genuine native batch submission,
but it only reduces per-circuit *overhead* by ~32%, because the
circuits inside one batch still execute **sequentially**, not as a
single fused tensor operation the way PennyLane's `default.qubit`
batches natively (**Phase D, E**). Neither comes remotely close to
PennyLane's measured 155x throughput gain from batch=1 to batch=256.

### 5. Did gradient propagation work?

**Yes, numerically — but at a cost that makes the "yes" irrelevant in
practice.** A hand-built parameter-shift bridge produced gradients for
a circuit weight and an encoded input that matched PennyLane's exact
gradient within 1.14σ of expected shot noise, with no NaN/Inf anywhere
tested (**Phase F**). Each parameter costs exactly 2 real circuit
evaluations (the Pauli-generator shift rule, not an approximation) —
measured at ~27-33 seconds per parameter on this account today.

### 6. Was PyTorch integration possible?

**Only via a fully custom bridge, never natively.** qBraid provides
nothing resembling `qml.qnn.TorchLayer` or any autograd-integrated
execution path (**Phase B, confirmed by Phase C's package inspection**).
The numerical pieces such a bridge would need (forward evaluator,
parameter-shift backward evaluator using PyTorch's own upstream-
gradient convention) were built and validated in isolation (**Phase
F**); the full `nn.Module` wiring through
`Linear(128,6) → π·tanh → quantum circuit → Linear(6,1)` was
deliberately **not built**, because Section 7 below already makes the
answer clear without it.

### 7. What was the measured performance against PennyLane?

**4-5 orders of magnitude slower, at every batch size measured on both
platforms.** At batch=1: PennyLane 249-480 circuits/s vs. qBraid
`qir-sv` ~0.06-0.07 circuits/s. At batch=2048: PennyLane
125,751-508,509 circuits/s (keeps climbing with batch size) vs. qBraid
(no batching) — effectively the same ~0.06-0.07/s, since nothing
amortizes. A single qBraid circuit evaluation costs 4-24 seconds
depending on server conditions (measured across **three separate
sessions in one day**, with latency varying up to 4-6x between them,
despite identical circuits and account) (**Phase E**).

### 8. What was the actual training feasibility?

**Not feasible, by four to five orders of magnitude.** Extrapolated
from real, measured per-evaluation cost (not assumed): one optimizer
step at this project's real batch size (2,048) and real circuit (42
parameters) needs 174,080 circuit evaluations (2,048 forward + 172,032
parameter-shift backward) — **~27-38 days for a single step**, against
PennyLane's measured 26.4 seconds for its *entire* 450-step run, and
against CUDA-Q's already-rejected 159.8 seconds for one step
(**Phase F**). Phase G's real pilot was not run because this number
already fails Phase G's own stated gate, decisively.

### 9. What were the execution costs and limitations?

- **Cost**: $0 for every job run in this investigation (~90 total new
  qBraid jobs across Phases D-F: 1 smoke test + 60 numerical-equivalence
  + 18 CPU benchmark + 5 GPU benchmark + 6 gradient feasibility — all
  within free daily allowances, nothing billed).
- **Daily allowance limits**: `qir-sv` capped at 100-500 jobs/day
  depending on plan (confirmed: this account hit 62/100 partway through
  this investigation); GPU simulators capped at 25-125 circuits/day
  free, then $0.05/minute.
- **Shot cap**: `qir-sv` refuses any job requesting more than 2,000
  shots — discovered via a real API rejection, not documentation.
- **No exact-value readback at any tier**: even `gpu-sv`'s internally
  exact state-vector simulation only exposes sampled counts externally.
- **Remote-only, always**: no local execution path exists anywhere in
  the SDK (confirmed: all 13 self-managed provider classes, plus
  qBraid's own, submit to a remote API).
- **Unstable latency**: 4-24 seconds per circuit evaluation, varying
  session to session on the same account and circuits — a risk this
  project's local PennyLane/CUDA-Q work never had to account for.

### 10. Should this project adopt qBraid?

**No.** Retain PennyLane `default.qubit`+backprop as this project's
only execution and training framework. See the Decision Framework
below for the formal classification and the reasoning behind it.

---

## Comparison table (master-prompt-required format)

| Dimension | PennyLane | CUDA-Q 0.17.0 | qBraid |
|---|---|---|---|
| Circuit equivalence | Established | Established | **Established** — both circuits match PennyLane to atol=1e-6 (offline Qiskit port) and within shot noise (real cloud execution); amplitude needed the same endianness fix as CUDA-Q (Phase D) |
| GPU execution | Device-dependent | Established (local RTX 5060 Ti) | **Established, but REMOTE only** — qBraid's GPU simulators run on its own GH200 cluster, never this machine's GPU (Phase E) |
| Native batching | Existing workflow (native tensor broadcast) | Limitation identified (serial loop, no batching) | **Partial** — `qir-sv` (primary/free device) has none at all; `gpu-sv` has genuine `as_batch=True` batching that amortizes ~32% of overhead, not compute (Phase D, E) |
| PyTorch differentiation | Established | Custom bridge required | **Custom bridge required, and more expensive** — numerically validated on 2/42 parameters (within 1.14σ of shot noise); full bridge not built because its cost is already known (Phase F) |
| Practical training | Established | Not viable in tested configuration (~20-44 GPU-hours/seed, extrapolated+measured) | **Not viable — ~27-38 days for ONE optimizer step**, extrapolated from real per-evaluation measurements (Phase F) |
| Predictive comparison | 30-seed results (existing) | Not performed | **Not performed — not authorized**, and not worth authorizing given Phase F's own numbers |

---

## Decision framework: outcome classification

### Outcome C — Good remote GPU simulator, poor workload economics

qBraid is a genuine, capable, well-engineered remote quantum-execution
platform — real GH200 GPU access, a working native-batch mechanism, a
clean multi-framework transpilation layer, and (on the one device
tested for it) correct, numerically-verified circuit execution. None of
that is in question. But for this project's actual workload — 3-6
qubit circuits, trained with gradients, at batch size 2,048 — every one
of those real capabilities is overwhelmed by remote network/queueing
overhead that this investigation measured directly, repeatedly, and
found to vary unpredictably (4-24 seconds per circuit evaluation across
three separate sessions today). The platform is powerful; it is simply
the wrong shape of tool for circuits this small and workloads this
batch-heavy.

**This is Outcome C, not Outcome D ("no meaningful advantage")**,
because qBraid genuinely does offer things PennyLane's local simulator
cannot — real GH200 GPU access, a 35-qubit exact state-vector capacity
far beyond this project's 6-qubit circuits, and a working native-batch
submission mechanism — advantages that would matter for a different
workload (larger circuits, fewer but costlier evaluations, no training
loop). They do not matter for THIS workload, which is the dimension
Outcome C is specifically about ("network, compilation, execution, or
billing overhead makes the current tiny circuits inefficient").

**Recommendation, per the master prompt's own Outcome-C text: do not
migrate the existing QGNN.** Retain PennyLane `default.qubit`+backprop
as the sole training framework. If this project's circuits ever grow
substantially larger (tens of qubits, where local exact simulation
becomes genuinely infeasible) or move toward real-hardware validation
rather than classical simulation, qBraid's unified multi-vendor access
(the same `QbraidProvider` API reaches IonQ, Rigetti, IQM, Quantinuum,
and more) would be worth revisiting specifically for that purpose — not
as a training backend, but as a late-stage hardware-validation or
larger-scale-simulation step, after training is already complete on
PennyLane.

---

## What this investigation did not do (stated explicitly, per the master prompt's integrity rules)

- Did not modify, overwrite, or re-run any of the existing PennyLane
  30-seed results, the completed CUDA-Q investigation, or any file
  outside `experiments/qbraid/`/`docs/qbraid/`.
- Did not create a qBraid account on the user's behalf (the user did,
  and shared the API key only via a gitignored local `.env` file, never
  typed into chat).
- Did not run any paid experiment without the cost and allowance being
  stated first (every qBraid job run was free, within daily allowances
  — confirmed, not assumed).
- Did not run Phase G's full feasibility pilot, once Phase F's own
  measured numbers made its outcome a foregone, decisive conclusion.
- Did not claim, anywhere, a quantum or GPU computational advantage —
  every comparison in this evaluation is classical simulation vs.
  classical simulation.

## Full phase index

| Phase | Document |
|---|---|
| A — Repository audit | [`PHASE_A_REPOSITORY_AUDIT.md`](PHASE_A_REPOSITORY_AUDIT.md) |
| B — qBraid capability audit | [`PHASE_B_QBRAID_CAPABILITY_AUDIT.md`](PHASE_B_QBRAID_CAPABILITY_AUDIT.md) |
| C — Environment and installation | [`PHASE_C_ENVIRONMENT_REPORT.md`](PHASE_C_ENVIRONMENT_REPORT.md) |
| D — Circuit porting and numerical equivalence | [`PHASE_D_CIRCUIT_VALIDATION.md`](PHASE_D_CIRCUIT_VALIDATION.md) |
| E — Performance benchmarking | [`PHASE_E_PERFORMANCE_BENCHMARK.md`](PHASE_E_PERFORMANCE_BENCHMARK.md) |
| F — Gradient and PyTorch feasibility | [`PHASE_F_GRADIENT_VALIDATION.md`](PHASE_F_GRADIENT_VALIDATION.md) |
| G — Real QGNN feasibility pilot | **Not run** — NO-GO per Phase F's own measured numbers |

Code: `experiments/qbraid/` (`.venv/`, `.env` — gitignored, never
committed; `environment_report.py`, `circuit_compatibility.py`,
`pennylane_reference.py`, `smoke_test.py`, `cloud_execution.py`,
`benchmark.py`, `benchmark_gpu.py`, `pennylane_benchmark_2048.py`,
`consolidate_results.py`, `pennylane_gradient_reference.py`,
`gradient_feasibility.py`, `results/*.json`, `results/*.csv`).
