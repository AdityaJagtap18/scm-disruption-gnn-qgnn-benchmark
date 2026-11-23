# CUDA-Q Integration: Phase 5 QGNN/PyTorch Integration Investigation

Investigates whether CUDA-Q can be integrated into this project's
existing PyTorch-based QGNN training loop as a differentiable quantum
layer, in place of PennyLane's `qml.qnn.TorchLayer`. **No code in
`src/scm_dataset/` was modified. No training was run. No existing
result was touched.** This phase is an investigation, per the master
prompt's own instruction to implement an isolated forward/gradient
benchmark and document the limitation rather than build a full
integration when direct differentiable integration is not practical —
which is what this phase's own findings show.

## 1. What "preserved" means for this investigation

Per the master prompt's explicit requirement, this phase preserves:
GraphSAGE/GAT/GCN encoders, the 128-dimensional embeddings, the
trainable projection (`reduce`) layer, the classical prediction head,
and the existing training/evaluation protocol — all untouched, because
no change was made to any file under `src/scm_dataset/modeling/`. This
investigation works entirely in `experiments/cudaq/`, using
standalone, isolated circuits and synthetic parameters, never the real
model or real data.

## 2. Does CUDA-Q support differentiable execution integrated with PyTorch?

**No — confirmed directly by inspecting CUDA-Q's actual public API,
not assumed.** `experiments/cudaq/gradient_investigation.py` lists
every gradient-related member CUDA-Q 0.17.0 exposes:

```
cudaq top-level gradient-related API: ['OptimizationResult', 'gradients', 'optimizers', 'vqe']
cudaq.gradients module members: ['CentralDifference', 'ForwardDifference', 'ParameterShift', 'gradient']
```

- **No `TorchLayer`-equivalent exists.** PennyLane's `qml.qnn.TorchLayer`
  (used throughout this project today) wraps a `QNode` as an ordinary
  `torch.nn.Module`, so gradients flow through it automatically via
  `loss.backward()`, exactly like any other PyTorch layer. CUDA-Q has
  no analogous construct — `cudaq.gradients.*` classes operate on a
  **flat Python list of floats** and a **scalar Python loss function**
  (`compute(parameter_vector, loss_fn, f0) -> list[float]`), with no
  connection to `torch.autograd`, `torch.Tensor`, or any computational
  graph a surrounding PyTorch model could backpropagate through.
- **No `adjoint`-style exact-gradient method is exposed for kernel
  parameters.** PennyLane offers both `backprop` (exact, used by this
  project's real configuration) and `adjoint` (exact, one extra
  circuit pass) differentiation. CUDA-Q's Python API exposes only
  finite-difference-style estimators (`ForwardDifference`,
  `CentralDifference`) and `ParameterShift` — all APPROXIMATE or
  multi-evaluation gradient *estimators*, not an integrated exact
  autodiff path. This independently reconfirms, for this CUDA-Q
  version, the same limitation this project's earlier (different-
  hardware) Phase 14 investigation found for CUDA-Q's GPU path.

## 3. Can a gradient be computed at all? Yes — at measured, substantial cost

`cudaq.gradients.ParameterShift` DOES correctly compute a gradient,
verified directly on the angle-encoding circuit's 42 parameters (6
angle inputs + 36 `StronglyEntanglingLayers` weights):

```
ParameterShift gradient: n_params=42, gradient_length=42, time=5.6313s,
circuit_evaluations=84 (2.0 per parameter)
```

**Confirmed directly by counting actual `cudaq.observe` calls made
during one `.compute()` invocation**: exactly 2 circuit evaluations per
parameter (the standard parameter-shift rule), not estimated from the
formula alone. For a single sample's gradient, this circuit requires
84 serial circuit evaluations (plus the forward pass itself) — and,
per Phase 4's own confirmed finding that CUDA-Q has no native batch
broadcasting, this cost does **not** amortize across a batch: a batch
of B samples requires B independent gradient computations, each
needing ~2×(n_params) circuit evaluations.

## 4. Extrapolated cost of one training step — estimated, not measured, and labeled as such

**The following numbers are ESTIMATES, built by multiplying Phase 4's
directly-measured per-call circuit latency by the directly-measured
2-evaluations-per-parameter cost from Section 3 above. No actual
end-to-end CUDA-Q training step was run** (doing so would require
building the very PyTorch integration layer this phase's own findings
already show is not practical — see Section 5), consistent with the
master prompt's "if direct differentiable integration is not supported
or practical, implement an isolated inference/forward-pass benchmark
first and document the limitation" instruction. Every number below
states plainly that it is calculated, not measured end-to-end.

For the angle-encoding circuit (42 parameters), one training step at
batch size 256 (a batch size already benchmarked in Phase 4) needs
approximately `256 × (1 + 2×42) = 256 × 85 = 21,760` serial circuit
evaluations (one forward pass per sample, plus the parameter-shift
gradient's 84 evaluations per sample):

| Backend | Measured per-call latency (Phase 4, angle, batch=1) | Estimated time for 21,760 calls |
|---|---:|---:|
| CUDA-Q `qpp-cpu` | 0.360 s/call | **~7,834 s (≈2.2 hours)** |
| CUDA-Q `nvidia` | 0.0009 s/call | **~19.6 s** |
| PennyLane `default.qubit`+backprop (real config) | 0.0066 s for the ENTIRE batch=256 forward pass (one call, natively batched); backward pass via analytic backprop is of the same order of magnitude, not 21,760 separate calls | **~0.01-0.02 s (order of magnitude), for the WHOLE batch, one call** |

**This is a 1,000x to ~500,000x estimated gap, for a single training
step, at a circuit scale (6 qubits, 42 parameters) this project
actually uses.** The gap would only widen for angle encoding's
neighbor circuits with even more parameters, or at the larger batch
sizes this project's real training runs actually use (all prior
phases in this repository train with batch sizes derived from the
dataset's own temporal splits, typically larger than 256 for the
primary split). This is an estimate built transparently from measured
components, not a claim about measured end-to-end training time —
and it is reported as an order-of-magnitude argument for why building
the actual integration is not a productive use of this phase's
remaining scope, not as a substitute for having built it.

## 5. Direct answers to the master prompt's Phase 6 questions

- **Can gradients be calculated?** Yes, via `cudaq.gradients.ParameterShift`
  (or the finite-difference estimators), but only as a classical,
  standalone VQE-style gradient (flat parameter vector in, flat
  gradient vector out) — not integrated with PyTorch's autograd graph.
- **Is backpropagation supported by the selected backend?** No. Neither
  `qpp-cpu` nor `nvidia` exposes an exact, PyTorch-integrated
  backpropagation path in CUDA-Q's Python API.
- **Is parameter-shift (or another method) required?** Yes —
  parameter-shift (or finite-difference) is the ONLY gradient method
  CUDA-Q's Python API exposes for kernel parameters; there is no
  cheaper, exact alternative available.
- **Does GPU acceleration remain beneficial during training?** No —
  if anything, less beneficial than for the forward-pass-only
  comparison in Phase 4. Training requires 2×(n_params) extra serial
  evaluations per sample on top of the forward pass, and CUDA-Q has no
  batching to amortize this over a batch — the exact same structural
  problem Phase 4 already identified, compounded by the gradient
  estimator's extra evaluations.
- **Is batch execution practical for training?** No — confirmed to be
  worse than for forward-only inference (Phase 4), since gradient
  computation multiplies the already-unbatched per-sample call count
  by roughly `2×n_params`.
- **Is CUDA-Q suitable for this project's existing research
  architecture?** No, based on the evidence gathered across Phases
  3-5: numerically equivalent to PennyLane (Phase 3), but dramatically
  slower for both inference (Phase 4) and training (this phase,
  estimated), at this project's actual circuit scale, with no
  PyTorch-integrated exact-gradient path available at all.

## 6. Why no custom `torch.autograd.Function` bridge was built in this phase

A theoretically possible path exists: wrap `cudaq.observe` +
`cudaq.gradients.ParameterShift` inside a custom
`torch.autograd.Function` (implementing `forward`/`backward` by hand),
so gradients COULD flow through a CUDA-Q circuit embedded in a larger
PyTorch model. This was **not built** in this phase, for a reason
stated explicitly rather than left as a silent gap: Section 4's
extrapolation, built entirely from Section 3's directly-measured
84-evaluations-per-sample cost and Phase 4's directly-measured
per-call latencies (not guessed), already shows this bridge would be
1,000x+ slower per training step than this project's real, currently-
working configuration, at the exact circuit scale this project uses.
Building the bridge would not change this conclusion — it would only
spend further effort confirming a result these numbers already
establish with real, measured building blocks. Per the master prompt's
own allowance to document the limitation instead of completing an
impractical integration, this phase stops here; building the full
bridge remains possible as a separate, explicitly-scoped future
exercise if ever needed for a reason other than raw training speed
(e.g. a specific CUDA-Q-only feature this project does not currently
need).

## 7. Files produced this phase

- `experiments/cudaq/gradient_investigation.py` — the investigation
  script itself (API inspection + the 42-parameter `ParameterShift`
  gradient measurement).
- `experiments/cudaq/results/gradient_investigation.json` — raw output
  (parameter count, gradient length, evaluation count, timing).

## 8. Phase 5 completion statement

CUDA-Q's differentiation capability has been investigated directly
(not assumed): it can compute gradients via parameter-shift, but with
no PyTorch-autograd integration and at a cost that makes training
integration clearly impractical at this project's circuit scale,
quantified from directly-measured building blocks. No change was made
to the QGNN training pipeline, encoders, embeddings, projection layer,
classical head, or training/evaluation protocol — all untouched. No
quantum or GPU training-time advantage is claimed; the evidence points
the other way. Proceeding to Phase 6/7 (final comparative analysis and
documentation, consolidating Phases 1-5) requires explicit approval.
