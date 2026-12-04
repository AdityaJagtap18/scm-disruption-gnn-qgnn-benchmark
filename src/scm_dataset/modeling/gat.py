"""2-layer heterogeneous Graph Attention Network (GAT) encoder -- same
integration contract as `graphsage.py`'s `HeteroGraphSAGE`, so it is a
drop-in alternative encoder for the frozen-embedding / QGNN-v4 pipeline
(docs/phases/GAT_GCN_EXTENSION_PLAN.md).

    type-specific input projection
                |
    HeteroGAT layer 1 (multi-head attention over neighbors)
                |
    HeteroGAT layer 2 (multi-head attention over neighbors)
                |
        supplier embeddings
                |
              MLP
                |
             logit

Unlike `HeteroGraphSAGE`, each relation's message passing is
`GATConv`, which learns a per-neighbor attention weight instead of a
fixed mean/sum aggregation -- the one architectural difference this
encoder is meant to isolate (RQ1 in the extension plan).

`add_self_loops=False` on every `GATConv`: PyG's default self-loop
insertion assumes source and destination are the same node set, which is
false for every cross-type relation here (e.g. `supplier -> material`);
leaving the default on would either error or silently add loops between
mismatched node indices. `HeteroGraphSAGE` has no analogous flag because
`SAGEConv` never adds self-loops itself. `concat=False` (average, not
concatenate, the per-head outputs) is used in every layer so the output
width stays `hidden_dim` across layers regardless of `num_heads` --
mirroring `HeteroGraphSAGE`'s constant `hidden_dim` through its stack --
rather than requiring `hidden_dim` to be evenly divisible by `num_heads`.

`residual=True` on every `GATConv`: without it, a destination node's
embedding is purely a function of its (attention-weighted) neighbors --
there is no path for it to retain anything of its OWN previous-layer
representation, unlike `SAGEConv`, whose `root_weight=True` default adds
a learned `Linear(x_dst)` term on top of the aggregated neighbor message
every layer (confirmed by reading `SAGEConv.forward`'s source: `out =
out + self.lin_r(x_r)`). `GATConv(residual=True)` adds the equivalent --
PyG internally builds its own `Linear(x_dst)` term and adds it to the
attention output. Added after the initial GAT/GCN primary-split run
(docs/phases/GAT_GCN_EXTENSION_PLAN.md) came in meaningfully below
GraphSAGE's reference and this asymmetry was the first concrete,
structural (not hyperparameter) difference found between the two.

No sigmoid inside the model (raw logits for `BCEWithLogitsLoss`), same as
`graphsage.py`.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GATConv, HeteroConv


class HeteroGAT(nn.Module):
    def __init__(
        self,
        in_dims: dict[str, int],
        edge_types: list[tuple[str, str, str]],
        hidden_dim: int = 128,
        num_layers: int = 2,
        dropout: float = 0.20,
        num_heads: int = 4,
        readout_node_type: str = "supplier",
    ) -> None:
        super().__init__()
        self.readout_node_type = readout_node_type
        self.num_heads = num_heads
        self.input_proj = nn.ModuleDict({nt: nn.Linear(dim, hidden_dim) for nt, dim in in_dims.items()})

        self.convs = nn.ModuleList()
        for _ in range(num_layers):
            conv = HeteroConv(
                {
                    rel: GATConv(
                        hidden_dim, hidden_dim, heads=num_heads, concat=False,
                        dropout=dropout, add_self_loops=False, residual=True,
                    )
                    for rel in edge_types
                },
                aggr="mean",  # how a node type combines messages arriving via *different* relations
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
        `on_layer` is and why it exists (additive, optional, no behavior
        change when omitted)."""
        h_dict = {nt: self.input_proj[nt](x) for nt, x in x_dict.items()}
        if on_layer is not None:
            on_layer(0, h_dict)
        for i, conv in enumerate(self.convs, start=1):
            h_dict = conv(h_dict, edge_index_dict)
            h_dict = {nt: self.dropout(F.relu(h)) for nt, h in h_dict.items()}
            if on_layer is not None:
                on_layer(i, h_dict)
        return h_dict

    def forward(self, x_dict: dict[str, torch.Tensor], edge_index_dict: dict[tuple[str, str, str], torch.Tensor]) -> torch.Tensor:
        """Returns raw supplier logits, shape [num_suppliers]."""
        h_dict = self.encode(x_dict, edge_index_dict)
        logits = self.classifier(h_dict[self.readout_node_type]).squeeze(-1)
        return logits


def build_model(
    in_dims: dict[str, int],
    edge_types: list[tuple[str, str, str]],
    hidden_dim: int = 128,
    num_layers: int = 2,
    dropout: float = 0.20,
    num_heads: int = 4,
    **_ignored,
) -> HeteroGAT:
    """`**_ignored` absorbs config fields the GAT encoder doesn't use
    (e.g. `aggregation`, which only applies to GraphSAGE's SAGEConv) so
    the shared dispatch in `model_registry.py` can call every encoder's
    `build_model` with the same keyword set."""
    return HeteroGAT(
        in_dims=in_dims, edge_types=edge_types, hidden_dim=hidden_dim, num_layers=num_layers,
        dropout=dropout, num_heads=num_heads, readout_node_type="supplier",
    )
