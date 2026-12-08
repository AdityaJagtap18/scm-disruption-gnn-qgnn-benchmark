import os
import tempfile

import pytest

from app.adapters.embedding_projection_adapter import EmbeddingProjectionError, project_embeddings_to_2d


def _write_real_embeddings_csv(path: str) -> None:
    rows = ["supplier_id,time,emb_0,emb_1,emb_2,emb_3"]
    for s in range(20):
        for t in range(3):
            rows.append(f"supplier_{s},{t},{s * 0.1},{t * 0.2},{s + t},{s - t}")
    with open(path, "w") as f:
        f.write("\n".join(rows))


def test_project_embeddings_to_2d_returns_real_pca_projection():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "embeddings.csv")
        _write_real_embeddings_csv(path)

        result = project_embeddings_to_2d(path)

        assert result["embedding_dim"] == 4
        assert result["total_rows_in_file"] == 60
        assert result["rows_projected"] == 60
        assert len(result["points"]) == 60
        assert len(result["explained_variance_ratio"]) == 2
        assert all("x" in p and "y" in p and "supplier_id" in p for p in result["points"])


def test_project_embeddings_to_2d_downsamples_large_files():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "embeddings.csv")
        _write_real_embeddings_csv(path)

        result = project_embeddings_to_2d(path, max_points=10)

        assert result["total_rows_in_file"] == 60
        assert result["rows_projected"] == 10


def test_project_embeddings_to_2d_rejects_missing_file():
    with pytest.raises(EmbeddingProjectionError):
        project_embeddings_to_2d("/not/a/real/path.csv")


def test_project_embeddings_to_2d_rejects_csv_with_no_embedding_columns():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "bad.csv")
        with open(path, "w") as f:
            f.write("supplier_id,time\nsupplier_0,0\n")
        with pytest.raises(EmbeddingProjectionError):
            project_embeddings_to_2d(path)
