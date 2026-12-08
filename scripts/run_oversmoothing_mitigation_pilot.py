#!/usr/bin/env python3
"""Phase 3A + 3B (Technique A, Residual): a single-seed PILOT comparing the
original GraphSAGE against the new `hetero_graphsage_residual` variant, at
the depths Phase 2 showed bracket GraphSAGE's collapse point (L=2/3/4/6).

This is explicitly a pilot (1 seed, a reduced training budget), per the
task brief's own instruction to "run a small pilot first to detect
implementation problems" before committing to a multi-seed study. Results
and this limitation are both recorded in the output JSON/CSV, not just in
this docstring.

Training budget for this pilot: 15 epochs, early-stopping patience 5 --
smaller than the project's production default (100 epochs / patience 10,
see modeling/config.py::TrainingConfig) purely for turnaround time in this
environment. This is a documented, deliberate deviation, not a silent one.
"""
from __future__ import annotations

import copy
import dataclasses
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import numpy as np
import pandas as pd
import torch

from scm_dataset.modeling.config import GraphSAGEConfig, DatasetConfig, ModelConfig, TrainingConfig, ThresholdConfig
from scm_dataset.modeling.pipeline import prepare
from scm_dataset.modeling.model_registry import build_model
from scm_dataset.modeling.train import train_graphsage, set_seed
from scm_dataset.modeling.evaluate import evaluate_experiment
from scm_dataset.gnn_diagnostics import diagnostics_runner as runner
from scm_dataset.gnn_diagnostics import visualization as viz

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "experiments", "oversmoothing_mitigation")
BENCHMARK_ROOT = os.path.join(os.path.dirname(__file__), "..", "data", "benchmark")
DATASET_ID = "scm_v1_black_swan_seed43"
SEED = 42
HIDDEN_DIM = 32
PILOT_EPOCHS = 15
PILOT_PATIENCE = 5
DEPTHS = [2, 3, 4, 6]
ARCHITECTURES = ["hetero_graphsage", "hetero_graphsage_residual"]


def base_config() -> GraphSAGEConfig:
    return GraphSAGEConfig(
        dataset=DatasetConfig(benchmark_path=BENCHMARK_ROOT, dataset_id=DATASET_ID),
        model=ModelConfig(name="hetero_graphsage", hidden_dim=HIDDEN_DIM, num_layers=2, dropout=0.20),
        training=TrainingConfig(epochs=PILOT_EPOCHS, early_stopping_patience=PILOT_PATIENCE),
        threshold=ThresholdConfig(),
        seed=SEED,
    )


def diagnostics_for_model(model, prepared, num_layers, architecture, labels_at_t=None):
    t = sorted(prepared.examples["time"].unique())
    mid_t = t[len(t) // 2]
    return runner.run_diagnostics(model, prepared, t=int(mid_t), architecture_name=architecture,
                                   num_layers=num_layers, labels_at_t=labels_at_t)


def labels_at_mid_t(prepared):
    t = sorted(prepared.examples["time"].unique())
    mid_t = t[len(t) // 2]
    labels_df = prepared.examples[prepared.examples["time"] == mid_t].set_index("supplier_id")
    supplier_order = prepared.snapshot_builder.supplier_id_order()
    return labels_df.reindex(supplier_order)["target"].fillna(0).values.astype(int)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    config = base_config()
    print("Preparing benchmark once (feature frames / preprocessor are architecture- and depth-independent)...")
    prepared = prepare(config)
    labels = labels_at_mid_t(prepared)

    rows = []
    untrained_reports = {}
    trained_reports = {}

    for architecture in ARCHITECTURES:
        for num_layers in DEPTHS:
            cfg_variant = dataclasses.replace(
                config,
                model=ModelConfig(name=architecture, hidden_dim=HIDDEN_DIM, num_layers=num_layers, dropout=0.20),
            )

            # --- untrained diagnostics ---
            in_dims = {nt.value: dim for nt, dim in prepared.snapshot_builder.feature_dims().items()}
            edge_types = list(prepared.snapshot_builder.topology.edge_index_dict.keys())
            set_seed(SEED)
            untrained_model = build_model(architecture, in_dims=in_dims, edge_types=edge_types, hidden_dim=HIDDEN_DIM,
                                           num_layers=num_layers, dropout=0.20, aggregation="mean", num_heads=4)
            untrained_report = diagnostics_for_model(untrained_model, prepared, num_layers, architecture, labels)
            untrained_reports[(architecture, num_layers)] = untrained_report

            # --- trained run ---
            prepared.config = cfg_variant
            set_seed(SEED)
            t0 = time.time()
            train_result = train_graphsage(prepared, seed=SEED, verbose=False)
            wall_time_s = time.time() - t0
            evaluation = evaluate_experiment(train_result.model, prepared, cfg_variant.threshold)
            trained_report = diagnostics_for_model(train_result.model, prepared, num_layers, architecture, labels)
            trained_reports[(architecture, num_layers)] = trained_report

            n_params = sum(p.numel() for p in train_result.model.parameters())
            val_m = evaluation.metrics_by_split.get("validation", {})
            test_m = evaluation.metrics_by_split.get("test", {})
            trend = trained_report["oversmoothing"]["trend_summary"]

            row = {
                "architecture": architecture,
                "num_layers": num_layers,
                "seed": SEED,
                "n_params": n_params,
                "wall_time_s": round(wall_time_s, 2),
                "best_epoch": train_result.best_epoch,
                "stopped_early": train_result.stopped_early,
                "train_loss_final": train_result.history["train_loss"].iloc[-1] if len(train_result.history) else None,
                "val_loss_final": train_result.history["validation_loss"].iloc[-1] if len(train_result.history) else None,
                "val_pr_auc": val_m.get("pr_auc"),
                "val_roc_auc": val_m.get("roc_auc"),
                "val_precision": val_m.get("precision"),
                "val_recall": val_m.get("recall"),
                "val_f1": val_m.get("f1"),
                "test_pr_auc": test_m.get("pr_auc"),
                "test_roc_auc": test_m.get("roc_auc"),
                "test_precision": test_m.get("precision"),
                "test_recall": test_m.get("recall"),
                "test_f1": test_m.get("f1"),
                "untrained_final_similarity": untrained_report["oversmoothing"]["trend_summary"]["similarity_by_stage"][-1],
                "untrained_final_effective_rank": untrained_report["oversmoothing"]["trend_summary"]["effective_rank_by_stage"][-1],
                "trained_final_similarity": trend["similarity_by_stage"][-1],
                "trained_final_effective_rank": trend["effective_rank_by_stage"][-1],
                "trained_final_stage_collapsed": trend["final_stage_collapsed"],
            }
            rows.append(row)
            print(f"{architecture:28s} L={num_layers}  best_epoch={train_result.best_epoch:2d}  "
                  f"val_pr_auc={row['val_pr_auc']:.4f}  test_pr_auc={row['test_pr_auc']:.4f}  "
                  f"trained_rank={row['trained_final_effective_rank']:.2f}  "
                  f"wall_time={wall_time_s:.1f}s  n_params={n_params}")

            arch_dir = os.path.join(OUT_DIR, "pilot", architecture)
            os.makedirs(arch_dir, exist_ok=True)
            runner.save_report(untrained_report, arch_dir, filename=f"L{num_layers}_untrained.json")
            runner.save_report(trained_report, arch_dir, filename=f"L{num_layers}_trained.json")
            train_result.history.to_csv(os.path.join(arch_dir, f"L{num_layers}_training_history.csv"), index=False)

    comparison = pd.DataFrame(rows)
    comparison_path = os.path.join(OUT_DIR, "pilot_comparison_table.csv")
    comparison.to_csv(comparison_path, index=False)
    with open(os.path.join(OUT_DIR, "pilot_comparison_table.json"), "w") as f:
        json.dump(json.loads(comparison.to_json(orient="records")), f, indent=2)

    # Plots: baseline vs residual, effective rank / PR-AUC vs depth
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for architecture in ARCHITECTURES:
        sub = comparison[comparison.architecture == architecture].sort_values("num_layers")
        axes[0].plot(sub.num_layers, sub.trained_final_effective_rank, marker="o", label=architecture)
        axes[1].plot(sub.num_layers, sub.test_pr_auc, marker="o", label=architecture)
    axes[0].set_xlabel("num_layers"); axes[0].set_ylabel("Trained final-layer effective rank")
    axes[0].set_title("Representation collapse vs. depth"); axes[0].legend()
    axes[1].set_xlabel("num_layers"); axes[1].set_ylabel("Test PR-AUC")
    axes[1].set_title("Predictive performance vs. depth"); axes[1].legend()
    fig.suptitle(f"GraphSAGE baseline vs. Residual -- pilot, seed={SEED}, {PILOT_EPOCHS}-epoch budget")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "pilot_baseline_vs_residual.png"), dpi=150)
    plt.close(fig)

    print(f"\nSaved comparison table to {comparison_path}")
    print(f"Saved plot to {os.path.join(OUT_DIR, 'pilot_baseline_vs_residual.png')}")


if __name__ == "__main__":
    main()
