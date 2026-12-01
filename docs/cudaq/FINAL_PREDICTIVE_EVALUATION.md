# Phase G: Final Framework Evaluation — CUDA-Q vs. PennyLane

**Research question** (master prompt): can CUDA-Q produce statistically
better supply-chain disruption predictions than the existing PennyLane QGNN
implementation?

**Answer: no — not because CUDA-Q loses a predictive comparison, but
because CUDA-Q 0.17.0 cannot be trained end-to-end on this project's hybrid
QGNN circuits at a practical cost, measured directly (Phase C), not just
projected.** PennyLane `default.qubit`+backprop remains this project's only
viable framework for the circuit scale these models use (3-6 qubits). This
is a negative result for CUDA-Q as a training backend, reached through the
process the master prompt itself specifies for exactly this outcome
(Section 5's feasibility gate): measure a small pilot, and if it is
prohibitively slow, stop and report the measured evidence rather than
force a full comparison.

Per the master prompt's own closing instruction, the six dimensions below
are kept separate rather than collapsed into one verdict.

## 1. Predictive performance

Not comparable between frameworks — no CUDA-Q-trained model exists (see
Section 4). Within PennyLane (the only trained framework), full results are
in `PREDICTIVE_PERFORMANCE_RESULTS.md` / `STATISTICAL_COMPARISON.md`:
amplitude encoding beats angle encoding on every architecture and every
metric (significant for GCN specifically, n=30, Holm-corrected); GAT is the
strongest architecture, significantly ahead of GCN under both encodings.
GAT+amplitude is this project's best configuration to date (PR-AUC 0.889,
MCC 0.745).

## 2. Training efficiency

**Measured** (Phase C, one real training step at this project's actual
batch size, same seed/data/optimizer/loss as every real run in this repo):
CUDA-Q `nvidia` needs 159.8s for one step CUDA-Q would need where PennyLane
needs its *entire* 450-step training run in 26.4s. Extrapolating only the
step count (the per-step cost is measured, not estimated): **~20-44 GPU-hours
per seed, per architecture** for CUDA-Q vs. **26.4 seconds** for PennyLane
— roughly a **2,700x-6,050x slowdown**. Root cause (Phases 4-5 of the prior
CUDA-Q investigation, reconfirmed inside Phase B's working bridge): CUDA-Q
0.17.0 has no native batch broadcasting (every "batch" is a serial Python
loop) and no exact/adjoint gradient for kernel parameters (only
`ParameterShift`, at exactly 2 circuit evaluations per parameter per
sample — 84 evaluations per sample for this project's 42-parameter circuit,
reconfirmed by direct count in Phase B).

## 3. Inference efficiency

Not separately measured in this investigation (Phase C's pilot measured
training steps, which already dominate any plausible inference-time cost at
this same per-circuit rate by orders of magnitude — a single CUDA-Q forward
pass over one real 2048-row batch would itself take on the order of 2
seconds (`nvidia`, from Phase C's `forward_circuit_evals_per_step`), against
PennyLane's sub-millisecond batched forward pass). Not pursued further
given Section 2's training-side conclusion already resolves the framework
question.

## 4. Numerical equivalence

**Confirmed to high precision at every level tested.** Circuit-level
(prior investigation, Phase 3): 20 random cases x 3 circuits x 2 CUDA-Q
targets vs. PennyLane, all within 1e-6 (max deviation 3.1e-7). Gradient-
level (this investigation, Phase B): CUDA-Q bridge outputs and gradients
(w.r.t. both circuit weights and encoded inputs) match PennyLane to ~1e-7
on identical inputs, and match independent finite differences
(`torch.autograd.gradcheck`). CUDA-Q's `nvidia` and `qpp-cpu` targets agree
with each other to 3.2e-7. There is no numerical-correctness concern with
CUDA-Q at this circuit scale — the blocker is purely computational cost,
not correctness.

## 5. Gradient correctness

**Fully established** (Phase B): the `torch.autograd.Function` bridge
differentiates correctly with respect to both circuit weights and
encoded inputs, verified three independent ways (finite-difference,
cross-framework, and in-situ during Phase C's actual training steps, which
ran 6 real optimizer steps with no NaN/Inf and a correctly decreasing
loss). CUDA-Q's `ParameterShift` estimator is not an approximation issue
here — it is exact for the rotation gates this circuit uses, confirmed by
the ~1e-7 agreement with PennyLane's exact backprop gradient.

## 6. Framework-specific limitations

- **CUDA-Q 0.17.0**: no native batch-argument broadcasting; no PyTorch-
  autograd-integrated differentiation path (no `TorchLayer` equivalent); no
  exact/adjoint gradient method exposed for kernel parameters (only
  parameter-shift and finite-difference estimators). Both are structural
  API gaps, not implementation bugs on this project's side — confirmed by
  direct inspection of `cudaq`'s public API (prior investigation, Phase 5).
  The master prompt's own stated conditions for revisiting this conclusion
  (native batch broadcasting, or a PyTorch-autograd-integrated diff method)
  do not hold in 0.17.0.
- **PennyLane `default.qubit`+backprop**: requires exact (shot-free)
  simulation and a `backprop`-compatible device to get this efficiency —
  would not carry over unchanged to real quantum hardware or a shot-based
  simulator, a limitation this project has not needed to confront because
  it has never targeted hardware execution.

## What was and was not run, for reproducibility

| Master-prompt phase | Status |
|---|---|
| A: repository audit | Done — `PREDICTIVE_EXPERIMENT_PROTOCOL.md` |
| B: autograd bridge + gradient validation | Done, all checks passed — `GRADIENT_BRIDGE_VALIDATION.md` |
| C: feasibility pilot | Done, measured NO-GO for full training — `PREDICTIVE_EXPERIMENT_PROTOCOL.md` Section 7 |
| D: full controlled CUDA-Q training (Experiment A) | **Not run** — Phase C's measured result made this explicitly not worth the ~20-44 GPU-hours/cell it would cost, per the master prompt's own feasibility-gate instruction |
| E: CUDA-Q-optimized training (Experiment B) | **Not run** — deferred; nothing in CUDA-Q 0.17.0's documented API suggests a configuration that closes a ~2,700x gap, so this was not treated as higher priority than finishing the evaluation on the data already available |
| F: evaluate_predictions.py / statistical_analysis.py | Done, PennyLane arms only (30 seeds x 6 arms) — `PREDICTIVE_PERFORMANCE_RESULTS.md` / `STATISTICAL_COMPARISON.md` |
| G: final evaluation | This document |

No existing result was overwritten; every new output lives under
`experiments/cudaq_predictive/` with its own identifiers, per the master
prompt's experimental-integrity rules.

## Recommendation

**Retain PennyLane `default.qubit`+backprop as this project's execution
framework.** Do not adopt CUDA-Q 0.17.0 for training this project's hybrid
QGNN circuits — not as a negative impression, but as a measured conclusion
with a reproducible pilot behind it. If CUDA-Q later adds native batch
broadcasting or a PyTorch-autograd-integrated exact-gradient path (the same
two conditions the prior investigation already named), re-running
`feasibility_pilot.py` against that version is the fastest way to find out
whether the conclusion still holds — it was built to be rerun, not just
read.
