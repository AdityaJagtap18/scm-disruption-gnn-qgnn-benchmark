#!/usr/bin/env python3
"""CUDA-Q Integration, Phase 4: CPU benchmarking.

Run with the isolated CUDA-Q venv:

    experiments/cudaq/.venv/bin/python experiments/cudaq/benchmark_cpu.py

Compares, for all three circuits (angle, native amplitude, controlled
amplitude) at batch sizes 1/16/64/256:

  1. CUDA-Q `qpp-cpu` target (this script, in-process).
  2. PennyLane `default.qubit`, `diff_method="backprop"` -- THIS
     PROJECT'S ACTUAL circuit configuration, benchmarked via
     `pennylane_benchmark.py` run as a subprocess under the MAIN
     project `.venv` (never reimplemented here).
  3. PennyLane `default.qubit`, `diff_method="adjoint"` and
     `lightning.qubit`, both `backprop` (expected to FAIL -- recorded)
     and `adjoint` -- secondary comparisons, clearly labeled as NOT
     this project's real configuration.

Reports initialization time, first-call ("compilation") time, and
steady-state mean/std/median latency and throughput, separately, for
every (circuit, backend, batch_size) combination. Never fabricates a
result for a backend that failed -- failures are recorded with their
exact error message."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import numpy as np

import cudaq

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
MAIN_VENV_PYTHON = os.path.join(REPO_ROOT, ".venv", "bin", "python")
RESULTS_DIR = os.path.join(SCRIPT_DIR, "results")

sys.path.insert(0, SCRIPT_DIR)
from bench_common import BATCH_SIZES, CIRCUITS, cudaq_batch_forward, generate_cudaq_batch_inputs, peak_rss_kb, time_trials  # noqa: E402

N_WARMUP = 2
N_TRIALS = 5


def run_cudaq_cpu_benchmark() -> list[dict]:
    cudaq.set_target("qpp-cpu")
    rng = np.random.default_rng(99)
    rows = []
    for circuit in CIRCUITS:
        print(f"[cudaq qpp-cpu] {circuit} ...")
        for batch_size in BATCH_SIZES:
            inputs, weights_flat = generate_cudaq_batch_inputs(circuit, batch_size, rng)

            t0 = time.perf_counter()
            cudaq_batch_forward(circuit, inputs, weights_flat)
            t1 = time.perf_counter()
            first_call_time = t1 - t0

            def call():
                cudaq_batch_forward(circuit, inputs, weights_flat)

            times = time_trials(call, n_warmup=N_WARMUP - 1, n_trials=N_TRIALS)
            row = {
                "circuit": circuit, "backend": "cudaq", "target": "qpp-cpu",
                "batch_size": batch_size, "first_call_time_s": first_call_time,
                "steady_state_times_s": times, "mean_s": float(np.mean(times)),
                "std_s": float(np.std(times)), "median_s": float(np.median(times)),
                "throughput_per_s": batch_size / float(np.mean(times)),
                "peak_rss_kb": peak_rss_kb(), "status": "OK",
            }
            rows.append(row)
            print(f"  batch={batch_size:4d} mean={row['mean_s']:.5f}s median={row['median_s']:.5f}s "
                  f"throughput={row['throughput_per_s']:.1f}/s")
    return rows


def run_pennylane_cpu_benchmark() -> list[dict]:
    out_path = os.path.join(RESULTS_DIR, "_tmp_pennylane_cpu.json")
    os.makedirs(RESULTS_DIR, exist_ok=True)
    cmd = [
        MAIN_VENV_PYTHON, os.path.join(SCRIPT_DIR, "pennylane_benchmark.py"),
        "--out-file", out_path, "--only-devices", "default.qubit,lightning.qubit",
    ]
    print("[pennylane CPU] running pennylane_benchmark.py subprocess (main .venv)...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    print(result.stderr)
    if result.returncode != 0:
        raise RuntimeError(f"pennylane_benchmark.py (CPU) failed:\n{result.stdout}\n{result.stderr}")
    with open(out_path) as f:
        entries = json.load(f)
    os.remove(out_path)

    rows = []
    for entry in entries:
        if entry["status"] != "OK":
            rows.append({
                "circuit": entry["circuit"], "backend": "pennylane", "target": entry["device"],
                "diff_method": entry["diff_method"], "is_real_project_config": entry["is_real_project_config"],
                "status": entry["status"], "error": entry.get("error"),
            })
            continue
        for batch_size_str, b in entry["batches"].items():
            row = {
                "circuit": entry["circuit"], "backend": "pennylane", "target": entry["device"],
                "diff_method": entry["diff_method"], "is_real_project_config": entry["is_real_project_config"],
                "batch_size": int(batch_size_str), "status": b["status"],
            }
            if b["status"] == "OK":
                row.update({
                    "first_call_time_s": b["first_call_time_s"], "steady_state_times_s": b["steady_state_times_s"],
                    "mean_s": b["mean_s"], "std_s": b["std_s"], "median_s": b["median_s"],
                    "throughput_per_s": b["throughput_per_s"],
                })
            else:
                row["error"] = b.get("error")
            rows.append(row)
    return rows


def main() -> None:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    cudaq_rows = run_cudaq_cpu_benchmark()
    pennylane_rows = run_pennylane_cpu_benchmark()

    all_rows = cudaq_rows + pennylane_rows
    out_path = os.path.join(RESULTS_DIR, "benchmark_cpu.json")
    with open(out_path, "w") as f:
        json.dump(all_rows, f, indent=2)
    print(f"\nWrote {len(all_rows)} rows -> {out_path}")

    try:
        cudaq.set_target("qpp-cpu")
    except Exception:
        pass


if __name__ == "__main__":
    main()
