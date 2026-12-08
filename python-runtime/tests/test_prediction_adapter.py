import tempfile

import pytest

from app.adapters.gnn_training_adapter import train_gnn, _available_dataset_ids
from app.adapters.prediction_adapter import PredictionAdapterError, predict_supplier_risk

# Same reasoning as test_explain_adapter.py: trains a real (tiny) model
# against a real benchmark, then runs real inference against it -- slow,
# but it's the only way to actually know the serving path works end to
# end rather than being import-checked.

pytestmark = pytest.mark.skipif(
    not _available_dataset_ids(), reason="no built benchmark datasets found under data/benchmark/"
)

DATASET_ID = "scm_v1_black_swan_seed43"


@pytest.fixture(scope="module")
def trained_checkpoint_dir():
    with tempfile.TemporaryDirectory() as tmp:
        train_gnn(
            dataset_id=DATASET_ID,
            architecture="hetero_graphsage",
            seed=42,
            output_dir=tmp,
            hyperparameters={"epochs": 1, "hidden_dim": 8, "num_layers": 2},
        )
        yield tmp


def test_predict_supplier_risk_returns_real_ranked_predictions(trained_checkpoint_dir):
    result = predict_supplier_risk(
        dataset_id=DATASET_ID,
        architecture="hetero_graphsage",
        seed=42,
        hyperparameters={"epochs": 1, "hidden_dim": 8, "num_layers": 2},
        checkpoint_dir=trained_checkpoint_dir,
    )

    assert result["dataset_id"] == DATASET_ID
    assert isinstance(result["ranking_time"], int)
    assert 0.0 <= result["threshold"] <= 1.0
    suppliers = result["suppliers"]
    assert len(suppliers) > 0

    # real sigmoid outputs, real ranking, every row has a real supplier_id
    probs = [s["risk_probability"] for s in suppliers]
    assert all(0.0 <= p <= 1.0 for p in probs)
    assert probs == sorted(probs, reverse=True)
    ranks = [s["rank"] for s in suppliers]
    assert ranks == list(range(1, len(suppliers) + 1))
    assert all(s["supplier_id"] for s in suppliers)
    assert all(s["predicted_disruption"] in (0, 1) for s in suppliers)


def test_predict_supplier_risk_rejects_missing_checkpoint():
    with pytest.raises(PredictionAdapterError):
        predict_supplier_risk(
            dataset_id=DATASET_ID,
            architecture="hetero_graphsage",
            seed=42,
            hyperparameters={"epochs": 1, "hidden_dim": 8, "num_layers": 2},
            checkpoint_dir="/tmp/not-a-real-checkpoint-dir",
        )
