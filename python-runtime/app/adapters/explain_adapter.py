"""Real per-supplier explainability for a completed GNN training run, via
PyG's built-in `GNNExplainer` (torch_geometric.explain) -- not SHAP: SHAP
assumes independent tabular features and has no notion of graph structure/
message passing, so it is the wrong tool for a GNN. GNNExplainer is
model-agnostic (works on any differentiable forward pass, no changes to
the trained model needed) and is already available in the installed PyG
version (2.8) -- no new dependency.

Reconstructs the exact inference-time graph the same way
`gnn_training_adapter.train_gnn` builds the training-time one (same
`build_config`/`prepare` call against the same benchmark + preprocessor),
then reloads the saved checkpoint instead of training a new one.

Minimal first slice, deliberately: returns per-INPUT-FEATURE importance
for the explained supplier only (real, verified against the hetero model
below). Two things NOT included here, both real gaps, not papered over:

- Edge/neighbor importance (`edge_mask_type`): GNNExplainer's hetero
  gradient collection fails for relation types that never reach the
  "supplier" node type within this model's receptive field (e.g.
  `('procurement', 'procurement_plant', 'plant')` for a 2-layer model).
- `num_layers=1` models: for the same receptive-field reason, a node type
  more than 1 hop from "supplier" (e.g. "plant", "product") never gets a
  gradient for ITS OWN feature mask either, so `node_mask_type` fails the
  same way -- confirmed against a real 1-layer model while testing this
  adapter, not assumed. Every model actually trained through this app
  today uses the `num_layers=2` default, where this hasn't been observed;
  explaining a genuinely `num_layers=1` model raises `ExplainAdapterError`
  instead of a confusing PyG internal error. Properly supporting either
  gap needs restricting the explained subgraph to each node type's real
  receptive field first, which is a real follow-up, not a quick fix.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass

import torch
from torch_geometric.explain import Explainer, GNNExplainer

from scm_dataset.modeling.config import (
    GraphSAGEConfig, DatasetConfig, PredictionConfig, FeaturesConfig,
    SplitConfig, ModelConfig, TrainingConfig, ThresholdConfig, ExperimentConfig,
)
from scm_dataset.modeling.model_registry import build_model
from scm_dataset.modeling.pipeline import prepare
from scm_dataset.schema.nodes import NodeType

BENCHMARK_ROOT = os.environ.get("SCM_BENCHMARK_ROOT", os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "benchmark"))

READOUT_NODE_TYPE = "supplier"
TOP_K_FEATURES = 15
EXPLAINER_EPOCHS = 100


class ExplainAdapterError(Exception):
    pass


@dataclass
class SupplierExplanation:
    supplier_id: str
    time: int
    predicted_probability: float
    actual_label: int | None
    top_features: list[dict]  # [{"feature": str, "importance": float}], sorted desc


class _ForwardOnly(torch.nn.Module):
    """GNNExplainer calls `model(x_dict, edge_index_dict, **extra_kwargs)`
    with whatever extra kwargs the Explainer's `index`/`target` machinery
    adds; the trained models' own `forward` only accepts the two dict
    positional args, so this strips anything else rather than requiring
    every encoder's forward() to accept (and ignore) **kwargs."""

    def __init__(self, inner: torch.nn.Module) -> None:
        super().__init__()
        self.inner = inner

    def forward(self, x_dict, edge_index_dict, **_ignored):
        return self.inner(x_dict, edge_index_dict)


def _load_architecture_meta(model_dir: str) -> dict:
    path = os.path.join(model_dir, "architecture.json")
    if not os.path.isfile(path):
        raise ExplainAdapterError(f"No architecture.json found at {path} -- was this model trained before explainability was added?")
    with open(path) as f:
        return json.load(f)


def explain_supplier(
    dataset_id: str,
    architecture: str,
    seed: int,
    hyperparameters: dict,
    checkpoint_dir: str,
    supplier_id: str,
) -> SupplierExplanation:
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

    supplier_order = prepared.snapshot_builder.supplier_id_order()
    if supplier_id not in supplier_order:
        raise ExplainAdapterError(f"Unknown supplier_id '{supplier_id}' for dataset '{dataset_id}'. Known suppliers: {supplier_order[:5]}...")
    node_idx = supplier_order.index(supplier_id)

    examples = prepared.examples
    test_ex = examples[examples["split"] == "test"]
    supplier_test_times = sorted(test_ex[test_ex["supplier_id"] == supplier_id]["time"].unique())
    if not supplier_test_times:
        raise ExplainAdapterError(f"No test-split prediction example exists for supplier '{supplier_id}' in dataset '{dataset_id}'.")
    t = int(supplier_test_times[-1])

    in_dims = {nt.value: dim for nt, dim in prepared.snapshot_builder.feature_dims().items()}
    edge_types = list(prepared.snapshot_builder.topology.edge_index_dict.keys())
    model = build_model(
        architecture, in_dims=in_dims, edge_types=edge_types, hidden_dim=arch_meta["hidden_dim"],
        num_layers=arch_meta["num_layers"], dropout=arch_meta["dropout"], aggregation=arch_meta["aggregation"],
        num_heads=arch_meta["num_heads"],
    )
    checkpoint_path = os.path.join(checkpoint_dir, "model_state_dict.pt")
    model.load_state_dict(torch.load(checkpoint_path, map_location="cpu"))
    model.eval()

    data = prepared.snapshot_builder.build(t)

    with torch.no_grad():
        logits = model(data.x_dict, data.edge_index_dict)
        predicted_probability = float(torch.sigmoid(logits[node_idx]))

    actual_row = test_ex[(test_ex["supplier_id"] == supplier_id) & (test_ex["time"] == t)]
    actual_label = int(actual_row["target"].iloc[0]) if len(actual_row) else None

    explainer = Explainer(
        model=_ForwardOnly(model),
        algorithm=GNNExplainer(epochs=EXPLAINER_EPOCHS),
        explanation_type="model",
        node_mask_type="attributes",
        edge_mask_type=None,  # see module docstring
        model_config=dict(mode="binary_classification", task_level="node", return_type="raw"),
    )
    try:
        explanation = explainer(x=data.x_dict, edge_index=data.edge_index_dict, index=node_idx)
    except ValueError as e:
        if "Could not compute gradients" in str(e):
            raise ExplainAdapterError(
                f"This model (num_layers={arch_meta['num_layers']}) has at least one node type outside "
                f"supplier's receptive field, which GNNExplainer's hetero path can't mask (see "
                f"explain_adapter.py's module docstring). Not supported yet for num_layers=1 models."
            ) from e
        raise

    feature_names = prepared.preprocessor.feature_names(NodeType.SUPPLIER)
    importances = explanation.node_mask_dict["supplier"][node_idx].tolist()
    ranked = sorted(zip(feature_names, importances), key=lambda pair: pair[1], reverse=True)
    top_features = [{"feature": name, "importance": value} for name, value in ranked[:TOP_K_FEATURES]]

    return SupplierExplanation(
        supplier_id=supplier_id,
        time=t,
        predicted_probability=predicted_probability,
        actual_label=actual_label,
        top_features=top_features,
    )
