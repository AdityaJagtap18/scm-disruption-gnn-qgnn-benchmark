#!/usr/bin/env python3
"""Phase 13 Item 2 (PennyLane NVIDIA GPU implementation, extended
roadmap): honest scaling benchmark. The Discover/Audit step found
`lightning.gpu`+`adjoint` ~220x SLOWER than this project's actual
`default.qubit`+`backprop` configuration at its current circuit size (6
qubits, 2 layers, batch 256). This script does not assume that finding
generalizes -- it sweeps qubit count and batch size to characterize
whether/where (if anywhere) a GPU crossover point exists, using the
EXACT circuit builder (`quantum.circuit.build_quantum_layer`) this
project trains with, not a synthetic proxy circuit.

Measures mean wall-clock time for one forward+backward pass (matching
one training step's quantum-layer cost), averaged over several repeats
after a warmup pass (to exclude one-time device/JIT compilation cost).

Writes `experiments/recalibration/phase13_scaling_benchmark.csv` (same
`experiments/` convention used by Phase 12's analysis outputs -- the
directory is gitignored, raw benchmark numbers are not committed, only
the report that summarizes them).

Usage:
    python scripts/run_phase13_scaling_benchmark.py
"""

from __future__ import annotations

import os
import sys
import time

import pandas as pd
import torch

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from scm_dataset.modeling.quantum.circuit import build_quantum_layer  # noqa: E402

OUT_DIR = os.path.join(REPO_ROOT, "experiments", "recalibration")

QUBIT_COUNTS = [4, 6, 8, 10, 12]
BATCH_SIZES = [1, 32, 256]
DEVICES = [
    ("default.qubit", "backprop"),
    ("lightning.qubit", "adjoint"),
    ("lightning.gpu", "adjoint"),
]
N_LAYERS = 2
N_WARMUP = 1
N_REPEATS = 3


def time_one(device_name: str, diff_method: str, n_qubits: int, batch_size: int) -> float | None:
    try:
        layer = build_quantum_layer(
            n_qubits=n_qubits, n_layers=N_LAYERS, ansatz="strongly_entangling",
            diff_method=diff_method, device_name=device_name,
        )
    except Exception as e:
        print(f"[skip] device={device_name} n_qubits={n_qubits} batch={batch_size}: construction failed ({e})")
        return None

    x = torch.randn(batch_size, n_qubits, requires_grad=True)

    for _ in range(N_WARMUP):
        layer.zero_grad()
        out = layer(x)
        out.sum().backward()

    if torch.cuda.is_available():
        torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(N_REPEATS):
        layer.zero_grad()
        out = layer(x)
        out.sum().backward()
    if torch.cuda.is_available():
        torch.cuda.synchronize()
    return (time.perf_counter() - t0) / N_REPEATS


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = []
    for n_qubits in QUBIT_COUNTS:
        for batch_size in BATCH_SIZES:
            for device_name, diff_method in DEVICES:
                print(f"[benchmark] device={device_name} diff_method={diff_method} n_qubits={n_qubits} batch={batch_size}")
                dt = time_one(device_name, diff_method, n_qubits, batch_size)
                rows.append({
                    "device": device_name, "diff_method": diff_method, "n_qubits": n_qubits,
                    "batch_size": batch_size, "mean_fwd_bwd_seconds": dt,
                })
                if dt is not None:
                    print(f"    -> {dt * 1000:.2f} ms")

    df = pd.DataFrame(rows)
    out_path = os.path.join(OUT_DIR, "phase13_scaling_benchmark.csv")
    df.to_csv(out_path, index=False)
    print(f"\nWrote {len(df)} rows -> {out_path}")

    pivot = df.pivot_table(index=["n_qubits", "batch_size"], columns="device", values="mean_fwd_bwd_seconds")
    print("\n=== Mean forward+backward time (seconds) ===")
    print(pivot)

    print("\n=== Speedup of lightning.gpu over default.qubit (>1 means GPU faster) ===")
    if "lightning.gpu" in pivot.columns and "default.qubit" in pivot.columns:
        speedup = pivot["default.qubit"] / pivot["lightning.gpu"]
        print(speedup)


if __name__ == "__main__":
    main()
