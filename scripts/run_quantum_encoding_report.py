#!/usr/bin/env python3
"""Quantum Encoding, Circuit Costing & Transpilation -- Phase 9: builds
the comparative plots and consolidates everything already computed by
Phase 3 (costing), Phase 4 (transpilation), and Phase 5 (training runs)
into `experiments/quantum_encoding/reports/phase5_consolidated_results.json`.

Reads only already-saved artifacts (`circuit_metrics/`, `transpilation/`,
per-seed `metrics.json`) -- never recomputes or retrains. Angle
encoding's predictive metrics are pulled from the EXISTING, reused
`experiments/qgnn_v4/20261116T145517Z_primary_phase08_rerun_quantum_seed*`
runs, not from a new run -- marked `"reused_existing_run": true`
throughout so the report never implies a new angle-encoding training run
happened.

Usage:
    python scripts/run_quantum_encoding_report.py
"""

from __future__ import annotations

import glob
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "experiments", "quantum_encoding")
PLOTS_DIR = os.path.join(OUT_DIR, "plots")
REPORTS_DIR = os.path.join(OUT_DIR, "reports")
SEEDS = [42, 43, 44, 45, 46]

ANGLE_EXISTING_RUN_PATTERNS = {
    "hetero_graphsage": os.path.join(REPO_ROOT, "experiments", "qgnn_v4", "20261116T*_primary_phase08_rerun_quantum_seed{seed}"),
    "gat": os.path.join(REPO_ROOT, "experiments", "qgnn_v4", "202610*_gat_primary_gat_quantum_seed{seed}"),
    "gcn": os.path.join(REPO_ROOT, "experiments", "qgnn_v4", "202610*_gcn_primary_gcn_quantum_seed{seed}"),
}
NEW_RUN_PATTERN = os.path.join(OUT_DIR, "results", "*_primary{encoder_tag}_{encoding}_seed{seed}")
ENCODERS = ["hetero_graphsage", "gat", "gcn"]


def _load_json(path: str) -> dict:
    with open(path) as f:
        return json.load(f)


def _latest(pattern: str) -> str | None:
    matches = sorted(glob.glob(pattern))
    return matches[-1] if matches else None


def collect_predictive_metrics() -> dict:
    results = {}
    for encoder in ENCODERS:
        encoder_tag = "" if encoder == "hetero_graphsage" else f"_{encoder}"
        results[encoder] = {}
        for encoding in ["angle", "amplitude", "basis"]:
            pr_aucs, roc_aucs, accuracies, f1s = [], [], [], []
            reused = encoding == "angle"
            for seed in SEEDS:
                if reused:
                    pattern = ANGLE_EXISTING_RUN_PATTERNS[encoder].format(seed=seed)
                else:
                    pattern = NEW_RUN_PATTERN.format(encoder_tag=encoder_tag, encoding=encoding, seed=seed)
                run_dir = _latest(pattern)
                if run_dir is None:
                    continue
                m = _load_json(os.path.join(run_dir, "metrics.json"))["by_split"]["test"]
                pr_aucs.append(m.get("pr_auc"))
                roc_aucs.append(m.get("roc_auc"))
                accuracies.append(m.get("accuracy"))
                f1s.append(m.get("f1"))
            results[encoder][encoding] = {
                "reused_existing_run": reused,
                "n_seeds": len(pr_aucs),
                "pr_auc": {"mean": float(np.mean(pr_aucs)), "std": float(np.std(pr_aucs)), "values": pr_aucs} if pr_aucs else None,
                "roc_auc": {"mean": float(np.mean(roc_aucs)), "std": float(np.std(roc_aucs)), "values": roc_aucs} if roc_aucs else None,
                "accuracy": {"mean": float(np.mean(accuracies)), "std": float(np.std(accuracies))} if accuracies else None,
                "f1": {"mean": float(np.mean(f1s)), "std": float(np.std(f1s))} if f1s else None,
            }
    return results


def collect_circuit_and_transpilation_metrics() -> dict:
    results = {}
    for encoding in ["angle", "amplitude", "basis"]:
        circuit_path = os.path.join(OUT_DIR, "circuit_metrics", f"{encoding}_circuit_metrics.json")
        transpile_path = os.path.join(OUT_DIR, "transpilation", f"{encoding}_transpilation.json")
        results[encoding] = {
            "circuit_metrics": _load_json(circuit_path) if os.path.exists(circuit_path) else None,
            "transpilation": _load_json(transpile_path) if os.path.exists(transpile_path) else None,
        }
    return results


def make_plots(predictive: dict, circuit: dict) -> None:
    os.makedirs(PLOTS_DIR, exist_ok=True)
    encodings = ["angle", "amplitude", "basis"]
    encoders = ENCODERS
    colors = {"angle": "#4c72b0", "amplitude": "#55a868", "basis": "#c44e52"}
    graphsage = predictive["hetero_graphsage"]

    # 1. PR-AUC by encoding (GraphSAGE)
    fig, ax = plt.subplots(figsize=(6, 4))
    means = [graphsage[e]["pr_auc"]["mean"] for e in encodings]
    stds = [graphsage[e]["pr_auc"]["std"] for e in encodings]
    ax.bar(encodings, means, yerr=stds, color=[colors[e] for e in encodings], capsize=5)
    ax.set_ylabel("PR-AUC (test, mean +/- std over 5 seeds)")
    ax.set_title("PR-AUC by encoding (primary split, frozen GraphSAGE)")
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "01_pr_auc_by_encoding.png"), dpi=120)
    plt.close(fig)

    # 2. ROC-AUC by encoding (GraphSAGE)
    fig, ax = plt.subplots(figsize=(6, 4))
    means = [graphsage[e]["roc_auc"]["mean"] for e in encodings]
    stds = [graphsage[e]["roc_auc"]["std"] for e in encodings]
    ax.bar(encodings, means, yerr=stds, color=[colors[e] for e in encodings], capsize=5)
    ax.set_ylabel("ROC-AUC (test, mean +/- std over 5 seeds)")
    ax.set_title("ROC-AUC by encoding (primary split, frozen GraphSAGE)")
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "02_roc_auc_by_encoding.png"), dpi=120)
    plt.close(fig)

    # 8. PR-AUC by encoding x encoder (GraphSAGE/GAT/GCN)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    x = np.arange(len(encodings))
    width = 0.25
    encoder_labels = {"hetero_graphsage": "GraphSAGE", "gat": "GAT", "gcn": "GCN"}
    for i, encoder in enumerate(encoders):
        means = [predictive[encoder][e]["pr_auc"]["mean"] if predictive[encoder][e]["pr_auc"] else 0 for e in encodings]
        stds = [predictive[encoder][e]["pr_auc"]["std"] if predictive[encoder][e]["pr_auc"] else 0 for e in encodings]
        ax.bar(x + (i - 1) * width, means, width, yerr=stds, label=encoder_labels[encoder], capsize=3)
    ax.set_xticks(x)
    ax.set_xticklabels(encodings)
    ax.set_ylabel("PR-AUC (test, mean +/- std over 5 seeds)")
    ax.set_title("PR-AUC by encoding and encoder (Phase 7 expansion)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "08_pr_auc_by_encoding_and_encoder.png"), dpi=120)
    plt.close(fig)

    # 3/4/5. Original vs transpiled gate count / depth / two-qubit gate count (opt level 1)
    for metric_idx, (key, label, fname) in enumerate([
        ("gate_count", "Gate count", "03_original_vs_transpiled_gate_count.png"),
        ("depth", "Circuit depth", "04_original_vs_transpiled_depth.png"),
        ("two_qubit_gate_count", "Two-qubit gate count", "05_two_qubit_gate_count.png"),
    ]):
        fig, ax = plt.subplots(figsize=(6, 4))
        x = np.arange(len(encodings))
        width = 0.35
        original_vals, transpiled_vals = [], []
        for e in encodings:
            t = circuit[e]["transpilation"]["optimization_level_1"]
            original_vals.append(t["original"].get(key, 0))
            transpiled_vals.append(t["transpiled"].get(key, 0))
        ax.bar(x - width / 2, original_vals, width, label="original")
        ax.bar(x + width / 2, transpiled_vals, width, label="transpiled (opt_level=1)")
        ax.set_xticks(x)
        ax.set_xticklabels(encodings)
        ax.set_ylabel(label)
        ax.set_title(f"{label}: original vs. transpiled")
        ax.legend()
        fig.tight_layout()
        fig.savefig(os.path.join(PLOTS_DIR, fname), dpi=120)
        plt.close(fig)

    # 6. Circuit execution time (measured, PennyLane, per call)
    fig, ax = plt.subplots(figsize=(6, 4))
    vals = [circuit[e]["circuit_metrics"]["measured"]["circuit_execution_time_seconds_per_call"] * 1000 for e in encodings]
    ax.bar(encodings, vals, color=[colors[e] for e in encodings])
    ax.set_ylabel("Execution time per call (ms, PennyLane default.qubit)")
    ax.set_title("Quantum circuit execution time by encoding")
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "06_circuit_execution_time.png"), dpi=120)
    plt.close(fig)

    # 7. State preparation overhead (fraction of total gates / depth)
    fig, ax = plt.subplots(figsize=(6, 4))
    x = np.arange(len(encodings))
    width = 0.35
    gate_frac = [circuit[e]["circuit_metrics"]["measured"]["state_preparation_gate_count"] /
                 max(1, circuit[e]["circuit_metrics"]["measured"]["total_gate_count"]) for e in encodings]
    depth_frac = [circuit[e]["circuit_metrics"]["measured"]["encoding_circuit_depth"] /
                  max(1, circuit[e]["circuit_metrics"]["measured"]["circuit_depth"]) for e in encodings]
    ax.bar(x - width / 2, gate_frac, width, label="gate-count fraction")
    ax.bar(x + width / 2, depth_frac, width, label="depth fraction")
    ax.set_xticks(x)
    ax.set_xticklabels(encodings)
    ax.set_ylabel("Fraction of full circuit")
    ax.set_title("State-preparation overhead by encoding\n(amplitude encoding's true cost is understated here -- see report)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "07_state_preparation_overhead.png"), dpi=120)
    plt.close(fig)


def main() -> None:
    os.makedirs(REPORTS_DIR, exist_ok=True)
    predictive = collect_predictive_metrics()
    circuit = collect_circuit_and_transpilation_metrics()
    make_plots(predictive, circuit)

    consolidated = {"predictive_metrics": predictive, "circuit_and_transpilation_metrics": circuit}
    out_path = os.path.join(REPORTS_DIR, "phase5_consolidated_results.json")
    with open(out_path, "w") as f:
        json.dump(consolidated, f, indent=2, default=str)
    print(f"Wrote consolidated results -> {out_path}")
    print(f"Wrote 8 plots -> {PLOTS_DIR}")
    for encoder, encodings_dict in predictive.items():
        for encoding, m in encodings_dict.items():
            if m["pr_auc"] is None:
                print(f"  {encoder}/{encoding}: no data found")
                continue
            print(f"  {encoder}/{encoding}: PR-AUC={m['pr_auc']['mean']:.4f}+/-{m['pr_auc']['std']:.4f} "
                  f"(reused_existing_run={m['reused_existing_run']}, n_seeds={m['n_seeds']})")


if __name__ == "__main__":
    main()
