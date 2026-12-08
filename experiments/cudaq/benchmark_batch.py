#!/usr/bin/env python3
"""CUDA-Q Integration, Phase 4: batch-size sweep, consolidated across
every backend benchmarked in `benchmark_cpu.py`/`benchmark_gpu.py`.

Run with the isolated CUDA-Q venv:

    experiments/cudaq/.venv/bin/python experiments/cudaq/benchmark_batch.py

Reuses (never recomputes) `experiments/cudaq/results/benchmark_cpu.json`
and `benchmark_gpu.json` if they already exist (from a prior run of
those two scripts); otherwise runs them first. Produces ONE combined
CSV (`results/benchmark_batch_sweep.csv`) and a throughput-vs-batch-size
plot per circuit (`results/plots/throughput_<circuit>.png`), across
every backend: CUDA-Q `qpp-cpu`/`nvidia`, PennyLane `default.qubit`
(`backprop` -- this project's real configuration -- and `adjoint`),
`lightning.qubit` (`adjoint`; `backprop` fails outright, excluded from
the plot but present in the CSV as a recorded failure), `lightning.gpu`
(same).

This is the single deliverable Phase 7's final comparative analysis
will draw its headline batch-size/throughput comparison from."""

from __future__ import annotations

import json
import os
import sys

import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(SCRIPT_DIR, "results")
PLOTS_DIR = os.path.join(RESULTS_DIR, "plots")

sys.path.insert(0, SCRIPT_DIR)


def load_or_run(json_name: str, run_module_name: str) -> list[dict]:
    path = os.path.join(RESULTS_DIR, json_name)
    if os.path.exists(path):
        print(f"[benchmark_batch] reusing existing {path}")
        with open(path) as f:
            return json.load(f)
    print(f"[benchmark_batch] {path} not found -- running {run_module_name}.py first")
    module = __import__(run_module_name)
    module.main()
    with open(path) as f:
        return json.load(f)


def row_label(row: dict) -> str:
    backend = row["backend"]
    target = row.get("target", "")
    if backend == "cudaq":
        return f"cudaq:{target}"
    diff_method = row.get("diff_method", "")
    real = row.get("is_real_project_config", False)
    tag = "REAL-CONFIG" if real else "secondary"
    return f"pennylane:{target}:{diff_method}:{tag}"


def main() -> None:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    os.makedirs(PLOTS_DIR, exist_ok=True)

    cpu_rows = load_or_run("benchmark_cpu.json", "benchmark_cpu")
    gpu_rows = load_or_run("benchmark_gpu.json", "benchmark_gpu")
    all_rows = cpu_rows + gpu_rows

    flat = []
    for row in all_rows:
        flat.append({
            "circuit": row.get("circuit"),
            "label": row_label(row),
            "backend": row.get("backend"),
            "target": row.get("target"),
            "diff_method": row.get("diff_method"),
            "is_real_project_config": row.get("is_real_project_config"),
            "batch_size": row.get("batch_size"),
            "status": row.get("status"),
            "mean_s": row.get("mean_s"),
            "std_s": row.get("std_s"),
            "median_s": row.get("median_s"),
            "throughput_per_s": row.get("throughput_per_s"),
            "first_call_time_s": row.get("first_call_time_s"),
            "gpu_peak_memory_mib": row.get("gpu_peak_memory_mib"),
            "gpu_mean_utilization_pct": row.get("gpu_mean_utilization_pct"),
            "error": row.get("error"),
        })
    df = pd.DataFrame(flat)
    csv_path = os.path.join(RESULTS_DIR, "benchmark_batch_sweep.csv")
    df.to_csv(csv_path, index=False)
    print(f"Wrote {len(df)} rows -> {csv_path}")

    # Plot: throughput vs. batch size, one line per backend, one plot per circuit.
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        ok_df = df[(df["status"] == "OK") & df["batch_size"].notna() & df["throughput_per_s"].notna()]
        for circuit in ok_df["circuit"].dropna().unique():
            sub = ok_df[ok_df["circuit"] == circuit]
            fig, ax = plt.subplots(figsize=(8, 5))
            for label, group in sub.groupby("label"):
                group = group.sort_values("batch_size")
                ax.plot(group["batch_size"], group["throughput_per_s"], marker="o", label=label)
            ax.set_xlabel("Batch size")
            ax.set_ylabel("Throughput (circuit executions / second)")
            ax.set_yscale("log")
            ax.set_xscale("log", base=2)
            ax.set_title(f"Throughput vs. batch size -- {circuit} encoding")
            ax.legend(fontsize=7, loc="best")
            ax.grid(True, which="both", alpha=0.3)
            fig.tight_layout()
            out_path = os.path.join(PLOTS_DIR, f"throughput_{circuit}.png")
            fig.savefig(out_path, dpi=150)
            plt.close(fig)
            print(f"Wrote plot -> {out_path}")
    except Exception as e:
        print(f"Plotting failed (non-fatal, CSV already written): {e!r}")


if __name__ == "__main__":
    main()
