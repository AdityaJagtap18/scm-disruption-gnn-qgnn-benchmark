#!/usr/bin/env python3
"""Phase 3 (entanglement ablation) training: trains
`AblationQuantumEncodingHead` (`quantum_encoding/ablation.py`) on an
EXISTING, frozen GraphSAGE/GAT/GCN encoder checkpoint -- never retrains
any encoder. Mirrors `run_quantum_encoding_experiment.py`'s and
`run_stage2_nonlinear_control_experiment.py`'s established pattern
exactly (same `find_latest_encoder_checkpoint`/`prepare_frozen_encoder_
input`/`extract_supplier_embeddings`/`build_v4_prepared`/`train_v2_head`/
`evaluate_v2` pipeline), substituting only the model class and adding
`--entanglement` as the knob those scripts' `--encoding`/`--config`
flags play for their own experiments.

Per the Phase 3A audit
(docs/platform-audit/22-phase3-entanglement-ablation-implementation-map.md):
only Q1 (`--entanglement none`) and Q2 (`--entanglement ring`) need new
training here. Q3 (strongly_entangling) and Q4 (angle encoding +
strongly_entangling) are ALREADY the existing production
`amplitude_quantum`/`angle_quantum` arms -- this script supports
`--entanglement strongly_entangling` only for completeness/pilot
cross-checking against those existing runs, never as a second,
independent "Q3" result.

Writes to `experiments/phase3_entanglement_ablation/` -- a directory
Phase 1/Phase 2 never touch, and which this script never writes
anywhere else.

Usage:
    python scripts/run_phase3_entanglement_ablation_training.py \\
        --entanglement none --encoding amplitude --encoder hetero_graphsage \\
        --seeds 42,43 --tag pilot
"""

from __future__ import annotations

import argparse
import os
import resource
import sys
import time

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
from scm_dataset.modeling.quantum_encoding.ablation import (  # noqa: E402
    ENTANGLEMENT_STRATEGIES,
    AblationQuantumEncodingHead,
    ablation_circuit_metrics,
)
from scm_dataset.modeling.train import class_balance_summary  # noqa: E402

OUT_DIR = "experiments/phase3_entanglement_ablation"


def _fake_frames() -> NodeFeatureFrames:
    return NodeFeatureFrames(frames={}, numeric_columns={}, categorical_columns={})


def _save_run(run_dir: str, config, model, v4prepared, train_result, eval_result, seed: int, extra: dict) -> None:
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
    parser.add_argument("--entanglement", required=True, choices=list(ENTANGLEMENT_STRATEGIES))
    parser.add_argument("--encoding", default="amplitude", choices=["angle", "amplitude", "basis"])
    parser.add_argument("--base-config", default="configs/quantum_encoding_v1.yaml")
    parser.add_argument("--encoder", default="hetero_graphsage", choices=["hetero_graphsage", "gat", "gcn"])
    parser.add_argument("--encoder-num-heads", type=int, default=None)
    parser.add_argument("--n-layers", type=int, default=2)
    parser.add_argument("--tag", default="phase3")
    parser.add_argument("--seeds", required=True, help="Comma-separated seeds.")
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--encoder-experiments-dir", default="experiments/classical_gnn")
    args = parser.parse_args()

    config = load_config(args.base_config)
    if args.epochs:
        config.training.epochs = args.epochs
    config.model.name = args.encoder
    if args.encoder_num_heads:
        config.model.num_heads = args.encoder_num_heads
    config.experiment.output_dir = OUT_DIR
    seeds = [int(s) for s in args.seeds.split(",")]
    encoder_tag = "" if args.encoder == "hetero_graphsage" else f"_{args.encoder}"

    print(f"Phase 3: encoding={args.encoding} entanglement={args.entanglement} n_layers={args.n_layers} "
          f"encoder={args.encoder} epochs={config.training.epochs} seeds={seeds}")

    # Circuit costing (Phase 3C) -- computed once (circuit structure does
    # not depend on seed), saved alongside the run artifacts.
    os.makedirs(os.path.join(OUT_DIR, "circuit_metrics"), exist_ok=True)
    costing = ablation_circuit_metrics(args.encoding, args.entanglement, n_layers=args.n_layers)
    write_json(os.path.join(OUT_DIR, "circuit_metrics", f"{args.encoding}_{args.entanglement}_circuit_metrics.json"), costing)
    print(f"  circuit metrics: n_qubits={costing['measured']['n_qubits']} "
          f"total_gates={costing['measured']['total_gate_count']} two_qubit_gates={costing['measured']['two_qubit_gate_count']} "
          f"depth={costing['measured']['circuit_depth']} trainable_quantum_params={costing['trainable_quantum_parameters']}")

    pr_aucs = []
    for seed in seeds:
        print(f"\n=== model seed {seed} (encoder frozen + {args.encoding}/{args.entanglement} ablation head) ===")
        split_suffix = config.split.strategy if config.split.strategy != "temporal" else None
        checkpoint_dir = find_latest_encoder_checkpoint(args.encoder_experiments_dir, seed, model_tag=args.encoder, split_suffix=split_suffix)
        print(f"  frozen encoder checkpoint ({args.encoder}): {checkpoint_dir}")

        benchmark = load_benchmark(config.dataset.benchmark_path, config.dataset.dataset_id)
        prepared_full = prepare_frozen_encoder_input(config, benchmark, os.path.join(checkpoint_dir, "preprocessing"))
        encoder = load_frozen_encoder(os.path.join(checkpoint_dir, "model.pt"), prepared_full, model_name=args.encoder)
        assert all(not p.requires_grad for p in encoder.parameters()), "frozen encoder must have requires_grad=False on every parameter"

        all_times = sorted(prepared_full.examples["time"].unique())
        embedding_frame = extract_supplier_embeddings(encoder, prepared_full, all_times)
        in_dim = embedding_frame.shape[1]
        v4prepared = build_v4_prepared(config, benchmark, prepared_full.examples, embedding_frame)

        set_seed(seed)
        t_construct0 = time.perf_counter()
        model = AblationQuantumEncodingHead(in_dim, encoding_type=args.encoding, entanglement=args.entanglement, n_layers=args.n_layers)
        circuit_construction_time = time.perf_counter() - t_construct0

        train_result = train_v2_head(v4prepared, model, seed=seed, verbose=False)

        t_infer0 = time.perf_counter()
        eval_result = evaluate_v2(train_result.model, v4prepared, config.threshold)
        inference_time = time.perf_counter() - t_infer0

        peak_rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss

        test_metrics = eval_result.metrics_by_split.get("test", {})
        resource_summary = train_result.model.quantum_resource_summary()
        print(f"  test: pr_auc={test_metrics.get('pr_auc')} roc_auc={test_metrics.get('roc_auc')} "
              f"accuracy={test_metrics.get('accuracy')} f1={test_metrics.get('f1')}")
        print(f"  training_time_s={train_result.training_duration_seconds:.2f} inference_time_s={inference_time:.4f} "
              f"circuit_construction_time_s={circuit_construction_time:.4f} peak_cpu_rss_kb={peak_rss_kb}")

        run_dir = new_run_dir(OUT_DIR, f"{args.tag}{encoder_tag}_{args.encoding}_{args.entanglement}_seed{seed}")
        write_json(os.path.join(run_dir, "encoder_checkpoint.json"), {"checkpoint_dir": checkpoint_dir})
        write_json(os.path.join(run_dir, "quantum_resource_summary.json"), resource_summary)
        write_json(os.path.join(run_dir, "performance_metrics.json"), {
            "training_time_seconds": train_result.training_duration_seconds,
            "inference_time_seconds": inference_time,
            "circuit_construction_time_seconds": circuit_construction_time,
            "quantum_simulation_time_seconds_per_call_measured": costing["measured"]["circuit_execution_time_seconds_per_call"],
            "peak_cpu_rss_kb_cumulative_process": peak_rss_kb,
            "peak_gpu_memory": "not applicable -- CPU-only quantum simulation (default.qubit)",
        })
        _save_run(run_dir, config, train_result.model, v4prepared, train_result, eval_result, seed, {
            "encoding_type": args.encoding, "entanglement": args.entanglement, "in_dim": in_dim,
            "encoder_checkpoint": checkpoint_dir, "quantum": resource_summary,
        })
        print(f"  saved -> {run_dir}")
        if test_metrics.get("pr_auc") is not None:
            pr_aucs.append(test_metrics["pr_auc"])

    if len(seeds) > 1 and pr_aucs:
        summary = {
            "encoding_type": args.encoding, "entanglement": args.entanglement, "encoder": args.encoder, "seeds": seeds,
            "pr_auc": {"mean": float(np.mean(pr_aucs)), "std": float(np.std(pr_aucs)), "min": float(np.min(pr_aucs)), "max": float(np.max(pr_aucs)), "n_seeds": len(pr_aucs)},
        }
        summary_path = os.path.join(OUT_DIR, f"multiseed_summary_{args.tag}{encoder_tag}_{args.encoding}_{args.entanglement}_seeds_{'-'.join(str(s) for s in seeds)}.json")
        write_json(summary_path, summary)
        print(f"\nMulti-seed summary -> {summary_path}\n  PR-AUC: {summary['pr_auc']}")


if __name__ == "__main__":
    main()
