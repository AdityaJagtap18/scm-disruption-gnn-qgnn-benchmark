"""2-layer heterogeneous Graph Convolutional Network (GCN) encoder --
same integration contract as `graphsage.py`'s `HeteroGraphSAGE`, so it is
a drop-in alternative encoder for the frozen-embedding / QGNN-v4 pipeline
(docs/phases/GAT_GCN_EXTENSION_PLAN.md).

    type-specific input projection
                |
    HeteroGCN layer 1 (symmetric degree-normalized aggregation)
                |
    HeteroGCN layer 2 (symmetric degree-normalized aggregation)
                |
        supplier embeddings
                |
              MLP
                |
             logit

**Why not `torch_geometric.nn.GCNConv` directly**: every relation in this
project's graph is bipartite -- source and destination are always
different node types (e.g. `supplier -> material`), confirmed by
`schema/edges.py::EDGE_ENDPOINTS` (no relation has src == dst). PyG's
`GCNConv` explicitly does not support a tuple/bipartite input (raises
`ValueError: 'GCNConv' received a tuple of node features as input while
this layer does not support bipartite message passing`), because its
symmetric renormalization trick (`D^-1/2 (A+I) D^-1/2`) assumes a single
square adjacency over one node set. `BipartiteGCNConv` below keeps GCN's
defining property -- symmetric degree-normalized aggregation, as opposed
to GraphSAGE's fixed mean/sum neighbor aggregation or GAT's learned
attention weights -- generalized to a bipartite relation: each edge
`(i -> j)` is weighted by `deg(i)^-1/2 * deg(j)^-1/2`, using each
endpoint's own degree within that relation. No self-loops are added
(the `A+I` term in the original formulation): a self-loop is only
meaningful when source and destination are the same node, which never
happens here -- the same reason `gat.py`'s `GATConv` instances are built
with `add_self_loops=False`.

`lin_root`: a learned `Linear(x_dst)` term added to the aggregated,
normalized neighbor message every layer -- the same role
`SAGEConv`'s `root_weight=True` default plays for `HeteroGraphSAGE`
(confirmed by reading its source: `out = out + self.lin_r(x_r)`).
Without it, a destination node's embedding is purely a function of its
neighbors, with no path to retain anything of its own previous-layer
representation -- unlike GraphSAGE. Added after the initial GAT/GCN
primary-split run (docs/phases/GAT_GCN_EXTENSION_PLAN.md) came in
meaningfully below GraphSAGE's reference and this asymmetry was the
first concrete, structural difference found between the two; `gat.py`'s
`GATConv(residual=True)` is the identical fix for GAT, built into PyG
there instead of needing a manual term.

No sigmoid inside the model (raw logits for `BCEWithLogitsLoss`), same as
`graphsage.py`.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import HeteroConv, MessagePassing
from torch_geometric.utils import degree


class BipartiteGCNConv(MessagePassing):
    """`GCNConv`'s symmetric degree normalization, generalized to a
    bipartite relation (see module docstring for why `GCNConv` itself
    cannot be used here). `aggr="add"`: the normalization already
    accounts for degree, so summing normalized messages is the intended
    reduction (mirrors `GCNConv`'s own internal `aggr="add"`)."""

    def __init__(self, in_dim: int, out_dim: int) -> None:
        super().__init__(aggr="add")
        self.lin = nn.Linear(in_dim, out_dim, bias=False)
        self.lin_root = nn.Linear(in_dim, out_dim, bias=False)
        self.bias = nn.Parameter(torch.zeros(out_dim))

    def forward(self, x: torch.Tensor | tuple[torch.Tensor, torch.Tensor], edge_index: torch.Tensor) -> torch.Tensor:
        x_src, x_dst = x if isinstance(x, tuple) else (x, x)
        x_src_transformed = self.lin(x_src)
        row, col = edge_index[0], edge_index[1]
        deg_src = degree(row, num_nodes=x_src.size(0), dtype=x_src.dtype).clamp(min=1)
        deg_dst = degree(col, num_nodes=x_dst.size(0), dtype=x_dst.dtype).clamp(min=1)
        norm = deg_src[row].pow(-0.5) * deg_dst[col].pow(-0.5)
        out = self.propagate(edge_index, x=x_src_transformed, norm=norm, size=(x_src.size(0), x_dst.size(0)))
        return out + self.lin_root(x_dst) + self.bias

    def message(self, x_j: torch.Tensor, norm: torch.Tensor) -> torch.Tensor:
        return norm.view(-1, 1) * x_j


class HeteroGCN(nn.Module):
    def __init__(
        self,
        in_dims: dict[str, int],
        edge_types: list[tuple[str, str, str]],
        hidden_dim: int = 128,
        num_layers: int = 2,
        dropout: float = 0.20,
        readout_node_type: str = "supplier",
    ) -> None:
        super().__init__()
        self.readout_node_type = readout_node_type
        self.input_proj = nn.ModuleDict({nt: nn.Linear(dim, hidden_dim) for nt, dim in in_dims.items()})

        self.convs = nn.ModuleList()
        for _ in range(num_layers):
            conv = HeteroConv(
                {rel: BipartiteGCNConv(hidden_dim, hidden_dim) for rel in edge_types},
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
    **_ignored,
) -> HeteroGCN:
    """`**_ignored` absorbs config fields this encoder doesn't use (e.g.
    `aggregation`, `num_heads`) so the shared dispatch in
    `model_registry.py` can call every encoder's `build_model` with the
    same keyword set."""
    return HeteroGCN(
        in_dims=in_dims, edge_types=edge_types, hidden_dim=hidden_dim, num_layers=num_layers,
        dropout=dropout, readout_node_type="supplier",
    )
