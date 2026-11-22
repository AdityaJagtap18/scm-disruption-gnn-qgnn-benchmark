#!/usr/bin/env python3
"""QGNN Research Validation master prompt, Stage 4: consolidates
native-configuration resource metrics (Section 7.1-7.2, reused from the
existing Quantum Encoding extension's `experiments/quantum_encoding/
circuit_metrics/`+`transpilation/` artifacts) with the NEW controlled
qubit-budget configuration's (Section 7.3) own costing, into one
resource-comparison table and performance-resource trade-off data
(Section 7.4).

Usage:
    python scripts/run_stage4_resource_comparison.py
"""

from __future__ import annotations

import glob
import json
import os
import sys

import numpy as np
import pandas as pd
import torch
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import StatePreparation
from qiskit.transpiler import CouplingMap

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC_DIR = os.path.join(REPO_ROOT, "docs", "results", "qgnn_research_validation")
STAGE4_DIR = os.path.join(REPO_ROOT, "experiments", "qgnn_research_validation", "stage4_resource_comparison")
QE_CIRCUIT_METRICS = os.path.join(REPO_ROOT, "experiments", "quantum_encoding", "circuit_metrics")
QE_TRANSPILATION = os.path.join(REPO_ROOT, "experiments", "quantum_encoding", "transpilation")

sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
import pennylane as qml  # noqa: E402
from scm_dataset.modeling.qgnn_research_validation.controlled_qubit_budget import AmplitudeEncodingHeadAtNQubits  # noqa: E402

ENCODERS = ["hetero_graphsage", "gat", "gcn"]
ENCODER_TAGS = {"hetero_graphsage": "", "gat": "_gat", "gcn": "_gcn"}
SEEDS = list(range(42, 72))


def controlled_6q_pennylane_metrics() -> dict:
    torch.manual_seed(0)
    head = AmplitudeEncodingHeadAtNQubits(128, n_qubits=6)
    x = torch.randn(1, 128)
    encoded = head.encode(x)[0]
    weights = head.quantum.qnode_weights["weights"]
    specs = qml.specs(head.quantum.qnode, level="device")(encoded, weights)
    gate_types = dict(specs.resources.gate_types)
    return {
        "n_qubits": 6, "total_gate_count": sum(gate_types.values()), "circuit_depth": specs.resources.depth,
        "gate_types": gate_types, "state_prep_decomposition_available": False,
    }


def controlled_6q_qiskit_transpilation(seed: int = 0) -> dict:
    n_qubits = 6
    rng = np.random.default_rng(seed)
    raw = rng.normal(size=6)
    normalized = raw / np.linalg.norm(raw)
    padded = np.zeros(2 ** n_qubits)
    padded[:6] = normalized

    qc = QuantumCircuit(n_qubits)
    qc.append(StatePreparation(padded), range(n_qubits))
    pairs = [(q, q + 1) for q in range(n_qubits - 1)] + [(n_qubits - 1, 0)]
    for _layer in range(2):
        for q in range(n_qubits):
            theta, phi, lam = rng.uniform(0, 2 * np.pi, size=3)
            qc.u(theta, phi, lam, q)
        for c, t in pairs:
            qc.cx(c, t)

    coupling = CouplingMap.from_line(n_qubits)
    orig_ops = qc.count_ops()
    orig_two_qubit = orig_ops.get("cx", 0)
    tqc = transpile(qc, basis_gates=["rz", "sx", "x", "cx"], coupling_map=coupling, optimization_level=1, seed_transpiler=seed)
    t_ops = tqc.count_ops()
    t_two_qubit = t_ops.get("cx", 0)

    return {
        "original": {"gate_count": sum(orig_ops.values()), "depth": qc.depth(), "two_qubit_gate_count": orig_two_qubit, "op_counts": dict(orig_ops)},
        "transpiled": {"gate_count": sum(t_ops.values()), "depth": tqc.depth(), "two_qubit_gate_count": t_two_qubit, "op_counts": dict(t_ops)},
    }


def load_native_pr_auc(encoder: str, arm: str) -> tuple[float, float]:
    """`arm` in {angle_quantum, amplitude_quantum} -- reuses Stage 1's
    already-pooled per_seed_metrics.csv, never recomputed."""
    stage1 = pd.read_csv(os.path.join(REPO_ROOT, "experiments", "qgnn_research_validation",
                                       "stage1_statistical_validation", "per_seed_metrics.csv"))
    sub = stage1[(stage1["encoder"] == encoder) & (stage1["arm"] == arm)]
    return float(sub["pr_auc"].mean()), float(sub["pr_auc"].std())


def load_controlled_6q_pr_auc(encoder: str) -> tuple[float, float]:
    tag = ENCODER_TAGS[encoder]
    pattern = os.path.join(STAGE4_DIR, f"*stage4{tag}_amplitude_6q_seed*")
    values = []
    for seed in SEEDS:
        matches = sorted(m for m in glob.glob(os.path.join(STAGE4_DIR, f"*stage4{tag}_amplitude_6q_seed{seed}")) if not m.endswith(".json"))
        assert len(matches) == 1, f"expected 1 match for {encoder} seed {seed}, got {matches}"
        m = json.load(open(os.path.join(matches[0], "metrics.json")))["by_split"]["test"]
        values.append(m["pr_auc"])
    return float(np.mean(values)), float(np.std(values))


def main() -> None:
    rows = []

    # Native angle (6 qubits) and native amplitude (3 qubits) -- reused, not recomputed.
    for encoding, arm_name in [("angle", "angle_quantum"), ("amplitude", "amplitude_quantum")]:
        circuit = json.load(open(os.path.join(QE_CIRCUIT_METRICS, f"{encoding}_circuit_metrics.json")))["measured"]
        transp = json.load(open(os.path.join(QE_TRANSPILATION, f"{encoding}_transpilation.json")))["optimization_level_1"]
        pr_mean_gs, pr_std_gs = load_native_pr_auc("hetero_graphsage", arm_name)
        pr_mean_gat, pr_std_gat = load_native_pr_auc("gat", arm_name)
        pr_mean_gcn, pr_std_gcn = load_native_pr_auc("gcn", arm_name)
        rows.append({
            "config": f"native_{encoding}", "n_qubits": circuit["n_qubits"],
            "pennylane_total_gates": circuit["total_gate_count"], "pennylane_depth": circuit["circuit_depth"],
            "qiskit_original_two_qubit_gates": transp["original"]["two_qubit_gate_count"],
            "qiskit_transpiled_two_qubit_gates": transp["transpiled"]["two_qubit_gate_count"],
            "qiskit_transpiled_depth": transp["transpiled"]["depth"],
            "qiskit_transpiled_total_gates": transp["transpiled"]["gate_count"],
            "pr_auc_graphsage": pr_mean_gs, "pr_auc_gat": pr_mean_gat, "pr_auc_gcn": pr_mean_gcn,
        })

    # Controlled 6-qubit amplitude -- new this stage.
    pl_metrics = controlled_6q_pennylane_metrics()
    qiskit_metrics = controlled_6q_qiskit_transpilation(seed=0)
    pr_mean_gs, _ = load_controlled_6q_pr_auc("hetero_graphsage")
    pr_mean_gat, _ = load_controlled_6q_pr_auc("gat")
    pr_mean_gcn, _ = load_controlled_6q_pr_auc("gcn")
    rows.append({
        "config": "controlled_amplitude_6q", "n_qubits": 6,
        "pennylane_total_gates": pl_metrics["total_gate_count"], "pennylane_depth": pl_metrics["circuit_depth"],
        "qiskit_original_two_qubit_gates": qiskit_metrics["original"]["two_qubit_gate_count"],
        "qiskit_transpiled_two_qubit_gates": qiskit_metrics["transpiled"]["two_qubit_gate_count"],
        "qiskit_transpiled_depth": qiskit_metrics["transpiled"]["depth"],
        "qiskit_transpiled_total_gates": qiskit_metrics["transpiled"]["gate_count"],
        "pr_auc_graphsage": pr_mean_gs, "pr_auc_gat": pr_mean_gat, "pr_auc_gcn": pr_mean_gcn,
    })

    df = pd.DataFrame(rows)
    out_path = os.path.join(DOC_DIR, "CIRCUIT_COST_BREAKDOWN.csv")
    df.to_csv(out_path, index=False)
    print(f"Wrote {len(df)} rows -> {out_path}")
    print(df.to_string(index=False))

    out_path2 = os.path.join(DOC_DIR, "TRANSPILATION_RESULTS.csv")
    pd.DataFrame([{
        "config": "controlled_amplitude_6q", **{f"original_{k}": v for k, v in qiskit_metrics["original"].items() if k != "op_counts"},
        **{f"transpiled_{k}": v for k, v in qiskit_metrics["transpiled"].items() if k != "op_counts"},
    }]).to_csv(out_path2, index=False)
    print(f"Wrote -> {out_path2}")


if __name__ == "__main__":
    main()
