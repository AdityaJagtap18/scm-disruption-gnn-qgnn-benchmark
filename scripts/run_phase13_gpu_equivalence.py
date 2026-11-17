#!/usr/bin/env python3
"""Phase 13 Item 1 (PennyLane NVIDIA GPU implementation, extended
roadmap): numerical-equivalence validation. Before any speed claim can be
trusted, confirms that `lightning.gpu` (which cannot use this project's
default `diff_method="backprop"` -- see Section 2 of
`docs/results/PHASE_13_PENNYLANE_GPU_REPORT.md`) produces forward outputs
and gradients matching `default.qubit`+`backprop` (the config every prior
phase actually trained with) to numerical tolerance, on the EXACT circuit
this project uses (`quantum.circuit.build_quantum_layer`), for every
ansatz already supported by the frozen-embedding-direct pipeline.

Builds two `TorchLayer`s with the same architecture, copies one's
initial weights onto the other (so both start from literally the same
point, not merely the same distribution), runs the same batch of inputs
through both, and compares forward outputs and input-gradients. Does not
modify `circuit.py` or any config; purely a validation script.

Usage:
    python scripts/run_phase13_gpu_equivalence.py
"""

from __future__ import annotations

import os
import sys

import torch

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from scm_dataset.modeling.quantum.circuit import ALL_ANSATZE, build_quantum_layer  # noqa: E402

N_QUBITS = 6
N_LAYERS = 2
BATCH = 64
SEED = 0


def compare_one_ansatz(ansatz: str) -> dict:
    torch.manual_seed(SEED)
    layer_cpu = build_quantum_layer(
        n_qubits=N_QUBITS, n_layers=N_LAYERS, ansatz=ansatz,
        diff_method="backprop", device_name="default.qubit",
    )
    layer_gpu = build_quantum_layer(
        n_qubits=N_QUBITS, n_layers=N_LAYERS, ansatz=ansatz,
        diff_method="adjoint", device_name="lightning.gpu",
    )
    # Force identical starting weights -- not just identically-distributed.
    with torch.no_grad():
        layer_gpu.weights.copy_(layer_cpu.weights)

    torch.manual_seed(SEED + 1)
    x = torch.randn(BATCH, N_QUBITS, dtype=torch.float64, requires_grad=True)
    x_gpu = x.detach().clone().requires_grad_(True)
    with torch.no_grad():
        layer_cpu.weights.data = layer_cpu.weights.data.double()
        layer_gpu.weights.data = layer_gpu.weights.data.double()

    out_cpu = layer_cpu(x)
    out_gpu = layer_gpu(x_gpu)

    max_output_diff = (out_cpu - out_gpu).abs().max().item()

    out_cpu.sum().backward()
    out_gpu.sum().backward()
    max_input_grad_diff = (x.grad - x_gpu.grad).abs().max().item()
    max_weight_grad_diff = (layer_cpu.weights.grad - layer_gpu.weights.grad).abs().max().item()

    return {
        "ansatz": ansatz,
        "max_output_diff": max_output_diff,
        "max_input_grad_diff": max_input_grad_diff,
        "max_weight_grad_diff": max_weight_grad_diff,
    }


def main() -> None:
    print(f"n_qubits={N_QUBITS} n_layers={N_LAYERS} batch={BATCH}\n")
    rows = []
    for ansatz in ALL_ANSATZE:
        row = compare_one_ansatz(ansatz)
        rows.append(row)
        status = "OK" if max(row["max_output_diff"], row["max_input_grad_diff"], row["max_weight_grad_diff"]) < 1e-6 else "MISMATCH"
        print(f"[{status}] ansatz={ansatz:25s} max_output_diff={row['max_output_diff']:.2e} "
              f"max_input_grad_diff={row['max_input_grad_diff']:.2e} max_weight_grad_diff={row['max_weight_grad_diff']:.2e}")

    all_ok = all(max(r["max_output_diff"], r["max_input_grad_diff"], r["max_weight_grad_diff"]) < 1e-6 for r in rows)
    print(f"\nAll ansatze numerically equivalent (< 1e-6): {all_ok}")


if __name__ == "__main__":
    main()
