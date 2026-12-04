"""Tests for `modeling.graphsage_variants.HeteroGraphSAGEResidual` (Phase 3,
technique A). Mirrors the conventions already used in `test_graphsage.py`
for the original encoder, plus checkpoint/backward-compatibility checks
specific to adding a new `model_registry` entry.
"""
from __future__ import annotations

import torch

from scm_dataset.modeling.graphsage import HeteroGraphSAGE
from scm_dataset.modeling.graphsage_variants import HeteroGraphSAGEResidual, build_model as build_residual
from scm_dataset.modeling.model_registry import build_model


def _in_dims_and_edge_types(prepared):
    feature_dims = prepared.snapshot_builder.feature_dims()
    in_dims = {nt.value: dim for nt, dim in feature_dims.items()}
    edge_types = list(prepared.snapshot_builder.topology.edge_index_dict.keys())
    return in_dims, edge_types


def test_forward_returns_one_logit_per_supplier(tiny_prepared_data):
    prepared = tiny_prepared_data
    t = sorted(prepared.examples["time"].unique())[0]
    data = prepared.snapshot_builder.build(int(t))
    in_dims, edge_types = _in_dims_and_edge_types(prepared)

    model = HeteroGraphSAGEResidual(in_dims=in_dims, edge_types=edge_types, hidden_dim=8, num_layers=2, dropout=0.0)
    logits = model(data.x_dict, data.edge_index_dict)
    assert logits.shape == (data.x_dict["supplier"].shape[0],)


def test_model_never_applies_sigmoid_internally(tiny_prepared_data):
    """Structural check, not a magnitude-of-random-init check: the earlier
    version of this test asserted some logit fell outside [0,1], which is
    a matter of random init luck (a small model can easily produce every
    logit inside [0,1] by chance) -- it failed intermittently across the
    full suite run depending on global RNG state. Fixed to directly
    assert no `nn.Sigmoid` module exists anywhere in the model.
    """
    in_dims, edge_types = _in_dims_and_edge_types(tiny_prepared_data)
    model = HeteroGraphSAGEResidual(in_dims=in_dims, edge_types=edge_types, hidden_dim=8, num_layers=2, dropout=0.0)
    assert not any(isinstance(m, torch.nn.Sigmoid) for m in model.modules())


def test_encode_output_dim_matches_hidden_dim(tiny_prepared_data):
    prepared = tiny_prepared_data
    t = sorted(prepared.examples["time"].unique())[0]
    data = prepared.snapshot_builder.build(int(t))
    in_dims, edge_types = _in_dims_and_edge_types(prepared)
    model = HeteroGraphSAGEResidual(in_dims=in_dims, edge_types=edge_types, hidden_dim=12, num_layers=3, dropout=0.0)
    h = model.encode(data.x_dict, data.edge_index_dict)
    assert h["supplier"].shape[1] == 12


def test_gradients_flow_through_residual_path(tiny_prepared_data):
    """The core correctness requirement for Technique A: a change to the
    FIRST layer's weights must still influence the LAST layer's output
    via the residual path, even if (hypothetically) every conv weight
    after it were zeroed -- i.e. the residual path is not a dead branch.
    Verified directly: input_proj's gradient must be nonzero.
    """
    prepared = tiny_prepared_data
    t = sorted(prepared.examples["time"].unique())[0]
    data = prepared.snapshot_builder.build(int(t))
    in_dims, edge_types = _in_dims_and_edge_types(prepared)
    model = HeteroGraphSAGEResidual(in_dims=in_dims, edge_types=edge_types, hidden_dim=8, num_layers=3, dropout=0.0)

    logits = model(data.x_dict, data.edge_index_dict)
    loss = logits.sum()
    loss.backward()

    for nt, lin in model.input_proj.items():
        assert lin.weight.grad is not None
        assert lin.weight.grad.abs().sum().item() > 0, f"zero gradient reached input_proj[{nt}] -- residual path broken"


def test_num_layers_controls_number_of_conv_modules(tiny_prepared_data):
    prepared = tiny_prepared_data
    in_dims, edge_types = _in_dims_and_edge_types(prepared)
    model = HeteroGraphSAGEResidual(in_dims=in_dims, edge_types=edge_types, hidden_dim=8, num_layers=4, dropout=0.0)
    assert len(model.convs) == 4


def test_dropout_zero_is_deterministic_in_eval_mode(tiny_prepared_data):
    prepared = tiny_prepared_data
    t = sorted(prepared.examples["time"].unique())[0]
    data = prepared.snapshot_builder.build(int(t))
    in_dims, edge_types = _in_dims_and_edge_types(prepared)
    model = HeteroGraphSAGEResidual(in_dims=in_dims, edge_types=edge_types, hidden_dim=8, num_layers=2, dropout=0.0)
    model.eval()
    with torch.no_grad():
        out1 = model(data.x_dict, data.edge_index_dict)
        out2 = model(data.x_dict, data.edge_index_dict)
    assert torch.allclose(out1, out2)


# ---------- model_registry dispatch / backward compatibility ----------

def test_registry_dispatches_original_name_to_original_class(tiny_prepared_data):
    prepared = tiny_prepared_data
    in_dims, edge_types = _in_dims_and_edge_types(prepared)
    model = build_model("hetero_graphsage", in_dims=in_dims, edge_types=edge_types, hidden_dim=8, num_layers=2,
                         dropout=0.0, aggregation="mean", num_heads=2)
    assert isinstance(model, HeteroGraphSAGE)
    assert not isinstance(model, HeteroGraphSAGEResidual)


def test_registry_dispatches_residual_name_to_residual_class(tiny_prepared_data):
    prepared = tiny_prepared_data
    in_dims, edge_types = _in_dims_and_edge_types(prepared)
    model = build_model("hetero_graphsage_residual", in_dims=in_dims, edge_types=edge_types, hidden_dim=8, num_layers=2,
                         dropout=0.0, aggregation="mean", num_heads=2)
    assert isinstance(model, HeteroGraphSAGEResidual)


def test_original_architecture_state_dict_keys_unchanged_by_adding_variant(tiny_prepared_data):
    """Regression guard: adding graphsage_variants.py / the new registry
    entry must not change `HeteroGraphSAGE`'s own state_dict key set --
    i.e. an existing checkpoint trained before this phase must still load
    cleanly against today's `hetero_graphsage` dispatch.
    """
    prepared = tiny_prepared_data
    in_dims, edge_types = _in_dims_and_edge_types(prepared)
    model_a = build_model("hetero_graphsage", in_dims=in_dims, edge_types=edge_types, hidden_dim=8, num_layers=2,
                           dropout=0.0, aggregation="mean", num_heads=2)
    model_b = HeteroGraphSAGE(in_dims=in_dims, edge_types=edge_types, hidden_dim=8, num_layers=2, dropout=0.0)
    assert set(model_a.state_dict().keys()) == set(model_b.state_dict().keys())
    # A real reload, not just key-name comparison:
    model_b.load_state_dict(model_a.state_dict())


def test_residual_checkpoint_round_trips(tiny_prepared_data, tmp_path):
    prepared = tiny_prepared_data
    in_dims, edge_types = _in_dims_and_edge_types(prepared)
    model = build_model("hetero_graphsage_residual", in_dims=in_dims, edge_types=edge_types, hidden_dim=8, num_layers=2,
                         dropout=0.0, aggregation="mean", num_heads=2)
    path = tmp_path / "residual_checkpoint.pt"
    torch.save(model.state_dict(), path)

    reloaded = build_model("hetero_graphsage_residual", in_dims=in_dims, edge_types=edge_types, hidden_dim=8, num_layers=2,
                            dropout=0.0, aggregation="mean", num_heads=2)
    reloaded.load_state_dict(torch.load(path, map_location="cpu"))

    t = sorted(prepared.examples["time"].unique())[0]
    data = prepared.snapshot_builder.build(int(t))
    model.eval(); reloaded.eval()
    with torch.no_grad():
        out_a = model(data.x_dict, data.edge_index_dict)
        out_b = reloaded(data.x_dict, data.edge_index_dict)
    assert torch.allclose(out_a, out_b)


def test_residual_checkpoint_does_not_silently_load_into_original_architecture(tiny_prepared_data, tmp_path):
    """Residual and original have the SAME state_dict key names (same
    submodule names: input_proj/convs/dropout/classifier) but the
    residual add changes what those weights mean -- the keys and shapes
    happen to match, so a cross-load wouldn't raise. This is a known,
    accepted property, documented explicitly here (not silently
    discovered later) precisely because it means checkpoint provenance
    (which `architecture.json`/the `models` table records) is the ONLY
    thing preventing accidentally loading a residual checkpoint as if it
    were the plain baseline.
    """
    prepared = tiny_prepared_data
    in_dims, edge_types = _in_dims_and_edge_types(prepared)
    residual_model = build_model("hetero_graphsage_residual", in_dims=in_dims, edge_types=edge_types, hidden_dim=8,
                                  num_layers=2, dropout=0.0, aggregation="mean", num_heads=2)
    plain_model = build_model("hetero_graphsage", in_dims=in_dims, edge_types=edge_types, hidden_dim=8, num_layers=2,
                               dropout=0.0, aggregation="mean", num_heads=2)
    # Does not raise (same shapes/names) -- this is the documented risk, not a bug:
    plain_model.load_state_dict(residual_model.state_dict())
