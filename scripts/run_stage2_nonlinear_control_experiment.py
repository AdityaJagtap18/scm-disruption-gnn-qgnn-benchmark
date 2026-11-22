#!/usr/bin/env python3
"""QGNN Research Validation master prompt, Stage 2: trains the
parameter-matched nonlinear classical control
(`qgnn_research_validation/nonlinear_control.py`) on the EXISTING,
frozen encoder checkpoints -- never retrains any encoder. Mirrors
`run_quantum_encoding_experiment.py`'s frozen-encoder-reuse pattern
exactly (same `find_latest_encoder_checkpoint`/`prepare_frozen_encoder_
input`/`extract_supplier_embeddings`/`build_v4_prepared`/`train_v2_head`/
`evaluate_v2` pipeline), substituting only the model class.

Usage:
    python scripts/run_stage2_nonlinear_control_experiment.py --config nonlinear3_h1 --encoder hetero_graphsage --seeds 42,...,71
"""

from __future__ import annotations

import argparse
import os
import sys

import numpy as np
import torch

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from _analysis_common import find_latest_encoder_checkpoint  # noqa: E402

from scm_dataset.modeling.config import load_config  # noqa: E402
from scm_dataset.modeling.data import load_benchmark  # noqa: E402
from scm_dataset.modeling.evaluate import render_all_plots  # noqa: E402
from scm_dataset.modeling.experiment import build_run_metadata, new_run_dir, save_config, write_json  # noqa: E402
from scm_dataset.modeling.features import NodeFeatureFrames  # noqa: E402
from scm_dataset.modeling.graph_embedding_reduction import (  # noqa: E402
    extract_supplier_embeddings,
    load_frozen_encoder,
    prepare_frozen_encoder_input,
)
from scm_dataset.modeling.qgnn_v2 import evaluate_v2, set_seed, train_v2_head  # noqa: E402
from scm_dataset.modeling.quantum.model import build_v4_prepared  # noqa: E402
from scm_dataset.modeling.qgnn_research_validation.nonlinear_control import (  # noqa: E402
    CANDIDATE_CONFIGS,
    NonlinearClassicalControl,
)
from scm_dataset.modeling.train import class_balance_summary  # noqa: E402


def _fake_frames() -> NodeFeatureFrames:
    return NodeFeatureFrames(frames={}, numeric_columns={}, categorical_columns={})


def _save_run(run_dir, config, model, v4prepared, train_result, eval_result, seed: int, extra: dict) -> None:
    save_config(run_dir, config)
    torch.save(model.state_dict(), os.path.join(run_dir, "model.pt"))
    train_result.history.to_csv(os.path.join(run_dir, "training_history.csv"), index=False)
    eval_result.predictions.to_csv(os.path.join(run_dir, "predictions.csv"), index=False)
    eval_result.risk_ranking.to_csv(os.path.join(run_dir, "supplier_risk_ranking.csv"), index=False)
    write_json(os.path.join(run_dir, "metrics.json"), {"threshold": eval_result.threshold, "threshold_policy": eval_result.threshold_policy, "by_split": eval_result.metrics_by_split})
    write_json(os.path.join(run_dir, "calibration.json"), eval_result.calibration_by_split)
    write_json(os.path.join(run_dir, "onset_breakdown.json"), eval_result.onset_breakdown)
    render_all_plots(eval_result, train_result.history, os.path.join(run_dir, "plots"))
    metadata = build_run_metadata(config, v4prepared.benchmark, _fake_frames(), seed=seed,
                                   split_summary=class_balance_summary(v4prepared.examples),
                                   training_duration_seconds=train_result.training_duration_seconds, extra=extra)
    write_json(os.path.join(run_dir, "run_metadata.json"), metadata)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", required=True, choices=list(CANDIDATE_CONFIGS))
    parser.add_argument("--base-config", default="configs/quantum_encoding_v1.yaml")
    parser.add_argument("--encoder", default="hetero_graphsage", choices=["hetero_graphsage", "gat", "gcn"])
    parser.add_argument("--encoder-num-heads", type=int, default=None)
    parser.add_argument("--tag", default="stage2")
    parser.add_argument("--seeds", required=True, help="Comma-separated seeds.")
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--encoder-experiments-dir", default="experiments/classical_gnn")
    args = parser.parse_args()

    nl_cfg = CANDIDATE_CONFIGS[args.config]
    config = load_config(args.base_config)
    if args.epochs:
        config.training.epochs = args.epochs
    config.model.name = args.encoder
    if args.encoder_num_heads:
        config.model.num_heads = args.encoder_num_heads
    config.experiment.output_dir = "experiments/qgnn_research_validation/stage2_classical_controls"
    seeds = [int(s) for s in args.seeds.split(",")]
    encoder_tag = "" if args.encoder == "hetero_graphsage" else f"_{args.encoder}"

    print(f"Stage 2: nonlinear control config={args.config} (hidden_dim={nl_cfg['hidden_dim']}, "
          f"output_dim={nl_cfg['output_dim']}, target~{nl_cfg['target_params']} params) "
          f"encoder={args.encoder} epochs={config.training.epochs}")

    pr_aucs = []
    for seed in seeds:
        print(f"\n=== model seed {seed} ===")
        split_suffix = config.split.strategy if config.split.strategy != "temporal" else None
        checkpoint_dir = find_latest_encoder_checkpoint(args.encoder_experiments_dir, seed, model_tag=args.encoder, split_suffix=split_suffix)
        print(f"  frozen encoder checkpoint ({args.encoder}): {checkpoint_dir}")

        benchmark = load_benchmark(config.dataset.benchmark_path, config.dataset.dataset_id)
        prepared_full = prepare_frozen_encoder_input(config, benchmark, os.path.join(checkpoint_dir, "preprocessing"))
        encoder = load_frozen_encoder(os.path.join(checkpoint_dir, "model.pt"), prepared_full, model_name=args.encoder)
        assert all(not p.requires_grad for p in encoder.parameters())

        all_times = sorted(prepared_full.examples["time"].unique())
        embedding_frame = extract_supplier_embeddings(encoder, prepared_full, all_times)
        in_dim = embedding_frame.shape[1]
        v4prepared = build_v4_prepared(config, benchmark, prepared_full.examples, embedding_frame)

        set_seed(seed)
        model = NonlinearClassicalControl(in_dim, nl_cfg["hidden_dim"], nl_cfg["output_dim"])
        param_summary = model.parameter_count_summary()
        train_result = train_v2_head(v4prepared, model, seed=seed, verbose=False)
        eval_result = evaluate_v2(train_result.model, v4prepared, config.threshold)
        test_metrics = eval_result.metrics_by_split.get("test", {})
        print(f"  test: pr_auc={test_metrics.get('pr_auc')} roc_auc={test_metrics.get('roc_auc')} params={param_summary['total_trainable_parameters']}")

        run_dir = new_run_dir(config.experiment.output_dir, f"{args.tag}{encoder_tag}_{args.config}_seed{seed}")
        write_json(os.path.join(run_dir, "encoder_checkpoint.json"), {"checkpoint_dir": checkpoint_dir})
        write_json(os.path.join(run_dir, "parameter_count_summary.json"), param_summary)
        _save_run(run_dir, config, train_result.model, v4prepared, train_result, eval_result, seed,
                  {"encoder": args.encoder, "in_dim": in_dim, "encoder_checkpoint": checkpoint_dir,
                   "nonlinear_control_config": args.config, "parameter_summary": param_summary})
        print(f"  saved -> {run_dir}")
        if test_metrics.get("pr_auc") is not None:
            pr_aucs.append(test_metrics["pr_auc"])

    if pr_aucs:
        summary = {"config": args.config, "encoder": args.encoder, "n_seeds": len(pr_aucs),
                   "pr_auc": {"mean": float(np.mean(pr_aucs)), "std": float(np.std(pr_aucs)),
                              "min": float(np.min(pr_aucs)), "max": float(np.max(pr_aucs))}}
        summary_path = os.path.join(config.experiment.output_dir,
                                     f"multiseed_summary_{args.tag}{encoder_tag}_{args.config}_seeds_{'-'.join(str(s) for s in seeds)}.json")
        write_json(summary_path, summary)
        print(f"\nMulti-seed summary -> {summary_path}\n  PR-AUC: {summary['pr_auc']}")


if __name__ == "__main__":
    main()
