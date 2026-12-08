"""Tests for modeling/gcn.py -- mirrors tests/test_graphsage.py's 6 tests
against HeteroGCN's own build_model (docs/phases/GAT_GCN_EXTENSION_PLAN.md
Phase 9), plus a GCN-specific test for the bipartite symmetric
normalization `BipartiteGCNConv` implements (see gcn.py's docstring for
why plain GCNConv cannot be used on this project's graph)."""

from __future__ import annotations

import torch

from scm_dataset.modeling.gcn import BipartiteGCNConv, build_model
from scm_dataset.schema.nodes import NodeType


def _build_model_for(prepared, **overrides):
    in_dims = {nt.value: dim for nt, dim in prepared.snapshot_builder.feature_dims().items()}
    edge_types = list(prepared.snapshot_builder.topology.edge_index_dict.keys())
    kwargs = dict(hidden_dim=16, num_layers=2, dropout=0.2)
    kwargs.update(overrides)
    return build_model(in_dims=in_dims, edge_types=edge_types, **kwargs)


def test_forward_returns_one_logit_per_supplier(tiny_prepared_data):
    model = _build_model_for(tiny_prepared_data)
    t = int(tiny_prepared_data.examples["time"].min())
    data = tiny_prepared_data.snapshot_builder.build(t)
    model.eval()
    with torch.no_grad():
        logits = model(data.x_dict, data.edge_index_dict)
    n_suppliers = tiny_prepared_data.snapshot_builder.topology.num_nodes[NodeType.SUPPLIER]
    assert logits.shape == (n_suppliers,)
    assert logits.dtype == torch.float32


def test_model_never_applies_sigmoid_internally(tiny_prepared_data):
    model = _build_model_for(tiny_prepared_data)
    assert not any(isinstance(m, torch.nn.Sigmoid) for m in model.modules())

    t = int(tiny_prepared_data.examples["time"].min())
    data = tiny_prepared_data.snapshot_builder.build(t)
    model.eval()
    with torch.no_grad():
        logits = model(data.x_dict, data.edge_index_dict)
        h_dict = model.encode(data.x_dict, data.edge_index_dict)
        expected = model.classifier(h_dict["supplier"]).squeeze(-1)
    assert torch.equal(logits, expected)


def test_dropout_zero_is_deterministic_in_eval_mode(tiny_prepared_data):
    model = _build_model_for(tiny_prepared_data, dropout=0.0)
    model.eval()
    t = int(tiny_prepared_data.examples["time"].min())
    data = tiny_prepared_data.snapshot_builder.build(t)
    with torch.no_grad():
        logits_a = model(data.x_dict, data.edge_index_dict)
        logits_b = model(data.x_dict, data.edge_index_dict)
    assert torch.allclose(logits_a, logits_b)


def test_hidden_dim_is_honored_in_encoder_output(tiny_prepared_data):
    model = _build_model_for(tiny_prepared_data, hidden_dim=32)
    t = int(tiny_prepared_data.examples["time"].min())
    data = tiny_prepared_data.snapshot_builder.build(t)
    model.eval()
    with torch.no_grad():
        h_dict = model.encode(data.x_dict, data.edge_index_dict)
    for node_type, h in h_dict.items():
        assert h.shape[1] == 32


def test_num_layers_controls_number_of_conv_modules(tiny_prepared_data):
    model = _build_model_for(tiny_prepared_data, num_layers=3)
    assert len(model.convs) == 3


def test_forward_handles_isolated_node_type_without_crashing(tiny_prepared_data):
    # A node type with an edge relation that happens to have zero edges in
    # a given (tiny) graph must not crash HeteroConv/BipartiteGCNConv.
    model = _build_model_for(tiny_prepared_data)
    t = int(tiny_prepared_data.examples["time"].min())
    data = tiny_prepared_data.snapshot_builder.build(t)
    model.train()
    logits = model(data.x_dict, data.edge_index_dict)
    loss = logits.sum()
    loss.backward()
    assert any(p.grad is not None for p in model.parameters())


def test_bipartite_conv_matches_hand_computed_symmetric_normalization():
    # 2 source nodes, 3 destination nodes; node 0 has degree 2 (edges to
    # both 0 and 1), node 1 has degree 1 (edge to 2 only) -- an
    # asymmetric bipartite degree distribution, the case plain GCNConv
    # cannot handle (see gcn.py's module docstring).
    torch.manual_seed(0)
    conv = BipartiteGCNConv(4, 4)
    x_src = torch.randn(2, 4)
    x_dst = torch.randn(3, 4)
    edge_index = torch.tensor([[0, 0, 1], [0, 1, 2]])  # src -> dst
    out = conv((x_src, x_dst), edge_index)
    assert out.shape == (3, 4)

    with torch.no_grad():
        transformed = conv.lin(x_src)
        root = conv.lin_root(x_dst)
    deg_src = torch.tensor([2.0, 1.0])  # node 0 appears twice, node 1 once
    deg_dst = torch.tensor([1.0, 1.0, 1.0])  # every dst node receives exactly one edge here
    expected = torch.zeros(3, 4)
    for row, col in [(0, 0), (0, 1), (1, 2)]:
        norm = deg_src[row] ** -0.5 * deg_dst[col] ** -0.5
        expected[col] += norm * transformed[row]
    expected += root + conv.bias
    assert torch.allclose(out, expected, atol=1e-5)


def test_bipartite_conv_handles_zero_degree_node_without_nan():
    # A destination node with zero incoming edges must get norm=0, not
    # NaN/inf from a 1/sqrt(0) -- this is `clamp(min=1)` in
    # BipartiteGCNConv.forward, same defensive pattern isolated nodes
    # need everywhere else in this encoder.
    conv = BipartiteGCNConv(4, 4)
    x_src = torch.randn(2, 4)
    x_dst = torch.randn(3, 4)
    edge_index = torch.tensor([[0], [0]])  # only dst node 0 receives anything; nodes 1,2 are isolated
    out = conv((x_src, x_dst), edge_index)
    assert torch.isfinite(out).all()
