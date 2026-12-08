#!/usr/bin/env python3
"""QGNN Research Validation master prompt, Stage 5: rolling-origin
temporal generalization. Per Section 8.1's audit (documented in
`docs/results/qgnn_research_validation/EXPERIMENT_PROTOCOL.md` Section
5): this dataset has exactly 104 time periods (t=0-103), and the
existing primary split's test window already uses the LAST 16 periods
(t=88-103) -- there is no genuinely later period beyond the dataset's
own coverage. This script instead constructs ROLLING-ORIGIN splits
entirely within the existing t=0-103 range, using the EXISTING,
unmodified `temporal_split(horizon_periods, train_frac, val_frac)`
function with a SMALLER `horizon_periods` -- each one still respects
train < validation < test chronologically, and each one's test window
represents a period genuinely unseen relative to THAT split's own
training cutoff, even though it is not later than the dataset's overall
coverage.

Per Section 8.2's critical instruction: a frozen encoder checkpoint
trained for the PRIMARY split (train ending t=72) has already seen data
up to t=72, which is LATER than a rolling split's own earlier test
window -- reusing that checkpoint would leak future information into an
earlier evaluation. This script therefore TRAINS A FRESH ENCODER from
scratch for every rolling split, using ONLY that split's own training
period -- never reusing the primary split's checkpoints.

Rolling splits used (both newly designed, neither overlapping the
primary split's own file on disk -- `data/benchmark/*/splits/
temporal_split.csv` is never read directly or modified; a custom split
DataFrame is substituted into an in-memory `BenchmarkData` copy via
`dataclasses.replace`, per `pipeline.prepare_from_benchmark`'s own
documented support for this):

    rolling1: temporal_split(horizon_periods=60) -> train=0-41, validation=42-50, test=51-59
    rolling2: temporal_split(horizon_periods=80) -> train=0-55, validation=56-67, test=68-79

Trains all four arms (classical_full, matched_classical, angle_quantum,
amplitude_quantum; basis excluded per the master prompt's deferral) per
seed, reusing the SAME in-process trained encoder and PreparedData for
all four -- never reloading from disk, since the encoder was just
trained fresh in this same run, not reused from an existing checkpoint.

Usage:
    python scripts/run_stage5_rolling_split_experiment.py --rolling-split rolling1 --encoder hetero_graphsage --seeds 42,43,44,45,46
"""

from __future__ import annotations

import argparse
import dataclasses
import math
import os
import sys

import numpy as np
import pandas as pd
import torch

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from scm_dataset.benchmark.splits import temporal_split  # noqa: E402
from scm_dataset.modeling.config import load_config  # noqa: E402
from scm_dataset.modeling.data import load_benchmark  # noqa: E402
from scm_dataset.modeling.evaluate import evaluate_experiment, render_all_plots  # noqa: E402,F401
from scm_dataset.modeling.experiment import build_run_metadata, new_run_dir, save_config, write_json  # noqa: E402
from scm_dataset.modeling.graph_embedding_reduction import extract_supplier_embeddings  # noqa: E402
from scm_dataset.modeling.pipeline import prepare_from_benchmark  # noqa: E402
from scm_dataset.modeling.qgnn_v2 import evaluate_v2, set_seed, train_v2_head  # noqa: E402
from scm_dataset.modeling.quantum.heads import HybridQuantumHead, MatchedCapacityClassicalHead  # noqa: E402
from scm_dataset.modeling.quantum.model import build_v4_prepared  # noqa: E402
from scm_dataset.modeling.quantum_encoding.heads import QuantumEncodingHead  # noqa: E402
from scm_dataset.modeling.train import class_balance_summary, train_graphsage  # noqa: E402

ROLLING_SPLITS = {
    "rolling1": {"horizon_periods": 60},
    "rolling2": {"horizon_periods": 80},
}


def build_rolling_benchmark(config, rolling_split: str):
    """`pipeline._apply_temporal_split` requires every example's
    prediction time to have a split entry (missing times raise, not
    silently drop) -- but `examples` itself covers the FULL dataset
    (prediction times up to ~benchmark.horizon_periods), while a
    rolling-origin split only wants times before its own, earlier
    cutoff. Rather than truncating `examples` (which `prepare_from_
    benchmark` builds internally, with no clean hook to intercept
    without modifying `pipeline.py`), this builds a split DataFrame
    covering the FULL time range, using the existing, unmodified
    `temporal_split()` for everything before the rolling horizon and an
    explicit `"excluded"` label (never equal to `"train"`/
    `"validation"`/`"test"`, so every downstream filter -- confirmed
    directly in `train.py`/`evaluate.py`, which all compare by exact
    string equality -- silently ignores these rows rather than treating
    them as any real split) for everything at or after it. This is the
    one new mechanism this stage introduces; it changes WHICH rows
    `train_graphsage`/`evaluate_experiment` ever see, never how they
    process whichever rows they do see."""
    horizon = ROLLING_SPLITS[rolling_split]["horizon_periods"]
    benchmark = load_benchmark(config.dataset.benchmark_path, config.dataset.dataset_id)
    within_horizon = temporal_split(horizon, train_frac=config.split.train_frac, val_frac=config.split.val_frac)
    full_horizon = benchmark.horizon_periods
    beyond_horizon = pd.DataFrame({"time": range(horizon, full_horizon), "split": "excluded"})
    custom_split = pd.concat([within_horizon, beyond_horizon], ignore_index=True)
    rolling_benchmark = dataclasses.replace(benchmark, splits={**benchmark.splits, "temporal": custom_split})
    return rolling_benchmark, within_horizon


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-config", default="configs/graphsage.yaml")
    parser.add_argument("--encoder", default="hetero_graphsage", choices=["hetero_graphsage", "gat", "gcn"])
    parser.add_argument("--encoder-num-heads", type=int, default=None)
    parser.add_argument("--rolling-split", required=True, choices=list(ROLLING_SPLITS))
    parser.add_argument("--seeds", required=True)
    parser.add_argument("--epochs", type=int, default=None)
    args = parser.parse_args()

    config = load_config(args.base_config)
    config.model.name = args.encoder
    if args.encoder_num_heads:
        config.model.num_heads = args.encoder_num_heads
    if args.epochs:
        config.training.epochs = args.epochs
    config.experiment.output_dir = "experiments/qgnn_research_validation/stage5_temporal_generalization"
    seeds = [int(s) for s in args.seeds.split(",")]
    encoder_tag = "" if args.encoder == "hetero_graphsage" else f"_{args.encoder}"

    rolling_benchmark, custom_split = build_rolling_benchmark(config, args.rolling_split)
    counts = custom_split["split"].value_counts()
    print(f"Stage 5: rolling_split={args.rolling_split} encoder={args.encoder} "
          f"train/val/test periods={counts.get('train',0)}/{counts.get('validation',0)}/{counts.get('test',0)}")

    for seed in seeds:
        print(f"\n=== model seed {seed} ===")
        prepared = prepare_from_benchmark(config, rolling_benchmark)

        # --- classical_full: train the encoder itself, FRESH, on this rolling split only ---
        set_seed(seed)
        train_result = train_graphsage(prepared, seed=seed, verbose=False)
        eval_result = evaluate_experiment(train_result.model, prepared, config.threshold)
        test_metrics = eval_result.metrics_by_split.get("test", {})
        print(f"  classical_full: pr_auc={test_metrics.get('pr_auc')} roc_auc={test_metrics.get('roc_auc')}")

        run_dir = new_run_dir(config.experiment.output_dir, f"{args.rolling_split}{encoder_tag}_classical_full_seed{seed}")
        save_config(run_dir, config)
        torch.save(train_result.model.state_dict(), os.path.join(run_dir, "model.pt"))
        prepared.preprocessor.save(os.path.join(run_dir, "preprocessing"))
        eval_result.predictions.to_csv(os.path.join(run_dir, "predictions.csv"), index=False)
        write_json(os.path.join(run_dir, "metrics.json"), {"threshold": eval_result.threshold, "by_split": eval_result.metrics_by_split})
        write_json(os.path.join(run_dir, "calibration.json"), eval_result.calibration_by_split)
        train_result.history.to_csv(os.path.join(run_dir, "training_history.csv"), index=False)
        metadata = build_run_metadata(config, rolling_benchmark, prepared.frames, seed=seed,
                                       split_summary=class_balance_summary(prepared.examples),
                                       training_duration_seconds=train_result.training_duration_seconds,
                                       extra={"rolling_split": args.rolling_split, "split_periods": counts.to_dict()})
        write_json(os.path.join(run_dir, "run_metadata.json"), metadata)
        print(f"  saved -> {run_dir}")

        # --- extract embeddings from the FRESHLY-TRAINED (this run, this split) encoder ---
        encoder_model = train_result.model
        encoder_model.eval()
        for p in encoder_model.parameters():
            p.requires_grad_(False)
        all_times = sorted(prepared.examples["time"].unique())
        embedding_frame = extract_supplier_embeddings(encoder_model, prepared, all_times)
        in_dim = embedding_frame.shape[1]
        v4prepared = build_v4_prepared(config, rolling_benchmark, prepared.examples, embedding_frame)

        arms = {
            "matched_classical": lambda: MatchedCapacityClassicalHead(in_dim, n_qubits=6),
            "angle_quantum": lambda: HybridQuantumHead(in_dim, n_qubits=6, n_layers=2, ansatz="strongly_entangling"),
            "amplitude_quantum": lambda: QuantumEncodingHead(in_dim, encoding_type="amplitude"),
        }
        for arm_name, build_model in arms.items():
            set_seed(seed)
            model = build_model()
            arm_train = train_v2_head(v4prepared, model, seed=seed, verbose=False)
            arm_eval = evaluate_v2(arm_train.model, v4prepared, config.threshold)
            arm_test = arm_eval.metrics_by_split.get("test", {})
            print(f"  {arm_name}: pr_auc={arm_test.get('pr_auc')} roc_auc={arm_test.get('roc_auc')}")

            arm_run_dir = new_run_dir(config.experiment.output_dir, f"{args.rolling_split}{encoder_tag}_{arm_name}_seed{seed}")
            save_config(arm_run_dir, config)
            torch.save(arm_train.model.state_dict(), os.path.join(arm_run_dir, "model.pt"))
            arm_eval.predictions.to_csv(os.path.join(arm_run_dir, "predictions.csv"), index=False)
            write_json(os.path.join(arm_run_dir, "metrics.json"), {"threshold": arm_eval.threshold, "by_split": arm_eval.metrics_by_split})
            write_json(os.path.join(arm_run_dir, "calibration.json"), arm_eval.calibration_by_split)
            arm_train.history.to_csv(os.path.join(arm_run_dir, "training_history.csv"), index=False)
            arm_metadata = build_run_metadata(config, rolling_benchmark, prepared.frames, seed=seed,
                                               split_summary=class_balance_summary(v4prepared.examples),
                                               training_duration_seconds=arm_train.training_duration_seconds,
                                               extra={"rolling_split": args.rolling_split, "arm": arm_name, "in_dim": in_dim})
            write_json(os.path.join(arm_run_dir, "run_metadata.json"), arm_metadata)
            print(f"    saved -> {arm_run_dir}")


if __name__ == "__main__":
    main()
