#!/usr/bin/env python3
"""Phase 2 diagnostic run: does oversmoothing/oversquashing actually show up
in this project's real encoders on real data, at realistic depths?

Two parts, both against the real `scm_v1_black_swan_seed43` benchmark:
1. An UNTRAINED depth sweep (num_layers = 1, 2, 4, 8, 16) for all three
   architectures at fixed random init -- isolates the architectural
   question from anything training does, and is cheap enough to run many
   depths.
2. A briefly-TRAINED run at the production depth (num_layers=2) and one
   deeper depth (num_layers=8), to see whether training changes the
   picture an untrained model shows.

This is a preliminary measurement for Phase 2, not the full multi-seed
controlled ablation (that's Phase 6, once mitigation variants exist to
compare against). Results are saved under experiments/gnn_diagnostics/.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import numpy as np
import torch

from scm_dataset.modeling.config import GraphSAGEConfig, DatasetConfig, ModelConfig, TrainingConfig
from scm_dataset.modeling.pipeline import prepare
from scm_dataset.modeling.model_registry import build_model
from scm_dataset.modeling.train import train_graphsage, set_seed
from scm_dataset.gnn_diagnostics import diagnostics_runner as runner
from scm_dataset.gnn_diagnostics import visualization as viz

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "experiments", "gnn_diagnostics")
BENCHMARK_ROOT = os.path.join(os.path.dirname(__file__), "..", "data", "benchmark")
DATASET_ID = "scm_v1_black_swan_seed43"
ARCHITECTURES = ["hetero_graphsage", "gat", "gcn"]
SEED = 42


def build_cfg(architecture: str, num_layers: int) -> GraphSAGEConfig:
    return GraphSAGEConfig(
        dataset=DatasetConfig(benchmark_path=BENCHMARK_ROOT, dataset_id=DATASET_ID),
        model=ModelConfig(name=architecture, hidden_dim=32, num_layers=num_layers, dropout=0.0),
        training=TrainingConfig(epochs=3),
        seed=SEED,
    )


def run_untrained_depth_sweep():
    depths = [1, 2, 4, 8, 16]
    results = {}
    for architecture in ARCHITECTURES:
        depth_reports = {}
        for num_layers in depths:
            config = build_cfg(architecture, num_layers)
            prepared = prepare(config)
            t = sorted(prepared.examples["time"].unique())[len(prepared.examples["time"].unique()) // 2]

            feature_dims = prepared.snapshot_builder.feature_dims()
            in_dims = {nt.value: dim for nt, dim in feature_dims.items()}
            edge_types = list(prepared.snapshot_builder.topology.edge_index_dict.keys())

            set_seed(SEED)
            model = build_model(architecture, in_dims=in_dims, edge_types=edge_types,
                                 hidden_dim=32, num_layers=num_layers, dropout=0.0, aggregation="mean", num_heads=4)

            labels_df = prepared.examples[prepared.examples["time"] == t].set_index("supplier_id")
            supplier_order = prepared.snapshot_builder.supplier_id_order()
            labels_at_t = labels_df.reindex(supplier_order)["target"].fillna(0).values.astype(int)

            report = runner.run_diagnostics(model, prepared, t=int(t), architecture_name=architecture,
                                             num_layers=num_layers, labels_at_t=labels_at_t)
            depth_reports[num_layers] = report
            trend = report["oversmoothing"]["trend_summary"]
            decay = report["oversquashing"]["measured"]["sensitivity_decay_summary"]
            print(f"[untrained] {architecture:16s} L={num_layers:2d}  "
                  f"final_sim={trend['similarity_by_stage'][-1]:.4f}  "
                  f"final_rank={trend['effective_rank_by_stage'][-1]:.2f}  "
                  f"oversmoothing_signature={trend['oversmoothing_signature_present']}  "
                  f"max_hop_nonzero_sensitivity={decay.get('max_hop_with_nonzero_sensitivity')}")

        arch_dir = os.path.join(OUT_DIR, "untrained_depth_sweep", architecture)
        os.makedirs(arch_dir, exist_ok=True)
        for num_layers, report in depth_reports.items():
            runner.save_report(report, arch_dir, filename=f"depth_{num_layers}.json")
        viz.plot_depth_sweep_comparison(depth_reports, os.path.join(arch_dir, "depth_sweep.png"),
                                         title=f"{architecture}: untrained, seed={SEED}")
        results[architecture] = depth_reports
    return results


def run_trained_comparison():
    results = {}
    for num_layers in (2, 8):
        config = build_cfg("hetero_graphsage", num_layers)
        prepared = prepare(config)
        set_seed(SEED)
        train_result = train_graphsage(prepared, seed=SEED, verbose=False)
        model = train_result.model

        t = sorted(prepared.examples["time"].unique())[len(prepared.examples["time"].unique()) // 2]
        labels_df = prepared.examples[prepared.examples["time"] == t].set_index("supplier_id")
        supplier_order = prepared.snapshot_builder.supplier_id_order()
        labels_at_t = labels_df.reindex(supplier_order)["target"].fillna(0).values.astype(int)

        report = runner.run_diagnostics(model, prepared, t=int(t), architecture_name="hetero_graphsage",
                                         num_layers=num_layers, labels_at_t=labels_at_t)
        results[num_layers] = report
        trend = report["oversmoothing"]["trend_summary"]
        print(f"[trained, {train_result.best_epoch} best epoch] hetero_graphsage L={num_layers}  "
              f"final_sim={trend['similarity_by_stage'][-1]:.4f}  final_rank={trend['effective_rank_by_stage'][-1]:.2f}  "
              f"best_val_pr_auc={train_result.best_val_pr_auc:.4f}")

        out_dir = os.path.join(OUT_DIR, "trained_comparison")
        os.makedirs(out_dir, exist_ok=True)
        runner.save_report(report, out_dir, filename=f"hetero_graphsage_L{num_layers}_trained.json")
        viz.plot_oversmoothing_trend(report, os.path.join(out_dir, f"hetero_graphsage_L{num_layers}_trained.png"),
                                      title=f"hetero_graphsage trained, L={num_layers}")
    return results


if __name__ == "__main__":
    print("=== Untrained depth sweep (all 3 architectures) ===")
    run_untrained_depth_sweep()
    print("\n=== Trained comparison (hetero_graphsage, L=2 vs L=8) ===")
    run_trained_comparison()
    print(f"\nFull JSON reports + plots saved under {OUT_DIR}")
