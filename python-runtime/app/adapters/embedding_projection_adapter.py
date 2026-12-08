"""Real 2D PCA projection of a published model's real embeddings CSV
(written by `embedding_adapter.py`, Phase 2's "Publish embeddings to
Quantum Engineer" action) -- for the Quantum Engineer's Embedding Studio
page. A genuine `sklearn.decomposition.PCA` fit on the real embedding
vectors, not a seeded-random scatter plot. No model/embedding content is
modified; this only reads an already-written file and projects it.
"""

from __future__ import annotations

import os

import pandas as pd
from sklearn.decomposition import PCA


class EmbeddingProjectionError(ValueError):
    pass


def project_embeddings_to_2d(embeddings_path: str, max_points: int = 2000) -> dict:
    if not os.path.isfile(embeddings_path):
        raise EmbeddingProjectionError(f"Embeddings file not found: {embeddings_path}")

    df = pd.read_csv(embeddings_path)
    emb_cols = [c for c in df.columns if c.startswith("emb_")]
    if not emb_cols:
        raise EmbeddingProjectionError(f"No emb_* columns found in {embeddings_path}")
    if "supplier_id" not in df.columns:
        raise EmbeddingProjectionError(f"No supplier_id column found in {embeddings_path}")

    total_rows = len(df)
    if len(df) > max_points:
        df = df.sample(n=max_points, random_state=0).reset_index(drop=True)

    n_components = min(2, len(emb_cols), len(df))
    pca = PCA(n_components=n_components, random_state=0)
    projected = pca.fit_transform(df[emb_cols].to_numpy())

    points = []
    for i, row in df.iterrows():
        points.append({
            "supplier_id": str(row["supplier_id"]),
            "time": int(row["time"]) if "time" in df.columns else None,
            "x": float(projected[i, 0]),
            "y": float(projected[i, 1]) if n_components > 1 else 0.0,
        })

    return {
        "points": points,
        "embedding_dim": len(emb_cols),
        "n_components": n_components,
        "explained_variance_ratio": [float(v) for v in pca.explained_variance_ratio_],
        "total_rows_in_file": total_rows,
        "rows_projected": len(points),
    }
