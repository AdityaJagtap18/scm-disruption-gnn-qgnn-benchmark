"""Thin adapter around the existing `scm_dataset.modeling` training pipeline
(src/scm_dataset/modeling/{config,pipeline,train,evaluate,model_registry}.py).
Like dataset_adapter.py, this does not reimplement any training/evaluation
logic — it only orchestrates the real functions, with a config built
in-memory from the request (rather than requiring a YAML file on disk,
since the backend submits architecture/hyperparameters as JSON).

Real pipeline wired here (confirmed by reading the source, not assumed):
    config.GraphSAGEConfig (built in-memory)
    -> pipeline.prepare(config)            [loads an EXISTING benchmark from
                                             disk — see IMPORTANT note below]
    -> train.train_graphsage(prepared, seed)
    -> evaluate.evaluate_experiment(model, prepared, threshold_cfg)
    -> torch.save(model.state_dict()) + FeaturePreprocessor.save(...)

IMPORTANT, found while building this adapter (not assumed beforehand):
`pipeline.prepare()` loads a benchmark that must already exist under
`data/benchmark/<dataset_id>/` (graph/operations/labels/events/splits/
metadata, as built by `scripts/build_benchmark.py`). This is a DIFFERENT,
richer artifact than what `dataset_adapter.generate_dataset` currently
produces (which writes raw graph/operations/events/labels only, no splits/
feature_audit/metadata). There is currently no adapter wrapping
`build_benchmark.py` — see docs/implementation/NEXT_STEPS.md. Until that
exists, this adapter can only train against one of the benchmark dataset
IDs already present on disk (e.g. "scm_v1_black_swan_seed43"), not against
a freshly-generated dataset from P0-4. This is documented, not silently
papered over.
"""
from __future__ import annotations

import json
import os
import time
from typing import Callable, Optional

import torch

from scm_dataset.modeling.config import (
    GraphSAGEConfig, DatasetConfig, PredictionConfig, FeaturesConfig,
    SplitConfig, ModelConfig, TrainingConfig, ThresholdConfig, ExperimentConfig,
)
from scm_dataset.modeling.pipeline import prepare
from scm_dataset.modeling.train import train_graphsage
from scm_dataset.modeling.evaluate import evaluate_experiment

ProgressFn = Callable[[int, str], None]

ALLOWED_ARCHITECTURES = {"hetero_graphsage", "gat", "gcn"}
BENCHMARK_ROOT = os.environ.get("SCM_BENCHMARK_ROOT", os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "benchmark"))


def _available_dataset_ids() -> list[str]:
    if not os.path.isdir(BENCHMARK_ROOT):
        return []
    return sorted(
        name for name in os.listdir(BENCHMARK_ROOT)
        if os.path.isdir(os.path.join(BENCHMARK_ROOT, name)) and os.path.isdir(os.path.join(BENCHMARK_ROOT, name, "graph"))
    )


def build_config(
    dataset_id: str,
    architecture: str,
    seed: int,
    hidden_dim: int = 128,
    num_layers: int = 2,
    dropout: float = 0.20,
    aggregation: str = "mean",
    num_heads: int = 4,
    learning_rate: float = 0.001,
    epochs: int = 100,
    early_stopping_patience: int = 10,
) -> GraphSAGEConfig:
    if architecture not in ALLOWED_ARCHITECTURES:
        raise ValueError(f"Unknown architecture '{architecture}'. Allowed: {sorted(ALLOWED_ARCHITECTURES)}")
    available = _available_dataset_ids()
    if dataset_id not in available:
        raise ValueError(f"Unknown or unbuilt dataset_id '{dataset_id}'. Available benchmark datasets: {available}")

    return GraphSAGEConfig(
        dataset=DatasetConfig(benchmark_path=BENCHMARK_ROOT, dataset_id=dataset_id),
        prediction=PredictionConfig(),
        features=FeaturesConfig(),
        split=SplitConfig(),
        model=ModelConfig(name=architecture, hidden_dim=hidden_dim, num_layers=num_layers, dropout=dropout,
                           aggregation=aggregation, num_heads=num_heads),
        training=TrainingConfig(epochs=epochs, learning_rate=learning_rate, early_stopping_patience=early_stopping_patience),
        threshold=ThresholdConfig(),
        experiment=ExperimentConfig(),
        seed=seed,
    )


def train_gnn(
    dataset_id: str,
    architecture: str,
    seed: int,
    output_dir: str,
    hyperparameters: Optional[dict] = None,
    on_progress: Optional[ProgressFn] = None,
) -> dict:
    """Runs the real prepare -> train -> evaluate pipeline and saves a
    checkpoint + preprocessing artifacts + metrics to `output_dir`. Returns
    summary metadata for the caller to persist as the job's result and a
    `models` row's metadata.
    """
    hyperparameters = hyperparameters or {}

    def report(pct: int, message: str) -> None:
        if on_progress:
            on_progress(pct, message)

    report(5, "Building configuration")
    config = build_config(dataset_id=dataset_id, architecture=architecture, seed=seed, **hyperparameters)

    report(15, f"Loading benchmark '{dataset_id}' and preparing features/splits")
    prepared = prepare(config)

    report(30, f"Training {architecture} (up to {config.training.epochs} epochs, early stopping patience {config.training.early_stopping_patience})")
    start = time.time()
    train_result = train_graphsage(prepared, seed=seed, verbose=False)
    training_duration_s = time.time() - start

    report(75, "Evaluating on validation/test splits")
    evaluation = evaluate_experiment(train_result.model, prepared, config.threshold)

    report(90, "Saving checkpoint and preprocessing artifacts")
    os.makedirs(output_dir, exist_ok=True)
    checkpoint_path = os.path.join(output_dir, "model_state_dict.pt")
    torch.save(train_result.model.state_dict(), checkpoint_path)
    prepared.preprocessor.save(os.path.join(output_dir, "preprocessing"))

    architecture_meta = {
        "name": architecture,
        "in_dims": {nt.value: dim for nt, dim in prepared.snapshot_builder.feature_dims().items()},
        "edge_types": [list(et) for et in prepared.snapshot_builder.topology.edge_index_dict.keys()],
        "hidden_dim": config.model.hidden_dim,
        "num_layers": config.model.num_layers,
        "dropout": config.model.dropout,
        "aggregation": config.model.aggregation,
        "num_heads": config.model.num_heads,
    }
    with open(os.path.join(output_dir, "architecture.json"), "w") as f:
        json.dump(architecture_meta, f, indent=2)

    report(100, "Training complete")

    test_metrics = evaluation.metrics_by_split.get("test", {})
    val_metrics = evaluation.metrics_by_split.get("validation", {})
    return {
        "dataset_id": dataset_id,
        "architecture": architecture,
        "seed": seed,
        "output_dir": output_dir,
        "checkpoint_path": checkpoint_path,
        "best_epoch": train_result.best_epoch,
        "best_val_pr_auc": train_result.best_val_pr_auc,
        "stopped_early": train_result.stopped_early,
        "training_duration_seconds": training_duration_s,
        "threshold": evaluation.threshold,
        "validation_metrics": val_metrics,
        "test_metrics": test_metrics,
    }
