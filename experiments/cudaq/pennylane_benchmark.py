#!/usr/bin/env python3
"""Phase 4 benchmarking helper, PennyLane side. Run with the MAIN
project `.venv` (needs `torch`/`pennylane`, not installed in the
isolated CUDA-Q venv):

    .venv/bin/python experiments/cudaq/pennylane_benchmark.py --out-file /tmp/out.json

Benchmarks all three of this project's existing circuits
(angle/amplitude/controlled_amplitude, built via the ACTUAL,
unmodified `build_encoding_quantum_layer` /
`build_amplitude_encoding_quantum_layer_at_n_qubits` functions) on:

  - `default.qubit`, `diff_method="backprop"` -- THIS PROJECT'S ACTUAL,
    REAL circuit configuration (what every prior training run in this
    repo actually uses). Native batching (PennyLane's own tensor
    broadcasting), no per-sample loop.
  - `default.qubit`, `lightning.qubit`, `lightning.gpu`, all with
    `diff_method="adjoint"` -- `backprop` is REJECTED outright by
    `lightning.qubit`/`lightning.gpu` in this PennyLane version
    (confirmed directly: `QuantumFunctionError: Device ... does not
    support backprop with requested circuit`), so these three are
    benchmarked under `adjoint` instead, as a clearly SEPARATE,
    secondary comparison -- not this project's actual configuration,
    and never presented as if it were the same setting as the
    `default.qubit`+`backprop` row.

Batch sizes 1, 16, 64, 256. Reports raw per-trial wall-clock times
(after warm-up) for every (circuit, device, diff_method, batch_size)
combination, plus device-construction ("initialization") time and the
first-call ("compilation"/tracing) time measured separately from
steady-state execution time."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np
import torch

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from scm_dataset.modeling.quantum_encoding.circuit_builder import build_encoding_quantum_layer  # noqa: E402
from scm_dataset.modeling.qgnn_research_validation.controlled_qubit_budget import (  # noqa: E402
    build_amplitude_encoding_quantum_layer_at_n_qubits,
)

N_LAYERS = 2
N_WARMUP = 2
N_TRIALS = 5
BATCH_SIZES = [1, 16, 64, 256]

CIRCUITS = ["angle", "amplitude", "controlled_amplitude"]
# (device_name, diff_method, is_real_project_config)
CONFIGURATIONS = [
    ("default.qubit", "backprop", True),
    ("default.qubit", "adjoint", False),
    ("lightning.qubit", "backprop", False),  # expected to FAIL -- recorded, not skipped
    ("lightning.qubit", "adjoint", False),
    ("lightning.gpu", "backprop", False),     # expected to FAIL -- recorded, not skipped
    ("lightning.gpu", "adjoint", False),
]


def build_layer_for_circuit(circuit: str, device_name: str, diff_method: str):
    if circuit == "angle":
        return build_encoding_quantum_layer(
            "angle", n_layers=N_LAYERS, ansatz="strongly_entangling",
            diff_method=diff_method, device_name=device_name,
        )
    if circuit == "amplitude":
        return build_encoding_quantum_layer(
            "amplitude", n_layers=N_LAYERS, ansatz="strongly_entangling",
            diff_method=diff_method, device_name=device_name,
        )
    if circuit == "controlled_amplitude":
        n_qubits = 6
        layer = build_amplitude_encoding_quantum_layer_at_n_qubits(
            n_qubits, n_layers=N_LAYERS, ansatz="strongly_entangling",
            diff_method=diff_method, device_name=device_name,
        )
        return layer, n_qubits
    raise ValueError(circuit)


def random_input(circuit: str, n_qubits: int, batch_size: int, rng: np.random.Generator) -> torch.Tensor:
    if circuit == "angle":
        arr = rng.uniform(-np.pi, np.pi, size=(batch_size, n_qubits))
    else:
        raw = rng.normal(size=(batch_size, 6))
        norms = np.linalg.norm(raw, axis=-1, keepdims=True)
        arr = raw / norms
    return torch.tensor(arr, dtype=torch.float64)


def benchmark_one(circuit: str, device_name: str, diff_method: str, rng: np.random.Generator) -> dict:
    entry = {"circuit": circuit, "device": device_name, "diff_method": diff_method, "batches": {}}

    t0 = time.perf_counter()
    try:
        layer, n_qubits = build_layer_for_circuit(circuit, device_name, diff_method)
    except Exception as e:
        entry["status"] = "DEVICE_CONSTRUCTION_ERROR"
        entry["error"] = repr(e)
        return entry
    t1 = time.perf_counter()
    entry["device_construction_time_s"] = t1 - t0

    weight_shape = layer.weights.shape
    weights = rng.uniform(-np.pi, np.pi, size=weight_shape)
    with torch.no_grad():
        layer.weights.copy_(torch.tensor(weights, dtype=layer.weights.dtype))

    entry["status"] = "OK"
    for batch_size in BATCH_SIZES:
        inp = random_input(circuit, n_qubits, batch_size, rng)
        batch_entry: dict = {}
        try:
            t0 = time.perf_counter()
            layer(inp)  # first call: includes any tracing/compilation overhead
            t1 = time.perf_counter()
            batch_entry["first_call_time_s"] = t1 - t0

            for _ in range(N_WARMUP - 1):
                layer(inp)

            times = []
            for _ in range(N_TRIALS):
                t0 = time.perf_counter()
                layer(inp)
                t1 = time.perf_counter()
                times.append(t1 - t0)
            batch_entry["steady_state_times_s"] = times
            batch_entry["mean_s"] = float(np.mean(times))
            batch_entry["std_s"] = float(np.std(times))
            batch_entry["median_s"] = float(np.median(times))
            batch_entry["throughput_per_s"] = batch_size / float(np.mean(times))
            batch_entry["status"] = "OK"
        except Exception as e:
            batch_entry["status"] = "ERROR"
            batch_entry["error"] = repr(e)
        entry["batches"][str(batch_size)] = batch_entry
    return entry


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-file", required=True)
    parser.add_argument("--only-devices", default=None, help="comma-separated device names to restrict to (e.g. 'default.qubit,lightning.qubit')")
    args = parser.parse_args()

    configs = CONFIGURATIONS
    if args.only_devices:
        allowed = set(args.only_devices.split(","))
        configs = [c for c in configs if c[0] in allowed]

    rng = np.random.default_rng(99)
    results = []
    for circuit in CIRCUITS:
        for device_name, diff_method, is_real_config in configs:
            print(f"[pennylane] {circuit} / {device_name} / diff_method={diff_method} "
                  f"({'ACTUAL project config' if is_real_config else 'secondary comparison'}) ...",
                  file=sys.stderr)
            entry = benchmark_one(circuit, device_name, diff_method, rng)
            entry["is_real_project_config"] = is_real_config
            results.append(entry)
            print(f"  -> status={entry['status']}", file=sys.stderr)

    with open(args.out_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Wrote {len(results)} entries -> {args.out_file}", file=sys.stderr)


if __name__ == "__main__":
    main()
