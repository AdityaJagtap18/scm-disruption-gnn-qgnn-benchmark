"""Real per-supplier disruption-risk prediction for a completed GNN
training run (GAT/GraphSAGE/GCN) -- wraps the project's own, already-
tested `evaluate.generate_predictions`/`evaluate.build_risk_ranking`
(the exact functions `scripts/evaluate_graphsage.py` uses to produce
`supplier_risk_ranking.csv` for the real offline evaluation report)
against the SAME checkpoint-reconstruction recipe `explain_adapter.py`
uses -- so this reuses an identical, already-tested inference path
rather than a new parallel one.

Scope, stated plainly (per the project's own roadmap docs, which track
this as a deliberately-deferred capability, not an oversight): this
reports the model's REAL prediction on this dataset's own existing
held-out TEST-split examples (the most recent test-split prediction
time, per `build_risk_ranking`'s own docstring) -- not inference on
brand-new, as-yet-unlabeled live data. Serving genuinely new/unlabeled
snapshots would need a label-free prediction-example builder that does
not exist yet (`pipeline.prepare` requires `labels/supplier_labels.csv`
to enumerate valid examples) -- a real, larger follow-up, not attempted
here. What IS returned is the literal, real sigmoid output of the
trained model's forward pass on this dataset's real graph snapshot,
thresholded using the real validation-split-selected operating
threshold -- never fabricated, never estimated.
"""
from __future__ import annotations

import json
import os

import torch

from scm_dataset.modeling.config import (
    GraphSAGEConfig, DatasetConfig, PredictionConfig, FeaturesConfig,
    SplitConfig, ModelConfig, TrainingConfig, ThresholdConfig, ExperimentConfig,
)
from scm_dataset.modeling.evaluate import build_risk_ranking, build_supplier_context, generate_predictions
from scm_dataset.modeling.metrics import select_threshold
from scm_dataset.modeling.model_registry import build_model
from scm_dataset.modeling.pipeline import prepare

BENCHMARK_ROOT = os.environ.get("SCM_BENCHMARK_ROOT", os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "benchmark"))


class PredictionAdapterError(Exception):
    pass


def _load_architecture_meta(model_dir: str) -> dict:
    path = os.path.join(model_dir, "architecture.json")
    if not os.path.isfile(path):
        raise PredictionAdapterError(
            f"No architecture.json found at {path} -- was this model trained before real inference serving was added?"
        )
    with open(path) as f:
        return json.load(f)


def predict_supplier_risk(dataset_id: str, architecture: str, seed: int, hyperparameters: dict, checkpoint_dir: str) -> dict:
    """Real, full-dataset supplier risk ranking from a completed model's
    real checkpoint -- the exact recipe `explain_adapter.explain_supplier`
    uses to reconstruct the inference-time graph and reload weights,
    reused here verbatim, then fed through `evaluate.generate_predictions`/
    `build_risk_ranking` (unmodified production evaluation code) instead
    of a one-off reimplementation."""
    arch_meta = _load_architecture_meta(checkpoint_dir)

    config = GraphSAGEConfig(
        dataset=DatasetConfig(benchmark_path=BENCHMARK_ROOT, dataset_id=dataset_id),
        prediction=PredictionConfig(),
        features=FeaturesConfig(),
        split=SplitConfig(),
        model=ModelConfig(
            name=architecture, hidden_dim=arch_meta["hidden_dim"], num_layers=arch_meta["num_layers"],
            dropout=arch_meta["dropout"], aggregation=arch_meta["aggregation"], num_heads=arch_meta["num_heads"],
        ),
        training=TrainingConfig(epochs=hyperparameters.get("epochs", 1)),
        threshold=ThresholdConfig(),
        experiment=ExperimentConfig(),
        seed=seed,
    )

    prepared = prepare(config)

    in_dims = {nt.value: dim for nt, dim in prepared.snapshot_builder.feature_dims().items()}
    edge_types = list(prepared.snapshot_builder.topology.edge_index_dict.keys())
    model = build_model(
        architecture, in_dims=in_dims, edge_types=edge_types, hidden_dim=arch_meta["hidden_dim"],
        num_layers=arch_meta["num_layers"], dropout=arch_meta["dropout"], aggregation=arch_meta["aggregation"],
        num_heads=arch_meta["num_heads"],
    )
    checkpoint_path = os.path.join(checkpoint_dir, "model_state_dict.pt")
    if not os.path.isfile(checkpoint_path):
        raise PredictionAdapterError(f"No checkpoint found at {checkpoint_path}")
    model.load_state_dict(torch.load(checkpoint_path, map_location="cpu"))
    model.eval()

    predictions = generate_predictions(model, prepared)
    val = predictions[predictions["split"] == "validation"]
    threshold = select_threshold(
        val["actual_disruption"].values, val["risk_probability"].values,
        policy=config.threshold.policy, value=config.threshold.value, target_value=config.threshold.target_value,
    )
    supplier_context = build_supplier_context(prepared)
    ranking = build_risk_ranking(predictions, threshold, supplier_context)

    if ranking.empty:
        raise PredictionAdapterError(f"No prediction examples exist for dataset '{dataset_id}' — nothing to rank.")

    return {
        "dataset_id": dataset_id,
        "architecture": architecture,
        "ranking_time": int(ranking["time"].iloc[0]),
        "threshold": float(threshold),
        "suppliers": ranking.drop(columns=["time"]).to_dict("records"),
    }
