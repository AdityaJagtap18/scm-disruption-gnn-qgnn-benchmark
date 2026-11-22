#!/usr/bin/env python3
"""QGNN Research Validation master prompt, Stage 3: quantum
representation analysis. Extracts intermediate representations from
Stage 1/2's ALREADY-TRAINED head checkpoints (no new training) for
angle_quantum and amplitude_quantum, all three encoders, all 30 seeds,
and analyzes them per Section 6.

Usage:
    python scripts/run_stage3_representation_analysis.py
"""

from __future__ import annotations

import glob
import json
import os
import sys

import numpy as np
import pandas as pd
import torch
from scipy.stats import kurtosis, skew
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, silhouette_score
from sklearn.neural_network import MLPClassifier

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from _analysis_common import find_latest_encoder_checkpoint  # noqa: E402

from scm_dataset.modeling.config import load_config  # noqa: E402
from scm_dataset.modeling.data import load_benchmark  # noqa: E402
from scm_dataset.modeling.graph_embedding_reduction import (  # noqa: E402
    extract_supplier_embeddings, load_frozen_encoder, prepare_frozen_encoder_input,
)
from scm_dataset.modeling.quantum.heads import HybridQuantumHead  # noqa: E402
from scm_dataset.modeling.quantum.model import build_v4_prepared  # noqa: E402
from scm_dataset.modeling.quantum_encoding.heads import QuantumEncodingHead  # noqa: E402
from scm_dataset.modeling.representation_analysis import normalized_centroid_distance  # noqa: E402
from scm_dataset.modeling.qgnn_research_validation.representation_extraction import extract_representations  # noqa: E402

DOC_DIR = os.path.join(REPO_ROOT, "docs", "results", "qgnn_research_validation")
EXPORT_DIR = os.path.join(DOC_DIR, "QUANTUM_EXPECTATION_VALUES")
SEEDS = list(range(42, 72))
ENCODERS = ["hetero_graphsage", "gat", "gcn"]
ENCODER_TAGS = {"hetero_graphsage": "", "gat": "_gat", "gcn": "_gcn"}
ARMS = {"angle_quantum": HybridQuantumHead, "amplitude_quantum": QuantumEncodingHead}
RAW_EXPORT_SEEDS = [42]  # representative, not exhaustive -- see report Section 1


def _run_dir(encoder: str, arm: str, seed: int) -> str:
    tag = ENCODER_TAGS[encoder]
    if arm == "angle_quantum":
        pattern_5, pattern_25 = (
            f"experiments/qgnn_v4/20261116T*_primary_phase08_rerun_quantum_seed{{seed}}" if encoder == "hetero_graphsage"
            else f"experiments/qgnn_v4/20261030T04*_{encoder}_primary_{encoder}_quantum_seed{{seed}}",
            f"experiments/qgnn_v4/*_primary_ext_all_quantum_seed{{seed}}" if encoder == "hetero_graphsage"
            else f"experiments/qgnn_v4/*{encoder}_primary_ext_all_{encoder}_quantum_seed{{seed}}",
        )
    else:
        pattern_5, pattern_25 = (
            f"experiments/quantum_encoding/results/*_primary{tag}_amplitude_seed{{seed}}",
            f"experiments/quantum_encoding/results/*_primary_ext_all{tag}_amplitude_seed{{seed}}",
        )
    pattern = pattern_5 if seed <= 46 else pattern_25
    matches = sorted(glob.glob(os.path.join(REPO_ROOT, pattern.format(seed=seed))))
    assert len(matches) == 1, f"expected exactly 1 match for {encoder}/{arm}/seed{seed}, got {matches} (pattern={pattern})"
    return matches[0]


def load_model_and_data(encoder: str, arm: str, seed: int):
    run_dir = _run_dir(encoder, arm, seed)
    config = load_config(os.path.join(run_dir, "config.yaml"))
    checkpoint_dir = json.load(open(os.path.join(run_dir, "encoder_checkpoint.json")))["checkpoint_dir"]
    benchmark = load_benchmark(config.dataset.benchmark_path, config.dataset.dataset_id)
    prepared_full = prepare_frozen_encoder_input(config, benchmark, os.path.join(checkpoint_dir, "preprocessing"))
    gnn_encoder = load_frozen_encoder(os.path.join(checkpoint_dir, "model.pt"), prepared_full, model_name=encoder)
    all_times = sorted(prepared_full.examples["time"].unique())
    embedding_frame = extract_supplier_embeddings(gnn_encoder, prepared_full, all_times)
    v4prepared = build_v4_prepared(config, benchmark, prepared_full.examples, embedding_frame)

    if arm == "angle_quantum":
        model = HybridQuantumHead(embedding_frame.shape[1], n_qubits=6, n_layers=2, ansatz="strongly_entangling")
    else:
        model = QuantumEncodingHead(embedding_frame.shape[1], encoding_type="amplitude")
    model.load_state_dict(torch.load(os.path.join(run_dir, "model.pt")))
    return model, v4prepared, run_dir


def feature_distribution_stats(values: np.ndarray, prefix: str) -> dict:
    out = {}
    for i in range(values.shape[1]):
        col = values[:, i]
        out[f"{prefix}_{i}_mean"] = float(np.mean(col))
        out[f"{prefix}_{i}_std"] = float(np.std(col))
        out[f"{prefix}_{i}_min"] = float(np.min(col))
        out[f"{prefix}_{i}_max"] = float(np.max(col))
        out[f"{prefix}_{i}_skewness"] = float(skew(col))
        out[f"{prefix}_{i}_kurtosis"] = float(kurtosis(col))
        out[f"{prefix}_{i}_positive_fraction"] = float(np.mean(col > 0))
    return out


def probe_auc(train_X, train_y, val_X, val_y, test_X, test_y, probe) -> dict | None:
    if len(np.unique(train_y)) < 2 or len(np.unique(test_y)) < 2:
        return None
    probe.fit(train_X, train_y)
    val_auc = roc_auc_score(val_y, probe.predict_proba(val_X)[:, 1]) if len(np.unique(val_y)) > 1 else None
    test_auc = roc_auc_score(test_y, probe.predict_proba(test_X)[:, 1])
    return {"val_roc_auc": val_auc, "test_roc_auc": test_auc}


def main() -> None:
    os.makedirs(EXPORT_DIR, exist_ok=True)
    feature_rows = []
    quantum_rows = []
    probe_rows = []

    for encoder in ENCODERS:
        for arm in ARMS:
            for seed in SEEDS:
                model, v4prepared, run_dir = load_model_and_data(encoder, arm, seed)
                train_rep = extract_representations(model, v4prepared, "train")
                val_rep = extract_representations(model, v4prepared, "validation")
                test_rep = extract_representations(model, v4prepared, "test")

                # --- 6.3: feature distribution of the reduced (6-dim) embedding ---
                row = {"encoder": encoder, "arm": arm, "seed": seed, "split": "test", "n_examples": len(test_rep["label"])}
                row.update(feature_distribution_stats(test_rep["reduced_embedding"], "reduced"))
                reduced_norms_raw = np.linalg.norm(test_rep["reduced_embedding"], axis=1)
                row["reduced_embedding_mean_l2_norm"] = float(np.mean(reduced_norms_raw))
                encoded_norms = np.linalg.norm(test_rep["encoded_quantum_input"], axis=1)
                row["encoded_input_mean_l2_norm"] = float(np.mean(encoded_norms))
                feature_rows.append(row)

                # --- 6.4: quantum expectation-value representation analysis ---
                q = test_rep["quantum_expectation_values"]
                y = test_rep["label"]
                q_row = {"encoder": encoder, "arm": arm, "seed": seed, "n_qubits": q.shape[1], "n_examples": len(y)}
                q_row.update(feature_distribution_stats(q, "expval"))
                # class separability: reuses Phase 10's own, already-tested metric
                if len(np.unique(y)) == 2 and (y == 0).sum() > 1 and (y == 1).sum() > 1:
                    q_row["normalized_centroid_distance"] = normalized_centroid_distance(q[y == 0], q[y == 1])
                    try:
                        q_row["silhouette_score"] = float(silhouette_score(q, y))
                    except ValueError:
                        q_row["silhouette_score"] = None
                    # correlation of expectation values with the label (point-biserial, i.e. Pearson vs 0/1)
                    for i in range(q.shape[1]):
                        q_row[f"expval_{i}_label_correlation"] = float(np.corrcoef(q[:, i], y)[0, 1])
                else:
                    q_row["normalized_centroid_distance"] = None
                    q_row["silhouette_score"] = None
                quantum_rows.append(q_row)

                # --- 6.5: linear + nonlinear probes on frozen quantum expectation values ---
                train_q, train_y = train_rep["quantum_expectation_values"], train_rep["label"]
                val_q, val_y = val_rep["quantum_expectation_values"], val_rep["label"]
                test_q, test_y = test_rep["quantum_expectation_values"], test_rep["label"]

                linear_probe = LogisticRegression(max_iter=1000, random_state=0)
                linear_result = probe_auc(train_q, train_y, val_q, val_y, test_q, test_y, linear_probe)
                nonlinear_probe = MLPClassifier(hidden_layer_sizes=(8,), max_iter=500, random_state=0)
                nonlinear_result = probe_auc(train_q, train_y, val_q, val_y, test_q, test_y, nonlinear_probe)

                probe_rows.append({
                    "encoder": encoder, "arm": arm, "seed": seed,
                    "linear_probe_test_roc_auc": linear_result["test_roc_auc"] if linear_result else None,
                    "linear_probe_val_roc_auc": linear_result["val_roc_auc"] if linear_result else None,
                    "nonlinear_probe_test_roc_auc": nonlinear_result["test_roc_auc"] if nonlinear_result else None,
                    "nonlinear_probe_val_roc_auc": nonlinear_result["val_roc_auc"] if nonlinear_result else None,
                    "final_head_test_roc_auc": float(roc_auc_score(test_y, test_rep["prediction_probability"])),
                })

                # --- representative raw export (a few seeds only, see RAW_EXPORT_SEEDS) ---
                if seed in RAW_EXPORT_SEEDS:
                    export_df = pd.DataFrame({
                        "supplier_id": test_rep["supplier_id"], "time": test_rep["time"], "label": test_rep["label"],
                        **{f"expval_{i}": test_rep["quantum_expectation_values"][:, i] for i in range(q.shape[1])},
                        "prediction_probability": test_rep["prediction_probability"],
                    })
                    export_path = os.path.join(EXPORT_DIR, f"{encoder}_{arm}_seed{seed}_test_expectation_values.csv")
                    export_df.to_csv(export_path, index=False)

                print(f"[done] encoder={encoder} arm={arm} seed={seed}")

    pd.DataFrame(feature_rows).to_csv(os.path.join(DOC_DIR, "REPRESENTATION_FEATURE_STATISTICS.csv"), index=False)
    pd.DataFrame(quantum_rows).to_csv(os.path.join(DOC_DIR, "QUANTUM_REPRESENTATION_STATISTICS.csv"), index=False)
    pd.DataFrame(probe_rows).to_csv(os.path.join(DOC_DIR, "REPRESENTATION_PROBE_RESULTS.csv"), index=False)
    print(f"\nWrote {len(feature_rows)} feature rows, {len(quantum_rows)} quantum-representation rows, "
          f"{len(probe_rows)} probe rows, raw exports for seeds {RAW_EXPORT_SEEDS} -> {EXPORT_DIR}")


if __name__ == "__main__":
    main()
