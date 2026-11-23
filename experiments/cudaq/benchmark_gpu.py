#!/usr/bin/env python3
"""CUDA-Q Integration, Phase 4: GPU benchmarking.

Run with the isolated CUDA-Q venv:

    experiments/cudaq/.venv/bin/python experiments/cudaq/benchmark_gpu.py

Compares, for all three circuits at batch sizes 1/16/64/256:

  1. CUDA-Q `nvidia` target (this script, in-process), GPU VRAM/
     utilization sampled via `nvidia-smi` polling during each batch's
     execution window (`bench_common.GpuSampler`).
  2. PennyLane `lightning.gpu` -- `diff_method="backprop"` FAILS
     outright for this project's circuits (confirmed:
     `QuantumFunctionError: Device ... does not support backprop with
     requested circuit`), recorded as a genuine failure, not worked
     around. `diff_method="adjoint"` is benchmarked as a secondary,
     clearly-labeled comparison (NOT this project's actual
     configuration, which has no working GPU path at all under its
     real `diff_method="backprop"` setting). GPU sampling for the
     PennyLane subprocess covers its entire run (coarser granularity
     than the in-process CUDA-Q measurement -- documented, not
     presented as equally fine-grained)."""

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
from bench_common import BATCH_SIZES, CIRCUITS, GpuSampler, cudaq_batch_forward, generate_cudaq_batch_inputs, peak_rss_kb, time_trials  # noqa: E402

N_WARMUP = 2
N_TRIALS = 5


def run_cudaq_gpu_benchmark() -> list[dict]:
    try:
        cudaq.set_target("nvidia")
    except Exception as e:
        return [{"circuit": c, "backend": "cudaq", "target": "nvidia", "status": "TARGET_SET_ERROR", "error": repr(e)} for c in CIRCUITS]

    rng = np.random.default_rng(99)
    rows = []
    for circuit in CIRCUITS:
        print(f"[cudaq nvidia] {circuit} ...")
        for batch_size in BATCH_SIZES:
            inputs, weights_flat = generate_cudaq_batch_inputs(circuit, batch_size, rng)
            try:
                t0 = time.perf_counter()
                cudaq_batch_forward(circuit, inputs, weights_flat)
                t1 = time.perf_counter()
                first_call_time = t1 - t0

                def call():
                    cudaq_batch_forward(circuit, inputs, weights_flat)

                sampler = GpuSampler(interval_s=0.02)
                with sampler:
                    times = time_trials(call, n_warmup=N_WARMUP - 1, n_trials=N_TRIALS)

                row = {
                    "circuit": circuit, "backend": "cudaq", "target": "nvidia",
                    "batch_size": batch_size, "first_call_time_s": first_call_time,
                    "steady_state_times_s": times, "mean_s": float(np.mean(times)),
                    "std_s": float(np.std(times)), "median_s": float(np.median(times)),
                    "throughput_per_s": batch_size / float(np.mean(times)),
                    "peak_rss_kb": peak_rss_kb(),
                    "gpu_peak_memory_mib": sampler.sample.peak_memory_mib,
                    "gpu_mean_utilization_pct": sampler.sample.mean_utilization_pct,
                    "gpu_peak_utilization_pct": sampler.sample.peak_utilization_pct,
                    "n_gpu_samples": len(sampler.sample.memory_used_mib),
                    "status": "OK",
                }
                print(f"  batch={batch_size:4d} mean={row['mean_s']:.5f}s median={row['median_s']:.5f}s "
                      f"throughput={row['throughput_per_s']:.1f}/s gpu_peak_mem={row['gpu_peak_memory_mib']}MiB "
                      f"gpu_util_mean={row['gpu_mean_utilization_pct']}%")
            except Exception as e:
                row = {"circuit": circuit, "backend": "cudaq", "target": "nvidia",
                       "batch_size": batch_size, "status": "ERROR", "error": repr(e)}
                print(f"  batch={batch_size:4d} ERROR: {e!r}")
            rows.append(row)
    return rows


def run_pennylane_gpu_benchmark() -> list[dict]:
    out_path = os.path.join(RESULTS_DIR, "_tmp_pennylane_gpu.json")
    os.makedirs(RESULTS_DIR, exist_ok=True)
    cmd = [
        MAIN_VENV_PYTHON, os.path.join(SCRIPT_DIR, "pennylane_benchmark.py"),
        "--out-file", out_path, "--only-devices", "lightning.gpu",
    ]
    print("[pennylane GPU] running pennylane_benchmark.py subprocess (main .venv), sampling GPU for entire run...")
    sampler = GpuSampler(interval_s=0.1)
    with sampler:
        result = subprocess.run(cmd, capture_output=True, text=True)
    print(result.stderr)
    if result.returncode != 0:
        raise RuntimeError(f"pennylane_benchmark.py (GPU) failed:\n{result.stdout}\n{result.stderr}")
    with open(out_path) as f:
        entries = json.load(f)
    os.remove(out_path)

    subprocess_gpu_summary = {
        "peak_memory_mib": sampler.sample.peak_memory_mib,
        "mean_utilization_pct": sampler.sample.mean_utilization_pct,
        "peak_utilization_pct": sampler.sample.peak_utilization_pct,
        "n_samples": len(sampler.sample.memory_used_mib),
        "note": "sampled across the ENTIRE pennylane_benchmark.py subprocess run (all circuits/batch "
                "sizes for lightning.gpu combined) -- coarser granularity than the per-batch CUDA-Q "
                "measurement above, documented explicitly, not presented as equally fine-grained.",
    }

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
                "subprocess_gpu_summary": subprocess_gpu_summary,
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
    cudaq_rows = run_cudaq_gpu_benchmark()
    pennylane_rows = run_pennylane_gpu_benchmark()

    all_rows = cudaq_rows + pennylane_rows
    out_path = os.path.join(RESULTS_DIR, "benchmark_gpu.json")
    with open(out_path, "w") as f:
        json.dump(all_rows, f, indent=2)
    print(f"\nWrote {len(all_rows)} rows -> {out_path}")

    try:
        cudaq.set_target("qpp-cpu")
    except Exception:
        pass


if __name__ == "__main__":
    main()
