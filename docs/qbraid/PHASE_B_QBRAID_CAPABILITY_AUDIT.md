# Phase B: qBraid SDK and Backend Capability Audit

Master prompt: "qBraid Integration & Feasibility Evaluation for Hybrid
QGNN." Phase B only. **No qBraid package was installed, no qBraid
account was created, no API key was obtained, and no cloud job was
executed or billed** — everything below comes from qBraid's official
documentation (`docs.qbraid.com`, version banner "© 2026 qBraid", the
"v2" docs tree), the `qbraid` PyPI package's published metadata (fetched
directly, version **0.13.0**, 2026-11-23), and the `qBraid/qBraid`
GitHub repository's own README (via the docs site, which mirrors it).
Marketing pages and third-party blog posts are used only where
explicitly labeled, and are never treated as authoritative over the
docs/PyPI metadata.

**Headline finding, stated up front because it governs every other
answer below:** the qBraid-SDK is a **remote job-submission and
circuit-transpilation framework**, structurally the same kind of thing
as Qiskit Runtime or the AWS Braket SDK — not an in-process,
differentiable scientific-simulation library like PennyLane or (for
forward execution) CUDA-Q. Every device reachable through
`qbraid.runtime`, including qBraid's own simulators, is driven through
`QuantumDevice.run()` → **Transpile → Transform → Validate → Prepare →
Submit (POST to a remote API)** → poll/await a `QuantumJob` → `Result`
([Runtime Components](https://docs.qbraid.com/v2/sdk/user-guide/runtime/components)).
There is no documented local, in-process, zero-network execution path
anywhere in the official SDK docs or its `self-managed providers` list
([Self-managed providers](https://docs.qbraid.com/v2/sdk/user-guide/providers/self-managed)) — every one of the 13 provider classes listed (Braket, AQT, Azure,
IBM Quantum/Qiskit Runtime, IonQ, Open Quantum, OQC, Origin, Pasqal,
QPerfect, Quantinuum, QUDORA, Rigetti) submits jobs to a remote vendor
or cloud. This single fact, more than any individual capability below,
determines what Phase C/D/E/F can and cannot measure.

---

## A. Circuit compatibility

| Item | Finding | Evidence |
|---|---|---|
| OpenQASM 2 | **Supported** — `'qasm2': str` in `QPROGRAM_REGISTRY`; qBraid's own GPU simulators take OpenQASM 2 directly | [SDK Overview](https://docs.qbraid.com/v2/sdk/user-guide/overview), [GPU simulators](https://docs.qbraid.com/v2/sdk/user-guide/providers/gpu-simulators) |
| OpenQASM 3 | **Supported** — `'qasm3': str`; same GPU-simulator page, `irType` option documents both | same |
| Other native circuit formats | 22 registered program types incl. Cirq, Qiskit, **PennyLane (`pennylane.tape.tape.QuantumTape`)**, PyQuil, PyTKET, Braket (+ `braket_ahs` for analog), PyQIR, CUDA-Q (`cudaq.kernel.kernel_builder.PyKernel`), Qibo, Stim, PyQUBO, Qrisp, Bloqade, Pulser, QPanda3, AutoQASM, myQLM (`qat`) | `QPROGRAM_REGISTRY` dump, SDK Overview page |
| Parameterized circuit support | The transpiler/conversion graph operates on whole circuit objects (Qiskit `QuantumCircuit`, PennyLane `QuantumTape`, etc.), which natively carry bound numeric parameters — **not** a separate "parameter binding" API of qBraid's own. qBraid itself does not parameterize/re-bind circuits; the caller must build a fully-numeric circuit (all angles already bound) before passing it to `transpile`/`run` | Inferred directly from the Overview page's quickstart (`random_circuit`, `transpile`) and the Runtime Components page's job-submission steps (Transpile/Transform/Validate/Prepare/Submit — no "bind parameters" step) — **not experimentally verified (Phase D)** |
| Expectation-value calculation | **Not found anywhere in the documented public API.** Every quickstart/example result is `.data.get_counts()` — raw measurement counts, never a `.expval()`/`.get_statevector()`/`StatevectorEstimator`-style primitive. Searched specifically for this and found nothing in `docs.qbraid.com` | SDK Overview, Runtime Components, GPU simulators pages (all return counts); targeted web search for a qBraid expectation-value/statevector API returned nothing |
| State-vector simulation (exact) | **Internally yes, externally shots-only.** `qbraid:qbraid:sim:gpu-sv` is described as doing "exact state-vector simulation... whatever its entanglement," but the only documented way to read a result is sampled counts (`shots=1...1,000,000`) — the exact statevector itself is not exposed through the public `Result` API as documented | [GPU simulators](https://docs.qbraid.com/v2/sdk/user-guide/providers/gpu-simulators) |
| Observable support | No observable/Hamiltonian abstraction found (no `qml.PauliZ`/`SparsePauliOp`-equivalent in the SDK's own API) — "observables" are implicit in what a caller measures via the underlying circuit's own measurement instructions, then reconstructed from counts by the caller | Same pages; absence confirmed by searching the docs tree |
| Measurement / shot-based execution | **This is the only execution mode.** Every device (CPU, GPU, hardware) takes a `shots` argument and returns counts | SDK Overview, GPU simulators |

---

## B. Execution backends

From [Devices on qBraid](https://docs.qbraid.com/v2/sdk/user-guide/providers/getting-started) (the `QbraidProvider` catalog) and [GPU simulators](https://docs.qbraid.com/v2/sdk/user-guide/providers/gpu-simulators):

| Backend | Provider | Sim/HW | Input format | Max qubits | Sync/async | Batch/sweep | Expectation values direct? | Suitable for our circuits (6/3-qubit)? |
|---|---|---|---|---|---|---|---|---|
| `qbraid:qbraid:sim:qir-sv` | qBraid (own) | CPU state-vector simulator, **cloud-hosted** | OpenQASM2/3, Qiskit, Cirq, Braket, etc. (via transpile) | 30 | Async job, `job.result()` blocks / `await job.async_result()` | `as_batch=True` for a list of circuits in one job (see below) — not confirmed whether this specific device supports it (confirmed only for the two GPU simulators) | No — counts only | Qubit-count-wise yes; **execution-model-wise this is a per-job network round trip, not an in-process call** |
| `qbraid:qbraid:sim:gpu-sv` | qBraid (own) | **Remote** GPU exact state-vector, NVIDIA **GH200** (qBraid's own "Leo cluster") — **not this machine's RTX 5060 Ti** | OpenQASM 2/3 | 35 (34 double-precision) | Async job | **Native batch**: `device.run([...], as_batch=True)` runs circuits "one after another in the same GPU allocation," one job/one status, skips per-circuit submission/queue overhead — confirmed to be sequential execution, not a single fused tensor-batched call | No — counts only | Yes, qubit-wise; cost/latency-wise see Section D |
| `qbraid:qbraid:sim:gpu-tn` | qBraid (own) | **Remote** GPU tensor-network (MPS/exact), same GH200 cluster | OpenQASM 2/3 | 500 (MPS) | Async job | Same `as_batch=True` mechanism | No — counts only | Massively over-provisioned for a 3-6 qubit circuit; MPS/tensor-network methods have no advantage at this scale (angle encoding has 6 qubits worth of full entanglement, not the "wide, low-entanglement" pattern `gpu-tn` targets) |
| Amazon Braket (`aws:*`: SV1, DM1) | Braket (self-managed or via qBraid) | Remote CPU/managed simulator | Braket, OpenQASM, etc. | per AWS specs (not re-derived here) | Async job | `runtime_options` forwarded to Braket's own `device.run()` kwargs | No — counts only | Available but another remote hop; no reason it would out-perform qBraid's own qir-sv for this project's tiny circuits |
| IonQ, Rigetti, IQM, AQT, Quantinuum, QuEra, OQC, Pasqal, etc. | Vendor-specific (self-managed or "also on qBraid") | **Real QPU hardware or vendor-hosted emulators** | Vendor-specific, via transpile | Vendor-specific | Async job, often queued (real hardware) | Vendor-dependent | No — counts only | Out of scope: this project targets classical simulation only (per the research-integrity rules carried over from the CUDA-Q investigation — "do not claim quantum advantage from classical simulation," and real hardware was never in scope) |
| `cudaq` extra (`pip install qbraid[cudaq]`) | qBraid, via CUDA-Q's own `qbraid` target | Routes through **CUDA-Q's** kernel/execution model | CUDA-Q `@cudaq.kernel` | Per CUDA-Q target limits | CUDA-Q's own sync model | Inherits **CUDA-Q's** batching (none — serial loop, per this project's own prior investigation) | Inherits CUDA-Q's `cudaq.observe` (expectation values ARE available **through CUDA-Q's own API**, not qBraid's) | See Section E — resolves the Phase A open question |

**No local CPU or local GPU simulator was found in the official qBraid-SDK docs.** A third-party blog (Metriq-Gym) claims a community-maintained `load_provider("local")` wrapping Qiskit Aer exists, but this is not part of the official `qbraid.runtime` provider list in the current docs and is explicitly **not relied upon** here (per this audit's own rule to distinguish documented from assumed capability) — if pursued in Phase C it must be verified as a real, current, installable thing first, not assumed from a secondary source.

---

## C. Differentiation — the most important section

**Direct answer: qBraid-SDK has no differentiation capability of its own, at any level.** Specifically, searched for and found no evidence of:

| Capability | Supported? | Evidence |
|---|---|---|
| Native PyTorch integration | **No** | `qbraid`'s published PyPI dependency list (0.13.0) has no `torch` anywhere — not in core deps, not in any of its 20 optional extras (`aqt`, `azure`, `bloqade`, `braket`, `cirq`, `cudaq`, `ionq`, `oqc`, `origin`, `pasqal`, `qat`, `quantinuum`, `pennylane`, `pulser`, `pyqubo`, `pyquil`, `pytket`, `qir`, `qiskit`, `qperfect`, `rigetti`, `visualization`) |
| PyTorch autograd compatibility | **No** | Same — no `torch.autograd.Function`, no `TorchLayer`-equivalent documented or shipped |
| Parameter-shift differentiation | **Not in qBraid itself.** Available only indirectly, through whichever underlying framework's circuit a user happens to transpile from/to (e.g., if the user builds the circuit in PennyLane first and differentiates it there, then separately submits the already-built, already-bound circuit to qBraid for execution — at which point it is a fixed numeric circuit, not a differentiable one from qBraid's perspective) | No `qbraid.gradients`/`qbraid.grad` module found anywhere in the docs site |
| Adjoint differentiation | **No** | Not mentioned anywhere in the SDK docs |
| Backpropagation through state-vector simulation | **No** | The only way to read a result is sampled counts (Section A) — there is no documented path to get an analytic, backprop-differentiable output even from the internally-exact `gpu-sv` simulator |
| JAX or TensorFlow gradient integration | **No** | No `jax`/`tensorflow` anywhere in `requires_dist` |
| Efficient parameter-shift batching | **No** (nothing to batch — no parameter-shift implementation exists) | — |
| Differentiable simulator interface | **No** | — |

**The `pennylane` extra does not change this conclusion.** `pip install qbraid[pennylane]` pulls in `pennylane>=0.43` as a dependency, but this is for the **transpiler**'s `QuantumTape` conversion node (`QPROGRAM_REGISTRY['pennylane']`) — i.e., qBraid can convert a PennyLane-authored, already-built circuit into another format (or vice versa) for job submission. It is not a PennyLane **device plugin** (no `qml.device("qbraid...", ...)` was found; searched specifically for a `pennylane-qbraid` package and found no evidence one exists, officially or otherwise). A PennyLane user who wants qBraid execution would still need to extract a non-differentiable snapshot of their circuit first — gradients, if wanted, would have to be computed entirely outside qBraid (e.g., by PennyLane itself, on a different device, defeating the purpose of routing execution through qBraid at all).

**If qBraid is to supply any gradient at all for this project's circuits, the only route found is:** the caller (this project's own code) implements the parameter-shift rule manually — building `2 × n_params` shifted circuits per sample, submitting them as qBraid jobs (ideally one `as_batch=True` job), reading back counts, reconstructing each shifted circuit's expectation value from those counts (introducing shot noise the current PennyLane `backprop` path does not have at all, since it is exact/analytic), and assembling the gradient by hand in PyTorch via a custom `torch.autograd.Function` — structurally the same kind of bridge this project's own CUDA-Q investigation already built and found to cost 1,000x+ per training step (`docs/cudaq/GRADIENT_BRIDGE_VALIDATION.md`). **This has not been implemented or tested here — flagged as Phase F's job, not assumed to work or to cost any particular amount.**

---

## D. Execution model, cost, and consent implications for Phase C

These follow directly from Section B/C and must shape how Phase C is run:

1. **Account/API key required.** Every `QbraidProvider` call needs a qBraid account and API key (`account.qbraid.com`). **Creating that account is the user's action, not this audit's** — per this project's standing operating rules, Claude does not create accounts or sign up for services on the user's behalf. Phase C cannot proceed without the user first creating a qBraid account and providing (or securely configuring) an API key.
2. **The free CPU simulator (`qbraid:qbraid:sim:qir-sv`) is billed at 0 credits/minute**, with a **daily job cap** (100/day on the Free plan, 500/day on Standard, per qBraid's pricing docs — not yet independently verified against the live device catalog in Phase C). A single training step's gradient computation (parameter-shift on even a handful of samples) could plausibly consume this entire daily allowance in one call — **Phase C/E's benchmark design must account for this budget explicitly, and must not submit a full batch=2048 parameter-shift gradient in one accidental call.**
3. **The GPU simulators are not free**: 25 (Free) / 125 (Standard) circuits/day per simulator, then $0.05/minute of GPU execution time with a 3-second-per-job minimum (non-batch) or whole-batch billing (`as_batch=True`). **This project's standing rule — "do not run paid experiments without explicit approval" — applies directly**: any GPU-simulator call beyond the free daily allowance requires explicit, specific approval before it is run, not a blanket one.
4. **GPU execution is remote (GH200), never local.** Per the master prompt's own instruction, any `gpu-sv`/`gpu-tn` benchmark result must be reported as "qBraid-hosted GH200" performance, never conflated with or presented as this machine's RTX 5060 Ti.
5. **Everything is a network round trip.** Even the cheapest/free CPU simulator path requires a full HTTPS request/response cycle per job (or per batch, if `as_batch=True` groups many circuits into one job). For a circuit this small (6 qubits, sub-millisecond compute), **network and queueing latency will almost certainly dominate total wall-clock time** — this is a direct, measurable prediction for Phase E to confirm or refute, not an assumption to carry forward unchecked.

---

## E. Resolving Phase A's open question: the `"qbraid"` CUDA-Q target

Phase A flagged that this machine's already-installed CUDA-Q 0.17.0 lists a target literally named `"qbraid"` (`experiments/cudaq/results/environment_check.json`). This is now resolved:

- **It is the same qBraid platform.** NVIDIA's own CUDA-Q documentation describes a [`qbraid` cloud backend](https://nvidia.github.io/cuda-quantum/0.17.0/using/backends/cloud/qbraid.html): `cudaq.set_target("qbraid", machine="qbraid:qbraid:sim:qir-sv")`, authenticated via `QBRAID_API_KEY`, defaulting to the same free `qir-sv` simulator this audit already found in the SDK docs (up to 30 qubits, 2,000 shots free, per qBraid's blog announcement of this integration, dated 2026-06-22).
- **It does not add any new capability beyond what Section C already found.** Using qBraid *through* CUDA-Q's target mechanism means CUDA-Q's own kernel/execution/gradient model governs the circuit (CUDA-Q's `@cudaq.kernel` DSL, `cudaq.observe`/`cudaq.sample`, `cudaq.gradients.ParameterShift`) — qBraid is acting purely as a remote *compute backend* for a CUDA-Q program, the same role `nvidia`/`qpp-cpu` already play. This project's own CUDA-Q investigation already established that CUDA-Q's gradient path (parameter-shift, 2 evaluations/parameter/sample, no PyTorch autograd integration, no native batching) is the actual bottleneck — routing those same CUDA-Q kernels through a `qbraid` target instead of `nvidia`/`qpp-cpu` would add network/queueing latency on top of an already-rejected approach, not remove the limitation.
- **Important version mismatch for Phase C:** `qbraid[cudaq]`'s published dependency constraint is `cudaq<0.15.0,>=0.14.0` — **older** than the `cudaq==0.17.0` already installed and validated in `experiments/cudaq/.venv`. A `qbraid[cudaq]` install would need its own, separate CUDA-Q version (0.14.x) in an isolated environment; it cannot reuse the existing 0.17.0 install directly, and any comparison between "CUDA-Q direct" and "CUDA-Q via qBraid target" would be confounded by a different CUDA-Q version unless this is handled explicitly in Phase C.
- **Conclusion:** the `qbraid` CUDA-Q target is not a separate thing to evaluate — it inherits every limitation already documented for CUDA-Q as a training backend (`docs/cudaq/FINAL_PREDICTIVE_EVALUATION.md`), plus the network/billing overhead from Section D. It is **not** a path to a differentiable, PyTorch-integrated qBraid training backend.

---

## F. Capability matrix (master-prompt-required format)

| Capability | Supported? | Evidence | Verified experimentally? | Implication |
|---|---|---|---|---|
| OpenQASM 2 support | Yes | SDK Overview `QPROGRAM_REGISTRY` | No (Phase D) | Our circuits can be exported as OpenQASM2 for execution |
| OpenQASM 3 support | Yes | Same | No (Phase D) | Same |
| Parameterized circuit support (qBraid-native) | No — circuits must arrive fully bound | Inferred from job-submission pipeline (no bind step) | No | Parameter sweeps must be done caller-side, one bound circuit per value |
| Parameter binding (qBraid-native) | No | Same | No | Same |
| Expectation-value calculation (direct) | No | No API found; every example returns counts | No | Must reconstruct expectation values from shot counts ourselves |
| State-vector simulation (exact, internal) | Yes (internally, `gpu-sv`/presumably `qir-sv`) | GPU simulators doc | No | Exact simulation exists but is not exposed analytically — output is still sampled |
| State-vector access (exposed to caller) | No | No `get_statevector`-equivalent found | No | Cannot get exact amplitudes back, only counts |
| Observable support (Hamiltonian/Pauli abstraction) | No qBraid-native abstraction | Not found in docs | No | Caller must define/measure observables via the underlying circuit format before submission |
| Measurement / shot-based execution | Yes (the only mode) | All examples | No | Every result carries shot noise unless shots are pushed very high |
| CPU simulator (cloud) | Yes — `qir-sv`, 30 qubits, free, capped at 100-500 jobs/day | Devices-on-qBraid page, pricing page | No | Usable for small-scale Phase D numerical-equivalence checks within the daily cap |
| CPU simulator (local) | **Not found in official docs** | Self-managed providers list (none local) | No | No zero-network-latency CPU path confirmed to exist |
| GPU simulator (remote, GH200) | Yes — `gpu-sv` (35q exact), `gpu-tn` (500q MPS/exact) | GPU simulators doc | No | Must be labeled "qBraid-hosted GH200," never "local RTX 5060 Ti," per the master prompt's own rule |
| GPU simulator (local) | **No** | Not offered by qBraid at all | No | Any "GPU" result from qBraid is inherently a remote-execution measurement |
| Tensor-network simulator | Yes — `gpu-tn` | Same | No | Irrelevant at this project's scale/entanglement pattern (Section B) |
| Cloud hardware providers | Yes — IonQ, Rigetti, IQM, Quantinuum, QuEra, OQC, Pasqal, AQT, etc. | Devices-on-qBraid / self-managed providers | No | Out of scope — this evaluation is classical-simulation-only |
| Synchronous execution | Partial — `job.result()` blocks | Overview quickstart | No | Usable for simple scripts |
| Asynchronous execution | Yes — `await job.async_result()` | Overview quickstart | No | Available if needed |
| Parameter sweeps / native batch execution | **Partial** — `as_batch=True` runs a list of circuits as one job, sequentially, on the GPU simulators (confirmed only for `gpu-sv`/`gpu-tn`); **not** a fused single-call tensor-broadcast like PennyLane's native batching | GPU simulators "Batch jobs" section | No | Reduces submission/queue overhead per circuit but does **not** reduce per-circuit compute time — N circuits still cost ~N× the single-circuit compute |
| Native PyTorch integration | No | PyPI `requires_dist` (no `torch` anywhere) | No | Any PyTorch integration must be built entirely by this project, from scratch |
| PyTorch autograd compatibility | No | Same | No | Same |
| Parameter-shift differentiation (qBraid-native) | No | No gradients module found | No | Would have to be hand-implemented (Section C) |
| Adjoint differentiation | No | Not found | No | Not available |
| Backprop through state-vector simulation | No | Section A/C (counts-only output) | No | Not available at any level |
| JAX/TensorFlow gradient integration | No | PyPI `requires_dist` | No | Not available |
| Differentiable simulator interface (any) | No | Sections A-C, exhaustively | No | **This is the single decisive finding of Phase B** |

---

## G. Preliminary mapping to this project's circuits

Both of this project's primary circuits (6-qubit angle, 3-qubit amplitude,
Section 2-3 of `PHASE_A_REPOSITORY_AUDIT.md`) are trivially within every
qBraid backend's qubit-count limit (30-500 qubits depending on backend)
— **qubit capacity was never a question qBraid needed to answer for this
project, and still isn't.** The open questions are exclusively about
execution model (remote job vs. in-process call), output type (shot
counts vs. exact/analytic expectation values), and differentiation (none
provided) — exactly the three things Section A-C above addressed, and
exactly the three things that made CUDA-Q impractical here despite being
numerically correct and installable.

---

## H. Comparison to the CUDA-Q precedent (qualitative, not yet measured)

| Property | CUDA-Q 0.17.0 (already measured) | qBraid-SDK (documented, not yet measured) |
|---|---|---|
| Execution location | **Local** (this machine, CPU or GPU) | **Remote** (vendor cloud or qBraid's own GH200 cluster) for every backend |
| Native batch broadcasting | No (serial loop) | No (`as_batch=True` is sequential-within-one-job, still not a fused call) |
| Backprop/adjoint gradient | No (parameter-shift only, 2 evals/param) | **Not even parameter-shift** — no gradient API of any kind |
| PyTorch integration | None native; a custom `torch.autograd.Function` bridge was built and validated (`experiments/cudaq_predictive/torch_autograd_bridge.py`) | None native; an equivalent custom bridge has not been attempted and would additionally need to handle network latency and shot noise |
| Per-call overhead | Local dispatch overhead only (no network) | Local dispatch **plus** HTTPS round trip **plus** queueing |
| Cost | Free (local compute only) | Free within daily job caps (100-500/day CPU sim; 25-125/day GPU sim), then metered billing |
| Numerical exactness | Exact (state-vector, confirmed to 1e-7 vs. PennyLane) | Internally exact on `gpu-sv`/presumably `qir-sv`, but **only shot-sampled counts are exposed** — exactness is not accessible to the caller without very high shot counts (and associated cost/time) |

**On every axis germane to training feasibility, qBraid's documented
execution model looks at least as unfavorable as CUDA-Q's, and on two
axes (no gradient API at all; execution is remote rather than local) it
looks strictly worse.** This is a conclusion to carry into Phase C/D/E/F
as a specific, falsifiable expectation to test — not yet a verdict:
Phase B is desk research only, and the master prompt's own instruction
is to verify every capability experimentally before concluding, not to
stop at documentation.

---

## I. Unresolved questions for Phase C

1. Does the free `qir-sv` simulator's daily job cap (100-500/day) apply
   per-circuit the same way it does for the GPU simulators, or
   differently? Must be confirmed against the live device catalog once
   an account exists.
2. Is there any undocumented, internal expectation-value or statevector
   return path on `qir-sv`/`gpu-sv` not surfaced in the public docs
   (e.g., a `result.data` field beyond `get_counts()`)? Worth checking
   directly against the installed SDK's `Result` class source in Phase
   C, not assumed absent just because undocumented.
3. What is the actual measured network/queueing latency per job from
   this machine to qBraid's API, independent of simulator compute time?
   This single number will likely dominate every Phase E benchmark
   result for a circuit this small.
4. Does qBraid's own GitHub repository (beyond the hosted docs) reveal
   any experimental/unreleased differentiation feature not yet
   documented on `docs.qbraid.com`? Not checked in this desk-research
   pass; a direct repository read would be the way to confirm or rule
   this out before installation.

---

## J. GO/NO-GO recommendation

**GO for Phase C (isolated environment and installation)**, strictly
limited to:
- `pip install qbraid` (and only the extras actually needed — likely
  none beyond the base package plus possibly `qiskit` for round-tripping
  this project's circuits, since this project's circuits are PennyLane
  `QuantumTape`-native and qBraid's `pennylane` extra only needs
  `pennylane>=0.43`, which the main venv already exceeds — **the
  isolated venv should still get its own copy, per the "never modify
  the main project virtualenv" rule**) into a new, isolated
  `experiments/qbraid/.venv`.
- **No qBraid account/API key is created by this audit** — that step
  needs the user's own action before any `QbraidProvider` call can be
  made at all (Section D.1). Phase C's environment report can audit
  everything installable and inspectable (package versions, SDK
  internals, hardware/driver state, `qbraid.programs`/`qbraid.transpiler`
  behavior on this project's own circuits converted to OpenQASM/Qiskit)
  **without** an account, and should do exactly that first — actual job
  submission (even to the free simulator) is a separate, explicitly-
  approved step requiring the account to exist.

This desk-research phase did not find any capability that would change
the Phase A audit's conclusion that this project's circuits are a poor
structural fit for a remote, shot-based, non-differentiable execution
platform — but per the master prompt's own standard, that conclusion is
not final until Phase D (numerical equivalence) and Phase F (gradient
feasibility) either confirm or overturn it experimentally.
