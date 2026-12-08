import os
import tempfile

import pytest

from app.adapters.embedding_adapter import EmbeddingPublicationError, extract_and_save_embeddings
from app.adapters.gnn_training_adapter import _available_dataset_ids, train_gnn

pytestmark = pytest.mark.skipif(
    not _available_dataset_ids(), reason="no built benchmark datasets found under data/benchmark/"
)


def test_extract_and_save_embeddings_against_a_real_freshly_trained_checkpoint():
    with tempfile.TemporaryDirectory() as tmp:
        train_result = train_gnn(
            dataset_id="scm_v1_black_swan_seed43",
            architecture="hetero_graphsage",
            seed=42,
            output_dir=tmp,
            hyperparameters={"epochs": 1, "hidden_dim": 8, "num_layers": 1},
        )
        checkpoint_path = os.path.join(tmp, "model_state_dict.pt")
        assert os.path.isfile(checkpoint_path)

        output_path = os.path.join(tmp, "embeddings", "embeddings.csv")
        result = extract_and_save_embeddings(
            dataset_id="scm_v1_black_swan_seed43",
            architecture="hetero_graphsage",
            seed=42,
            hyperparameters={"hidden_dim": 8, "num_layers": 1},
            checkpoint_path=checkpoint_path,
            output_path=output_path,
        )

        assert result["num_suppliers"] > 0
        assert result["num_timesteps"] > 0
        assert result["embedding_dim"] == 8
        assert os.path.isfile(output_path)

        with open(output_path) as f:
            header = f.readline().strip().split(",")
        assert header[:2] == ["supplier_id", "time"]
        assert "emb_0" in header


def test_extract_and_save_embeddings_rejects_a_missing_checkpoint():
    with pytest.raises(EmbeddingPublicationError):
        extract_and_save_embeddings(
            dataset_id="scm_v1_black_swan_seed43",
            architecture="hetero_graphsage",
            seed=42,
            hyperparameters={"hidden_dim": 8, "num_layers": 1},
            checkpoint_path="/not/a/real/checkpoint.pt",
            output_path="/tmp/does-not-matter.csv",
        )
