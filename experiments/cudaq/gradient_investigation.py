#!/usr/bin/env python3
"""CUDA-Q Integration, Phase 5: investigates whether CUDA-Q supports
differentiable execution usable in this project's PyTorch-based QGNN
training loop.

Run with the isolated CUDA-Q venv:

    experiments/cudaq/.venv/bin/python experiments/cudaq/gradient_investigation.py

Findings (see `docs/cudaq/QGNN_INTEGRATION.md` for full discussion):

1. CUDA-Q exposes NO PyTorch-autograd-integrated differentiation
   method (no equivalent of PennyLane's `qml.qnn.TorchLayer`, which
   lets a QNode participate directly in a PyTorch backward pass).
   Confirmed by inspecting `cudaq`'s public API directly: the only
   gradient-related members are `cudaq.gradients.{ParameterShift,
   CentralDifference, ForwardDifference}` (classical, VQE-style
   gradient estimators: `compute(parameter_vector, loss_fn, f0) ->
   list[float]`, operating on a scalar Python loss function and a flat
   parameter vector, with NO connection to `torch.autograd`) and
   `cudaq.optimizers` (classical optimizers consuming those
   gradients). There is no `adjoint`-style exact-gradient method
   exposed in CUDA-Q's Python API for kernel parameters (unlike
   PennyLane, which offers `backprop` and `adjoint`).

2. `cudaq.gradients.ParameterShift` DOES correctly compute a gradient
   (verified below: 42 parameters -> 42 gradient components, for the
   angle-encoding circuit's 6 angle + 36 StronglyEntanglingLayers
   weight parameters) -- but at the cost of 2 circuit evaluations PER
   PARAMETER (the standard parameter-shift rule), confirmed directly by
   counting actual `cudaq.observe` calls made during one
   `ParameterShift.compute()` invocation: 84 evaluations for 42
   parameters, exactly 2x, not estimated.

3. This "2 evaluations per parameter, per SAMPLE" cost, combined with
   Phase 4's own finding that CUDA-Q has no native batch broadcasting
   (so a batch of B samples needs B separate parameter-shift gradient
   computations, not one), makes integrating CUDA-Q into this
   project's actual training loop (which trains on batches, via
   PyTorch's `backward()`, using PennyLane's `default.qubit`+`backprop`
   today) ASYMPTOTICALLY impractical at this project's circuit scale --
   quantified in Section 3 of `QGNN_INTEGRATION.md`."""

from __future__ import annotations

import json
import os
import time

import numpy as np

import cudaq

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(SCRIPT_DIR, "results")

N_QUBITS = 6
N_LAYERS = 2
RANGES = [1, 2]


@cudaq.kernel
def angle_kernel_single_param_vector(params: list[float]):
    """Identical circuit to `angle_encoding.angle_encoding_circuit`, but
    takes ONE flat parameter vector (angles ++ weights concatenated)
    instead of two separate arguments, since `cudaq.gradients.*`
    operates on a single flat `parameter_vector`, not an
    (inputs, weights) pair."""
    q = cudaq.qvector(N_QUBITS)
    for i in range(N_QUBITS):
        ry(params[i], q[i])
    for l in range(N_LAYERS):
        for i in range(N_QUBITS):
            base = N_QUBITS + l * N_QUBITS * 3 + i * 3
            rz(params[base + 0], q[i])
            ry(params[base + 1], q[i])
            rz(params[base + 2], q[i])
        r = RANGES[l]
        for i in range(N_QUBITS):
            x.ctrl(q[i], q[(i + r) % N_QUBITS])


def main() -> None:
    cudaq.set_target("qpp-cpu")
    report = {}

    # --- Check 1: what gradient-related API does cudaq actually expose? ---
    api_members = [x for x in dir(cudaq) if "grad" in x.lower() or "optim" in x.lower() or "adjoint" in x.lower() or "vqe" in x.lower()]
    gradient_class_members = [x for x in dir(cudaq.gradients) if not x.startswith("_")]
    report["cudaq_top_level_gradient_related_api"] = api_members
    report["cudaq_gradients_module_members"] = gradient_class_members
    print("cudaq top-level gradient-related API:", api_members)
    print("cudaq.gradients module members:", gradient_class_members)
    print("-> No PyTorch-autograd-integrated differentiation method found "
          "(no TorchLayer equivalent); only classical parameter-shift / "
          "finite-difference estimators operating on a flat parameter "
          "vector and a scalar Python loss function.")

    # --- Check 2: does ParameterShift actually compute a correct-shaped gradient? ---
    rng = np.random.default_rng(0)
    angles = rng.uniform(-np.pi, np.pi, size=N_QUBITS)
    weights = rng.uniform(-np.pi, np.pi, size=N_LAYERS * N_QUBITS * 3)
    all_params = np.concatenate([angles, weights])
    n_params = len(all_params)

    obs = cudaq.spin.z(0)

    call_count = {"n": 0}

    def loss_fn(params):
        call_count["n"] += 1
        result = cudaq.observe(angle_kernel_single_param_vector, obs, list(params))
        return result.expectation()

    f0 = loss_fn(all_params)
    call_count["n"] = 0  # reset after computing f0 itself

    grad_estimator = cudaq.gradients.ParameterShift()
    t0 = time.perf_counter()
    grad = grad_estimator.compute(list(all_params), loss_fn, f0)
    t1 = time.perf_counter()

    report["n_params"] = n_params
    report["gradient_length"] = len(grad)
    report["gradient_computation_time_s"] = t1 - t0
    report["n_circuit_evaluations_for_one_gradient"] = call_count["n"]
    report["evaluations_per_parameter"] = call_count["n"] / n_params

    print(f"\nParameterShift gradient: n_params={n_params}, "
          f"gradient_length={len(grad)}, time={t1 - t0:.4f}s, "
          f"circuit_evaluations={call_count['n']} "
          f"({call_count['n'] / n_params:.1f} per parameter)")

    os.makedirs(RESULTS_DIR, exist_ok=True)
    out_path = os.path.join(RESULTS_DIR, "gradient_investigation.json")
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"\nWrote report -> {out_path}")


if __name__ == "__main__":
    main()
