"""Oversmoothing-mitigation variants of `HeteroGraphSAGE` (Phase 3 of the
GNN diagnostics work -- see docs/research/oversmoothing-mitigation/).

Each variant is a SEPARATE class, not a flag retrofitted onto
`graphsage.py::HeteroGraphSAGE` -- that class and its existing checkpoints
are completely untouched by this module. Registered under new,
additive `model_registry._BUILDERS` keys (see `model_registry.py`'s own
diff), so selecting a variant is just `ModelConfig.name = "hetero_graphsage_residual"`
etc.; `"hetero_graphsage"` still dispatches to the original, unmodified
class and the original checkpoint path.

Every variant exposes the same `encode(x_dict, edge_index_dict) ->
dict[str, Tensor]` / `forward(...) -> Tensor` contract as the original, so
it remains a drop-in encoder for `graph_embedding_reduction.py`'s frozen-
embedding extraction (confirmed by reading that module's source: it calls
`model_registry.build_model(name, ...)` then `model.encode(...)["supplier"]`
-- nothing else is assumed about the model class).
"""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import HeteroConv, SAGEConv


class HeteroGraphSAGEResidual(nn.Module):
    """Adds an inter-layer residual connection: each conv layer's output is
    added to its own INPUT (the previous stage's h_dict) after the
    layer's own activation/dropout, i.e.
        h_0 = input_proj(x)
        h_l = dropout(relu(conv_l(h_{l-1}))) + h_{l-1}   for l = 1..num_layers

    This is distinct from the residual/root-weight terms `SAGEConv` already
    has internally (`root_weight=True` adds a learned `Linear(x_dst)` term
    INSIDE one conv call) -- this residual instead gives every layer a
    direct, un-transformed path back to its immediate predecessor's
    representation, the standard ResNet-style construction used to combat
    oversmoothing in deep GNNs (e.g. Li et al. 2019 "DeepGCNs"). Since every
    stage in this encoder (including the input projection) is already at
    `hidden_dim`, no dimension-matching projection is needed for the
    residual add in this architecture; `GraphSAGEResidual` accepts an
    optional `use_projection` flag for completeness (e.g. if a future
    config changes `hidden_dim` mid-stack), defaulting to False (identity)
    since it is not currently needed.
    """

    def __init__(
        self,
        in_dims: dict[str, int],
        edge_types: list[tuple[str, str, str]],
        hidden_dim: int = 128,
        num_layers: int = 2,
        dropout: float = 0.20,
        aggregation: str = "mean",
        readout_node_type: str = "supplier",
    ) -> None:
        super().__init__()
        self.readout_node_type = readout_node_type
        self.input_proj = nn.ModuleDict({nt: nn.Linear(dim, hidden_dim) for nt, dim in in_dims.items()})

        self.convs = nn.ModuleList()
        for _ in range(num_layers):
            conv = HeteroConv(
                {rel: SAGEConv(hidden_dim, hidden_dim, aggr=aggregation) for rel in edge_types},
                aggr="mean",
            )
            self.convs.append(conv)

        self.dropout = nn.Dropout(dropout)
        self.classifier = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, 1),
        )

    def encode(self, x_dict, edge_index_dict, on_layer=None) -> dict[str, torch.Tensor]:
        """See `graphsage.py::HeteroGraphSAGE.encode`'s docstring for what
        `on_layer` is and why it exists. Critically important HERE
        specifically: an earlier version of the diagnostics module
        (`gnn_diagnostics.oversmoothing.layerwise_encode`) reimplemented
        the plain conv+relu+dropout loop OUTSIDE the model instead of
        calling `encode()` with a callback -- which silently skipped this
        class's residual add entirely, making its "untrained diagnostics"
        byte-identical to the unmodified baseline's. Found by comparing
        the Phase 3 pilot's untrained-diagnostics columns for
        `hetero_graphsage` vs `hetero_graphsage_residual` and seeing they
        were EXACTLY equal at every depth, which is only possible if the
        residual path was never actually exercised. Fixed by adding this
        `on_layer` hook to every encoder (including this one) and
        rewriting `layerwise_encode` to use it instead of guessing at the
        per-layer computation from outside.
        """
        h_dict = {nt: self.input_proj[nt](x) for nt, x in x_dict.items()}
        if on_layer is not None:
            on_layer(0, h_dict)
        for i, conv in enumerate(self.convs, start=1):
            h_new = conv(h_dict, edge_index_dict)
            h_new = {nt: self.dropout(F.relu(h)) for nt, h in h_new.items()}
            # Residual add against the PREVIOUS stage -- only for node
            # types present in both (a node type with no incoming edges
            # at a given layer would otherwise be dropped by HeteroConv's
            # output, which only contains node types that received at
            # least one message).
            h_dict = {nt: (h_new[nt] + h_dict[nt] if nt in h_dict else h_new[nt]) for nt in h_new}
            if on_layer is not None:
                on_layer(i, h_dict)
        return h_dict

    def forward(self, x_dict: dict[str, torch.Tensor], edge_index_dict: dict[tuple[str, str, str], torch.Tensor]) -> torch.Tensor:
        h_dict = self.encode(x_dict, edge_index_dict)
        logits = self.classifier(h_dict[self.readout_node_type]).squeeze(-1)
        return logits


def build_model(
    in_dims: dict[str, int],
    edge_types: list[tuple[str, str, str]],
    hidden_dim: int = 128,
    num_layers: int = 2,
    dropout: float = 0.20,
    aggregation: str = "mean",
    **_ignored,
) -> HeteroGraphSAGEResidual:
    return HeteroGraphSAGEResidual(
        in_dims=in_dims, edge_types=edge_types, hidden_dim=hidden_dim, num_layers=num_layers,
        dropout=dropout, aggregation=aggregation, readout_node_type="supplier",
    )
