"""Encoder dispatch by `config.model.name` (docs/phases/GAT_GCN_EXTENSION_PLAN.md
Phase 3). Before this module, `config.model.name` was parsed into
`ModelConfig.name` but never read anywhere -- `train.py` and
`graph_embedding_reduction.py` both imported `graphsage.build_model`
directly. This is the minimal dispatch needed to add GAT/GCN without
hardcoding a second (or third) copy of that import at every call site.

Every encoder's `build_model` is called with the SAME keyword set
(`in_dims, edge_types, hidden_dim, num_layers, dropout, aggregation,
num_heads`); each module's own `build_model` accepts `**_ignored` for the
keywords it doesn't use (see `gat.py`/`gcn.py`) rather than this registry
filtering per-encoder, so adding a new encoder never requires touching
this file's call sites, only the `_BUILDERS` mapping below.
"""

from __future__ import annotations

from typing import Callable

from . import gat, gcn, graphsage, graphsage_variants

_BUILDERS: dict[str, Callable] = {
    "hetero_graphsage": graphsage.build_model,
    "gat": gat.build_model,
    "gcn": gcn.build_model,
    # Phase 3 oversmoothing-mitigation variants (docs/research/oversmoothing-mitigation/).
    # Additive only -- the three keys above are untouched and still
    # dispatch to the original, unmodified classes and checkpoints.
    "hetero_graphsage_residual": graphsage_variants.build_model,
}


def build_model(name: str, **kwargs):
    try:
        builder = _BUILDERS[name]
    except KeyError:
        raise ValueError(f"unknown model.name {name!r} -- expected one of {sorted(_BUILDERS)}") from None
    return builder(**kwargs)
