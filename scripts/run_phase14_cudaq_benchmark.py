#!/usr/bin/env python3
"""Phase 14 (NVIDIA CUDA-Q technology assessment, extended roadmap):
forward-only timing benchmark for NVIDIA's CUDA-Q SDK, for direct
comparison against Phase 13's PennyLane benchmark
(`scripts/run_phase13_scaling_benchmark.py`, same qubit-count and
batch-size grid: 4-12 qubits, batch 1/32/256).

`cudaq` is NOT a dependency of this project's own environment (adding a
second quantum-circuit SDK as a runtime dependency is itself outside this
phase's "technology assessment, no new architecture" scope) -- install it
separately (`pip install cudaq`) in its own virtual environment to run
this script. It exits cleanly with a message if `cudaq` is not
importable, rather than failing.

Measures only FORWARD-PASS time (`cudaq.observe`), one call per sample,
run serially over the batch -- CUDA-Q has no documented single-call
vectorized-batch execution within one GPU for this use case (see
`docs/results/PHASE_14_CUDAQ_TECHNOLOGY_ASSESSMENT.md` Section 3). No
gradient is computed here: CUDA-Q's gradient classes
(`CentralDifference`, `ForwardDifference`, `ParameterShift`) all require
O(n_params) additional circuit evaluations per sample and have no
PyTorch-autograd integration, so a working, trainable gradient pipeline
would be new engineering, not a benchmark; Section 4 of the report
instead derives an ESTIMATED backward-pass cost from this forward-pass
measurement and documented parameter-shift mechanics, explicitly labeled
as an estimate, not a second measurement.

Usage (in a separate venv with `cudaq` installed):
    python scripts/run_phase14_cudaq_benchmark.py
"""

from __future__ import annotations

import csv
import os
import sys
import time

try:
    import cudaq
    from cudaq import spin
except ImportError:
    print("cudaq is not installed in this environment -- install it separately "
          "(`pip install cudaq`) in its own venv to run this benchmark. Exiting.")
    sys.exit(0)

import numpy as np

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "experiments", "recalibration")

QUBIT_COUNTS = [4, 6, 8, 10, 12]
BATCH_SIZES = [1, 32, 256]
TARGETS = ["nvidia", "qpp-cpu"]
N_LAYERS = 2
N_WARMUP = 2
N_REPEATS = 3


def make_circuit(n_qubits: int, n_layers: int):
    """Same RY-per-qubit-per-layer + CNOT-chain structure as
    `quantum.circuit.py`'s `reduced_entanglement` ansatz -- not the
    project's default `strongly_entangling`, which CUDA-Q's kernel DSL
    (no native 3-angle-per-qubit standard-library ansatz builder
    equivalent to `qml.StronglyEntanglingLayers`) does not provide
    off-the-shelf; the simpler ansatz is used here purely to measure
    CUDA-Q's per-call/per-batch overhead, which is structurally
    independent of which specific rotation gates are used."""
    @cudaq.kernel
    def circuit(thetas: list[float]):
        q = cudaq.qvector(n_qubits)
        idx = 0
        for layer in range(n_layers):
            for i in range(n_qubits):
                ry(thetas[idx], q[i])
                idx += 1
            for i in range(n_qubits - 1):
                x.ctrl(q[i], q[i + 1])
    return circuit


def time_batch(circuit, n_params: int, batch_size: int) -> float:
    rng = np.random.default_rng(0)
    batch = [list(rng.uniform(0, 3.14, size=n_params)) for _ in range(batch_size)]

    for _ in range(N_WARMUP):
        for params in batch:
            cudaq.observe(circuit, spin.z(0), params)

    t0 = time.perf_counter()
    for _ in range(N_REPEATS):
        for params in batch:
            cudaq.observe(circuit, spin.z(0), params)
    return (time.perf_counter() - t0) / N_REPEATS


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = []
    for n_qubits in QUBIT_COUNTS:
        n_params = n_qubits * N_LAYERS
        for target in TARGETS:
            cudaq.set_target(target)
            circuit = make_circuit(n_qubits, N_LAYERS)
            for batch_size in BATCH_SIZES:
                dt = time_batch(circuit, n_params, batch_size)
                rows.append({"target": target, "n_qubits": n_qubits, "batch_size": batch_size,
                             "forward_only_seconds": dt, "seconds_per_sample": dt / batch_size})
                print(f"target={target:10s} n_qubits={n_qubits:2d} batch={batch_size:4d} "
                      f"-> {dt * 1000:.2f} ms total ({dt / batch_size * 1000:.3f} ms/sample)")

    out_path = os.path.join(OUT_DIR, "phase14_cudaq_benchmark.csv")
    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["target", "n_qubits", "batch_size",
                                                "forward_only_seconds", "seconds_per_sample"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nWrote {len(rows)} rows -> {out_path}")


if __name__ == "__main__":
    main()
