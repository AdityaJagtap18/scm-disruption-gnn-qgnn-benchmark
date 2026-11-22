#!/usr/bin/env python3
"""Quantum Encoding, Circuit Costing & Transpilation -- Phase 5: the
ONLY execution phase this new extension is authorized to run so far
(per the approved plan's stop condition). Trains `QuantumEncodingHead`
(`src/scm_dataset/modeling/quantum_encoding/heads.py`) with each of the
three encodings (angle/amplitude/basis) on the EXISTING primary
(temporal) split and the EXISTING, frozen GraphSAGE-Full encoder --
never retrained, reused exactly as `run_qgnn_v4_experiment.py` already
does for the same encoder/split.

EXP-01 (angle encoding) reuses the existing `20261116T145517Z_
primary_phase08_rerun_quantum_seed{42-46}` runs
(`experiments/qgnn_v4/`) rather than retraining -- those ARE this
project's existing angle-encoding/strongly_entangling/primary-split
result at 5 seeds; this script's own `--encoding angle` runs are only
for completeness (e.g. if circuit-level metrics specifically from this
module's own head construction are wanted) and are clearly labeled as
such, never presented as a second, independent angle-encoding result.

EXP-02 (amplitude) and EXP-03 (basis) are genuinely new, small
head-only training runs -- the encoder is frozen throughout.

Usage:
    python scripts/run_quantum_encoding_experiment.py --encoding amplitude --seeds 42,43,44,45,46
    python scripts/run_quantum_encoding_experiment.py --encoding basis --seeds 42,43,44,45,46
    python scripts/run_quantum_encoding_experiment.py --encoding angle --seeds 42,43,44,45,46
"""

from __future__ import annotations

import argparse
import os
import resource
import sys
import time

import numpy as np
import torch
import yaml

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
from scm_dataset.modeling.quantum_encoding.circuit_builder import n_qubits_for_encoding  # noqa: E402
from scm_dataset.modeling.quantum_encoding.costing import circuit_metrics  # noqa: E402
from scm_dataset.modeling.quantum_encoding.heads import QuantumEncodingHead  # noqa: E402
from scm_dataset.modeling.quantum_encoding.transpilation import transpile_and_compare  # noqa: E402
from scm_dataset.modeling.train import class_balance_summary  # noqa: E402


def _fake_frames() -> NodeFeatureFrames:
    return NodeFeatureFrames(frames={}, numeric_columns={}, categorical_columns={})


def _save_run(run_dir: str, config, model, v4prepared, train_result, eval_result, seed: int, extra_metadata: dict) -> None:
    save_config(run_dir, config)
    torch.save(model.state_dict(), os.path.join(run_dir, "model.pt"))
    train_result.history.to_csv(os.path.join(run_dir, "training_history.csv"), index=False)
    eval_result.predictions.to_csv(os.path.join(run_dir, "predictions.csv"), index=False)
    eval_result.risk_ranking.to_csv(os.path.join(run_dir, "supplier_risk_ranking.csv"), index=False)
    write_json(os.path.join(run_dir, "metrics.json"), {"threshold": eval_result.threshold, "threshold_policy": eval_result.threshold_policy, "by_split": eval_result.metrics_by_split})
    write_json(os.path.join(run_dir, "calibration.json"), eval_result.calibration_by_split)
    write_json(os.path.join(run_dir, "onset_breakdown.json"), eval_result.onset_breakdown)
    render_all_plots(eval_result, train_result.history, os.path.join(run_dir, "plots"))
    metadata = build_run_metadata(
        config, v4prepared.benchmark, _fake_frames(), seed=seed,
        split_summary=class_balance_summary(v4prepared.examples),
        training_duration_seconds=train_result.training_duration_seconds,
        extra=extra_metadata,
    )
    write_json(os.path.join(run_dir, "run_metadata.json"), metadata)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default="configs/quantum_encoding_v1.yaml")
    parser.add_argument("--encoding", required=True, choices=["angle", "amplitude", "basis"])
    parser.add_argument("--tag", default="exp")
    parser.add_argument("--seeds", default=None, help="Comma-separated model seeds; defaults to the config's experiment.seeds.")
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--device", default=None, help="Override the config's quantum_encoding.device (e.g. lightning.gpu) -- "
                                                          "Phase 6 CPU/GPU execution-matrix spot check only; default.qubit "
                                                          "remains every other run's device, unchanged.")
    parser.add_argument("--encoder-experiments-dir", default="experiments/classical_gnn")
    parser.add_argument("--encoder", default="hetero_graphsage", choices=["hetero_graphsage", "gat", "gcn"],
                        help="Phase 7 (future architecture expansion) interface: which already-trained, already-frozen "
                             "classical encoder's checkpoint to reuse, mirroring run_qgnn_v4_experiment.py's --encoder flag "
                             "exactly. Default 'hetero_graphsage' is the only encoder this phase's own Phase 5 run uses; "
                             "GAT/GCN are wired in for later use but NOT executed by this phase, per the approved "
                             "stop condition ('do not run GAT/GCN experiments during the initial implementation').")
    parser.add_argument("--encoder-num-heads", type=int, default=None,
                        help="Override config's model.num_heads when --encoder gat -- must match the num_heads the "
                             "reused GAT checkpoint was actually trained with. Ignored for hetero_graphsage/gcn.")
    args = parser.parse_args()

    config = load_config(args.config)
    with open(args.config) as f:
        raw = yaml.safe_load(f) or {}
    qe_cfg = raw.get("quantum_encoding", {"n_layers": 2, "ansatz": "strongly_entangling", "diff_method": "backprop", "device": "default.qubit"})
    if args.device:
        qe_cfg = dict(qe_cfg, device=args.device, diff_method="adjoint" if args.device in ("lightning.gpu", "lightning.qubit") else qe_cfg["diff_method"])
    if args.epochs:
        config.training.epochs = args.epochs
    config.model.name = args.encoder  # which architecture prepare_frozen_encoder_input/load_frozen_encoder reconstruct before load_state_dict
    if args.encoder_num_heads:
        config.model.num_heads = args.encoder_num_heads
    seeds = [int(s) for s in args.seeds.split(",")] if args.seeds else list(config.experiment.seeds)
    n_qubits = n_qubits_for_encoding(args.encoding)

    print(f"Quantum Encoding Phase 5: encoding={args.encoding} n_qubits={n_qubits} "
          f"ansatz={qe_cfg['ansatz']} n_layers={qe_cfg['n_layers']} device={qe_cfg['device']} "
          f"dataset={config.dataset.dataset_id} epochs={config.training.epochs}")

    # Circuit costing + transpilation metrics (Phases 3-4) -- computed
    # ONCE per encoding (circuit structure does not depend on seed), not
    # per training run, and saved alongside the run artifacts per the
    # approved output-directory structure.
    costing = circuit_metrics(args.encoding, n_layers=qe_cfg["n_layers"], ansatz=qe_cfg["ansatz"])
    transpilation_results = {
        f"optimization_level_{level}": transpile_and_compare(args.encoding, optimization_level=level)
        for level in (0, 1, 2, 3)
    }
    os.makedirs("experiments/quantum_encoding/circuit_metrics", exist_ok=True)
    os.makedirs("experiments/quantum_encoding/transpilation", exist_ok=True)
    write_json(f"experiments/quantum_encoding/circuit_metrics/{args.encoding}_circuit_metrics.json", costing)
    write_json(f"experiments/quantum_encoding/transpilation/{args.encoding}_transpilation.json", transpilation_results)
    print(f"  circuit metrics: n_qubits={costing['measured']['n_qubits']} "
          f"total_gates={costing['measured']['total_gate_count']} depth={costing['measured']['circuit_depth']}")

    encoder_tag = "" if args.encoder == "hetero_graphsage" else f"_{args.encoder}"  # keeps GraphSAGE run-dir/summary names unchanged; GAT/GCN get a disambiguating suffix so they never collide with GraphSAGE's or each other's summary files

    pr_aucs = []
    for seed in seeds:
        print(f"\n=== model seed {seed} (encoder frozen + {args.encoding}-encoding head) ===")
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
        model = QuantumEncodingHead(in_dim, encoding_type=args.encoding, n_layers=qe_cfg["n_layers"], ansatz=qe_cfg["ansatz"], diff_method=qe_cfg["diff_method"], device_name=qe_cfg["device"])
        circuit_construction_time = time.perf_counter() - t_construct0

        train_result = train_v2_head(v4prepared, model, seed=seed, verbose=False)

        t_infer0 = time.perf_counter()
        eval_result = evaluate_v2(train_result.model, v4prepared, config.threshold)
        inference_time = time.perf_counter() - t_infer0

        peak_rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss  # Linux: KB; cumulative for the whole process, not per-run

        test_metrics = eval_result.metrics_by_split.get("test", {})
        resource_summary = train_result.model.quantum_resource_summary()
        print(f"  test: pr_auc={test_metrics.get('pr_auc')} roc_auc={test_metrics.get('roc_auc')} "
              f"accuracy={test_metrics.get('accuracy')} f1={test_metrics.get('f1')}")
        print(f"  training_time_s={train_result.training_duration_seconds:.2f} inference_time_s={inference_time:.4f} "
              f"circuit_construction_time_s={circuit_construction_time:.4f} peak_cpu_rss_kb={peak_rss_kb}")

        run_dir = new_run_dir(config.experiment.output_dir, f"{args.tag}{encoder_tag}_{args.encoding}_seed{seed}")
        write_json(os.path.join(run_dir, "encoder_checkpoint.json"), {"checkpoint_dir": checkpoint_dir})
        write_json(os.path.join(run_dir, "quantum_resource_summary.json"), resource_summary)
        write_json(os.path.join(run_dir, "performance_metrics.json"), {
            "training_time_seconds": train_result.training_duration_seconds,
            "inference_time_seconds": inference_time,
            "circuit_construction_time_seconds": circuit_construction_time,
            "quantum_simulation_time_seconds_per_call_measured": costing["measured"]["circuit_execution_time_seconds_per_call"],
            "peak_cpu_rss_kb_cumulative_process": peak_rss_kb,
            "peak_gpu_memory": "not applicable -- CPU-only quantum simulation (default.qubit), per Phases 13-15's settled choice",
        })
        _save_run(run_dir, config, train_result.model, v4prepared, train_result, eval_result, seed, {
            "encoding_type": args.encoding, "in_dim": in_dim, "encoder_checkpoint": checkpoint_dir,
            "quantum": resource_summary, "n_qubits": n_qubits,
        })
        print(f"  saved -> {run_dir}")
        if test_metrics.get("pr_auc") is not None:
            pr_aucs.append(test_metrics["pr_auc"])

    if len(seeds) > 1 and pr_aucs:
        summary = {
            "encoding_type": args.encoding, "n_qubits": n_qubits, "seeds": seeds,
            "pr_auc": {"mean": float(np.mean(pr_aucs)), "std": float(np.std(pr_aucs)), "min": float(np.min(pr_aucs)), "max": float(np.max(pr_aucs))},
        }
        summary_path = os.path.join(config.experiment.output_dir, f"multiseed_summary_{args.tag}{encoder_tag}_{args.encoding}_seeds_{'-'.join(str(s) for s in seeds)}.json")
        write_json(summary_path, summary)
        print(f"\nMulti-seed summary -> {summary_path}")
        print(f"  {args.encoding} PR-AUC: {summary['pr_auc']}")


if __name__ == "__main__":
    main()
