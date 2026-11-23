# Phase F: Gradient and PyTorch Integration Feasibility

Master prompt: "qBraid Integration & Feasibility Evaluation for Hybrid
QGNN." Per the master prompt's own gate ("Only proceed if the qBraid
execution interface provides a plausible differentiable training
path... Do not implement a custom bridge until its execution cost and
feasibility are understood"): Phase B already established qBraid has
no native differentiation API at all, and Phase E already measured the
per-circuit-evaluation cost precisely enough to compute, in advance,
what a hand-built parameter-shift bridge would cost. This phase tests
that prediction for real, on a deliberately small slice (2 of the
circuit's 42 parameters, not all 42), rather than building a full
production bridge whose cost is already known to be prohibitive before
writing it.

**Budget**: 6 new qBraid jobs (4 on the free `qir-sv`, 2 on `gpu-sv`,
its own separate daily allowance) — both circuit evaluations each
require for a parameter's gradient (parameter-shift needs exactly 2 per
parameter, always, by the Pauli-generator shift rule; this is not an
approximation that changes with more samples).

---

## 1. Method

1. [`pennylane_gradient_reference.py`](../../experiments/qbraid/pennylane_gradient_reference.py) (main venv, free, local): for
   one fixed test case (angle circuit, seed 5150), computes the EXACT
   gradient of an upstream-weighted scalar loss
   (`loss = sum_i grad_output_i * expval_i` — the same
   vector-Jacobian-product construction the CUDA-Q investigation's own
   bridge uses, so results are directly comparable) with respect to
   ALL 42 parameters (6 encoded input angles + 36
   `StronglyEntanglingLayers` weights), using this project's real,
   unmodified `quantum_encoding.circuit_builder` code and PennyLane's
   exact `default.qubit`+backprop autograd.

   **A real bug was hit and fixed while writing this reference**,
   worth recording because it is the exact same bug the CUDA-Q
   investigation already found and documented
   (`docs/cudaq/GRADIENT_BRIDGE_VALIDATION.md` Section 4): constructing
   the input tensor via `torch.tensor(input_vec).unsqueeze(0)` returns
   a non-leaf view, so `.grad` is silently `None` after `backward()`.
   Fixed the same way CUDA-Q's own fix did: construct the `(1,
   N_QUBITS)` tensor directly as a leaf. Reproducing an already-known
   bug independently, then fixing it the same way, is itself a small
   confirmation that the underlying PyTorch behavior is consistent
   across this project's two quantum-backend investigations — not a
   new finding, but worth noting rather than silently correcting.

2. [`gradient_feasibility.py`](../../experiments/qbraid/gradient_feasibility.py) (qBraid venv): for exactly 2 of those 42
   parameters — `weights[0,0,0]` and the encoded `input_angle[0]` —
   computes THREE independent values and compares them:
   - **PennyLane exact** (from step 1, reused, not recomputed)
   - **Local exact finite-difference** (`qiskit.quantum_info.Statevector`,
     central difference, `eps=1e-6` — independent of PennyLane's
     autograd machinery entirely, the master prompt's own explicit
     "compare against finite differences" requirement)
   - **qBraid shot-based parameter-shift** (real jobs: `θ±π/2`, the
     standard exact rule for Pauli-generator rotation gates, applied to
     real shot-sampled expectation values from `qbraid:qbraid:sim:qir-sv`
     and, for the weight parameter only, also `qbraid:qbraid:sim:gpu-sv`)

---

## 2. Results

| Parameter | Device | PennyLane exact | Local exact finite-diff | qBraid shot-based | Deviation vs. exact | In shot-noise σ (expected ≈0.068) |
|---|---|---:|---:|---:|---:|---:|
| `weights[0,0,0]` | `qir-sv` (CPU) | -0.3336 | -0.3336 | -0.4107 | -0.0771 | 1.14σ |
| `input_angle[0]` | `qir-sv` (CPU) | +0.1161 | +0.1161 | +0.1929 | +0.0768 | 1.14σ |
| `weights[0,0,0]` | `gpu-sv` (GPU, remote GH200) | -0.3336 | -0.3336 | -0.2785 | +0.0551 | 0.82σ |

**PennyLane's exact (backprop) gradient and the independent local
exact finite-difference agree PERFECTLY** (identical to 4 decimal
places) — confirming, as the CUDA-Q investigation's own validation
already established for that framework, that parameter-shift and
backprop compute the SAME exact quantity for these Pauli-generator
rotation gates; this is not new evidence specific to qBraid, it is a
sanity check on the reference itself, and it passed.

**qBraid's shot-based estimates deviate from exact by 0.055-0.077 —
all within 1.14σ of the deviation shot noise alone would be expected to
produce at 2,000 shots** (computed directly from this test case's own
`grad_output` values, not assumed: `std(grad) ≈ sqrt(2·Σgo²/shots)/2 ≈
0.068`). **This is the statistical signature of a correct gradient
computation limited only by shot noise — not a bug, not a wrong
convention, not a sign error.** `NaN`/`Inf` check: clean (`any_nan:
false, any_inf: false`) across every value computed.

**Research Questions 5 and 6, answered directly**: "Can gradients be
propagated through the quantum circuit?" — **yes**, confirmed with real
qBraid-executed circuits, for both a circuit weight and an encoded
input, matching the exact reference within shot noise. "Can it
integrate with PyTorch autograd?" — **only via a hand-built bridge**
(the parameter-shift evaluator above, structured exactly as a
`torch.autograd.Function.backward()` would need to call it, using the
same upstream-`grad_output`-weighted construction PyTorch's own
autograd passes to `backward()`) — qBraid itself still provides nothing
natively (reconfirmed, consistent with Phase B/C).

---

## 3. Execution cost — measured, then extrapolated to this project's real scale

| Measurement | Value |
|---|---|
| Time for 2 shifted-circuit evaluations, `weights[0,0,0]`, `qir-sv` | 13.7s + 13.9s = 27.6s |
| Time for 2 shifted-circuit evaluations, `input_angle[0]`, `qir-sv` | 13.5s + 13.6s = 27.1s |
| Time for 2 shifted-circuit evaluations, `weights[0,0,0]`, `gpu-sv` (remote GH200) | 18.8s + 13.9s = 32.7s |

Consistent with Phase E's *second* (slower) measurement session (~14-16s/job), not Phase D's faster one (~4-16s/job) — reconfirming Phase E's own finding that per-job latency is itself unstable, not merely slow-but-predictable.

**Extrapolated (NOT measured — every parameter costs the same 2
evaluations by the shift rule itself, so this is a direct
multiplication, not a statistical model like Phase E's batch-size
range) full-circuit gradient cost, one sample, `qir-sv`:**

```
42 parameters x 2 evaluations x ~27.35s/evaluation-pair-half
  = 42 x 27.35s ≈ 1,149s ≈ 19.1 minutes, for ONE sample's gradient alone
```

**Extrapolated to this project's real training configuration (batch
size 2,048, one optimizer step):**

```
forward pass:  2,048 circuit evaluations (no batching on qir-sv, confirmed Phase D/E)
backward pass: 2,048 samples x 84 evaluations/sample = 172,032 evaluations
total:         174,080 circuit evaluations

at ~13.5-18.8s per evaluation (this phase's own measured range):
  174,080 x 13.5s ≈ 2,350,080s ≈ 653 hours ≈ 27.2 days  (lower bound)
  174,080 x 18.8s ≈ 3,272,704s ≈ 909 hours ≈ 37.9 days  (upper bound)

— for a SINGLE optimizer step, not a full epoch, not the 450-step run
PennyLane finishes in 26.4 seconds total.
```

**Side-by-side with the already-rejected CUDA-Q backend** (both
numbers for the identical batch=2048, 42-parameter angle circuit, one
optimizer step):

| Backend | Measured/extrapolated cost for ONE step |
|---|---|
| PennyLane `default.qubit`+backprop (actual production config) | **26.4 seconds — for the entire 450-step run**, not one step |
| CUDA-Q `nvidia` (local GPU, already rejected) | 159.8 seconds (measured directly, `docs/cudaq/PREDICTIVE_EXPERIMENT_PROTOCOL.md`) |
| qBraid `qir-sv` (this phase's measurement, extrapolated) | **~653-909 hours (27-38 days)** |

qBraid's extrapolated per-step cost is **~15,000-20,000x worse than
CUDA-Q's already-rejected number**, and CUDA-Q itself was already
~2,700-6,050x slower than PennyLane's real run. The root cause is the
same one Phase E already identified and this phase now confirms at the
gradient level too: every circuit evaluation (forward OR one half of
one parameter's shift) pays a full, independent, unbatchable network
round trip, and `qir-sv` has no batching mechanism at all to amortize
any of it (Phase D/E). `gpu-sv`'s real native batching (Phase E,
confirmed again not used here beyond the 2-job GPU check) would reduce
this by roughly the same ~32% observed in Phase E — nowhere near enough
to change the conclusion.

---

## 4. PyTorch integration — what was and was not built

**Validated**: the exact numerical ingredients a `torch.autograd.Function`
wrapping qBraid execution would need — a forward evaluator (real qBraid
job → counts → expectation values) and a backward evaluator (parameter-
shift via two more real qBraid jobs per parameter, combined with the
upstream `grad_output` PyTorch's own autograd would supply to
`.backward()`) — both work correctly, end to end, with real network
calls, matching the exact reference within shot noise, for both a
circuit-weight parameter and an encoded-input parameter.

**Not built this phase**: an actual `nn.Module`/`torch.autograd.Function`
wiring the real `Linear(128,6) → π·tanh → quantum circuit → Linear(6,1)`
chain together (the CUDA-Q investigation's own
`experiments/cudaq_predictive/torch_autograd_bridge.py` is the template
such a thing would follow). Building it was judged not worth doing
this phase: Section 3's extrapolation already shows the resulting
bridge would cost 27-38 days for a single training step — deciding
whether to spend engineering effort wiring up a bridge already known to
be this far outside any practical budget is exactly the judgment call
the master prompt's own Phase G gate exists to make, and the number is
already decisive without building the wiring.

---

## 5. GO/NO-GO recommendation for Phase G

**NO-GO.** Phase G's own stated gate ("Only proceed if... Estimated
training time is reasonable") is not met, by a margin of four to five
orders of magnitude — not a close call, and not resolved by any
plausible optimization available in Phase G's own scope (reducing
shots, using `gpu-sv`'s batching, or any combination) given the
root cause (per-evaluation network/queue overhead, confirmed three
separate times now — Phase D, Phase E, and this phase — at latencies
ranging 4-24 seconds depending on server conditions) is structural to
the platform's remote job-submission model, not a configuration choice
this project controls.

Per the master prompt's own Section 13 instructions, this is reported
as a clear, evidence-based recommendation rather than skipped silently:
**do not run Phase G's real QGNN feasibility pilot.** The reasons
CUDA-Q was already rejected (no native batching, no PyTorch-integrated
exact/adjoint gradient, per-circuit overhead that dominates at this
circuit scale) all apply to qBraid too, and qBraid adds a fourth,
independent problem CUDA-Q did not have: every execution is a network
round trip to a remote service, with measured latency that is not even
stable session to session (4-24 seconds observed across three separate
measurement sessions today, same circuits, same account). Proceeding to
Phase F's final deliverable — `docs/qbraid/FINAL_QBRAID_EVALUATION.md`
— is the appropriate next step, not a pilot whose outcome this phase's
own numbers already determine.
