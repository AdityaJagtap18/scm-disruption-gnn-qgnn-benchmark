# Phase B: CUDA-Q <-> PyTorch Autograd Bridge, Gradient Validation

Status: **Phase B complete and passing.** This is a correctness-only phase —
no model training occurred. Per the master prompt's phase gates, work stops
here for approval before Phase C (a small-scale, real feasibility *training*
pilot).

## 1. Environment

Building the bridge requires `cudaq` and `torch` importable in the **same**
process. Neither existing environment satisfied this: the main project
`.venv` has `torch`/`pennylane` but not `cudaq`; `experiments/cudaq/.venv`
(the isolated venv from CUDA-Q Integration Phases 1-7) has `cudaq` but not
`torch`. **CPU-only `torch==2.15.0+cpu` was installed into
`experiments/cudaq/.venv`** (`pip install torch --index-url
https://download.pytorch.org/whl/cpu`) — the only environment change made
this phase. The main project `.venv` and its pinned `torch==2.14.0+cu130` /
`pennylane==0.45.1` are untouched; the PennyLane side of every check below
still runs as a **separate subprocess using the main venv**, identical to the
pattern `experiments/cudaq/validate_equivalence.py` already established in
Phase 3 (numerical-only validation).

## 2. Deliverables

- [`experiments/cudaq_predictive/torch_autograd_bridge.py`](../../experiments/cudaq_predictive/torch_autograd_bridge.py) —
  `CudaQAngleCircuitFunction(torch.autograd.Function)` for this project's
  primary angle-encoding circuit (`N_QUBITS=6`, `N_LAYERS=2`,
  `strongly_entangling`, identical to `experiments/cudaq/angle_encoding.py` /
  `gradient_investigation.py`'s circuit). Forward: one `cudaq.observe` call
  per batch sample against all 6 `PauliZ` observables at once. Backward: one
  `cudaq.gradients.ParameterShift.compute()` call per sample, on the
  upstream-gradient-weighted scalar loss `sum_j grad_output[j] * <Z_j>` (a
  vector-Jacobian-product construction), yielding the gradient w.r.t. *both*
  the encoded-input angles and the circuit weights in one pass per sample.
  Also exposes `CudaQAngleEncodingLayer(torch.nn.Module)`, a drop-in
  trainable layer wrapping the Function with a `StronglyEntanglingLayers`-
  shaped `weights` parameter.
- [`experiments/cudaq_predictive/pennylane_gradient_reference.py`](../../experiments/cudaq_predictive/pennylane_gradient_reference.py) —
  reference-side helper (main venv) computing the same forward value and the
  same upstream-weighted-sum gradient via the project's actual
  `quantum_encoding.circuit_builder.build_encoding_quantum_layer("angle", ...)`
  TorchLayer (never a reimplementation).
- [`experiments/cudaq_predictive/gradient_validation.py`](../../experiments/cudaq_predictive/gradient_validation.py) —
  orchestrates the three checks below; writes
  `experiments/cudaq_predictive/results/gradient_validation.json`.

Run (isolated venv only — it shells out to the main venv itself for Check 2):

```
experiments/cudaq/.venv/bin/python experiments/cudaq_predictive/gradient_validation.py
```

## 3. Results (10 random test cases, seed=7, shared weights + per-sample angles/upstream-gradient, exactly mirroring one real training batch)

| Check | Result |
|---|---|
| **1. Finite-difference** (`torch.autograd.gradcheck`, double precision, 2-sample sub-batch, both `angles` and `weights` under test) | **PASSED** |
| **2. Cross-framework vs. PennyLane** (`default.qubit`+backprop, identical angles/weights/upstream-gradient) | **PASSED** — max abs diff: expvals `1.06e-7`, grad w.r.t. angles `1.10e-7`, grad w.r.t. weights `3.15e-7` (tolerance `1e-5`) |
| **3. CUDA-Q `nvidia` target execution** | **Confirmed executing** — output matches `qpp-cpu` to `3.2e-7` (tolerance `1e-6`, same exact-statevector computation on a different simulator), **761 MiB GPU memory allocated** during the call (`nvidia-smi`-measured, not framework-reported) — this, not utilization%, is the real confirmation the GPU target ran rather than silently falling back; mean/peak utilization read 2%, expected and already documented as a Phase-4 caveat for a circuit this small and this briefly executed |

**Backward circuit-evaluation count, measured directly (not estimated):** 840
for 10 samples = exactly 84 per sample = exactly 2 x 42 parameters (6 angles +
36 `StronglyEntanglingLayers` weights) — matches CUDA-Q Integration Phase 5's
prior finding (`docs/cudaq/QGNN_INTEGRATION.md`) exactly, now reconfirmed
inside an actual working `torch.autograd.Function`, not a standalone
investigation script.

## 4. A real bug found and fixed along the way (worth recording)

The first version of the PennyLane cross-check reference produced
`angles.grad is None` after a successful `backward()` call — not an error,
just silently absent. Root cause: the reference script built the input
tensor as `torch.tensor(case["angles"], requires_grad=True).unsqueeze(0)`.
`unsqueeze` returns a **non-leaf view**; PyTorch only populates `.grad` on
leaf tensors (or tensors with `.retain_grad()` called), so the *view's*
`.grad` is always `None` by design, silently, regardless of whether the
underlying computation is differentiable. Fixed by constructing the
`(1, N_QUBITS)` tensor directly (`torch.tensor([case["angles"]],
requires_grad=True)`) so it is itself the leaf. This was a bug in the
*validation harness*, not in PennyLane or in the CUDA-Q bridge — recorded
here because several hours of bridge-side debugging (in-place `copy_`,
dtype-cast ordering, parameter re-assignment) were spent on the wrong
hypothesis before this was isolated; none of those were the actual cause.

## 5. What this does and does not establish

**Established**: the bridge is numerically correct (matches PennyLane to
~1e-7, matches independent finite differences), differentiates correctly
with respect to both circuit weights and encoded inputs (satisfying the
master prompt's Phase B requirement), and the `nvidia` target genuinely
executes (not a silent CPU fallback). The exact circuit-evaluation cost of
one gradient (2 x n_params per sample, no batch broadcasting) is reconfirmed
inside working bridge code.

**Not established — deferred to Phase C by design**: whether running this
bridge inside the project's real training loop (batch size 256, `Adam`,
100 epochs, `BCEWithLogitsLoss`) is practically fast enough to train on. The
prior CUDA-Q investigation's ~1,000x-500,000x slowdown figure
(`docs/cudaq/QGNN_INTEGRATION.md`) was an *extrapolation* from separately
measured components, explicitly labeled as such. Phase C will run this exact
bridge through a small number of real training steps on GraphSAGE+angle
encoding, one seed, the real primary split, and report a *measured* time per
step and per epoch — the number that actually resolves feasibility, not a
projection from it.

## 6. Next step

Stop here for approval. Phase C executes real (small-scale) training steps
through this bridge and should have its expected runtime discussed before
being launched, consistent with not launching training unprompted.
