import tempfile

import pytest

from app.adapters.explain_adapter import explain_supplier, ExplainAdapterError
from app.adapters.gnn_training_adapter import train_gnn, _available_dataset_ids

# Same reasoning as test_gnn_training_adapter.py: trains a real (tiny)
# model against a real benchmark, then runs real GNNExplainer against it --
# slow, but it's the only way to actually know the hetero explain path
# works end to end rather than being import-checked.

pytestmark = pytest.mark.skipif(
    not _available_dataset_ids(), reason="no built benchmark datasets found under data/benchmark/"
)

DATASET_ID = "scm_v1_black_swan_seed43"


@pytest.fixture(scope="module")
def trained_checkpoint_dir():
    # num_layers=2: the default every model trained through this app
    # actually uses. See test_explain_supplier_rejects_num_layers_1_model
    # below for the documented num_layers=1 limitation.
    with tempfile.TemporaryDirectory() as tmp:
        train_gnn(
            dataset_id=DATASET_ID,
            architecture="hetero_graphsage",
            seed=42,
            output_dir=tmp,
            hyperparameters={"epochs": 1, "hidden_dim": 8, "num_layers": 2},
        )
        yield tmp


@pytest.fixture(scope="module")
def trained_checkpoint_dir_1layer():
    with tempfile.TemporaryDirectory() as tmp:
        train_gnn(
            dataset_id=DATASET_ID,
            architecture="hetero_graphsage",
            seed=42,
            output_dir=tmp,
            hyperparameters={"epochs": 1, "hidden_dim": 8, "num_layers": 1},
        )
        yield tmp


def test_explain_supplier_returns_real_feature_importances(trained_checkpoint_dir):
    explanation = explain_supplier(
        dataset_id=DATASET_ID,
        architecture="hetero_graphsage",
        seed=42,
        hyperparameters={"epochs": 1, "hidden_dim": 8, "num_layers": 2},
        checkpoint_dir=trained_checkpoint_dir,
        supplier_id="supplier_0",
    )

    assert explanation.supplier_id == "supplier_0"
    assert 0.0 <= explanation.predicted_probability <= 1.0
    assert explanation.actual_label in (0, 1)
    assert len(explanation.top_features) > 0
    # ranked descending by importance, and every entry has a real (non-blank) feature name
    importances = [f["importance"] for f in explanation.top_features]
    assert importances == sorted(importances, reverse=True)
    assert all(f["feature"] for f in explanation.top_features)


def test_explain_supplier_rejects_unknown_supplier(trained_checkpoint_dir):
    with pytest.raises(ExplainAdapterError):
        explain_supplier(
            dataset_id=DATASET_ID,
            architecture="hetero_graphsage",
            seed=42,
            hyperparameters={"epochs": 1, "hidden_dim": 8, "num_layers": 2},
            checkpoint_dir=trained_checkpoint_dir,
            supplier_id="not-a-real-supplier",
        )


def test_explain_supplier_rejects_num_layers_1_model(trained_checkpoint_dir_1layer):
    """Documented limitation (see explain_adapter.py's module docstring):
    a node type outside supplier's 1-hop receptive field gets no gradient,
    which GNNExplainer's hetero path can't handle -- this must raise our
    own clear ExplainAdapterError, not leak PyG's internal ValueError."""
    with pytest.raises(ExplainAdapterError, match="num_layers=1"):
        explain_supplier(
            dataset_id=DATASET_ID,
            architecture="hetero_graphsage",
            seed=42,
            hyperparameters={"epochs": 1, "hidden_dim": 8, "num_layers": 1},
            checkpoint_dir=trained_checkpoint_dir_1layer,
            supplier_id="supplier_0",
        )
