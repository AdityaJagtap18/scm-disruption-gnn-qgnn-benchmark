import os
import tempfile

import pytest

from app.adapters.gnn_training_adapter import train_gnn, build_config, _available_dataset_ids

# These tests exercise the real scm_dataset.modeling pipeline against the
# benchmark datasets already on disk under data/benchmark/. They are slower
# than the rest of the suite (real PyTorch training, even at 1-2 epochs) —
# that cost buys confidence the adapter is genuinely wired correctly, not
# just import-checked.

pytestmark = pytest.mark.skipif(
    not _available_dataset_ids(), reason="no built benchmark datasets found under data/benchmark/"
)


def test_build_config_rejects_unknown_architecture():
    with pytest.raises(ValueError):
        build_config(dataset_id="scm_v1_black_swan_seed43", architecture="transformer", seed=1)


def test_build_config_rejects_unknown_dataset():
    with pytest.raises(ValueError):
        build_config(dataset_id="not-a-real-dataset", architecture="gcn", seed=1)


@pytest.mark.parametrize("architecture", ["hetero_graphsage", "gat", "gcn"])
def test_train_gnn_end_to_end_against_real_benchmark(architecture):
    progress_calls = []
    with tempfile.TemporaryDirectory() as tmp:
        result = train_gnn(
            dataset_id="scm_v1_black_swan_seed43",
            architecture=architecture,
            seed=42,
            output_dir=tmp,
            hyperparameters={"epochs": 1, "hidden_dim": 8, "num_layers": 1, "num_heads": 2},
            on_progress=lambda pct, msg: progress_calls.append((pct, msg)),
        )

        assert result["architecture"] == architecture
        assert 0.0 <= result["best_val_pr_auc"] <= 1.0
        assert "pr_auc" in result["test_metrics"]
        assert "roc_auc" in result["test_metrics"]

        assert os.path.isfile(os.path.join(tmp, "model_state_dict.pt"))
        assert os.path.isfile(os.path.join(tmp, "architecture.json"))
        assert os.path.isdir(os.path.join(tmp, "preprocessing"))

    assert progress_calls[0][0] == 5
    assert progress_calls[-1][0] == 100
