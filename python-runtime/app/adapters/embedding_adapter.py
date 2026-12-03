"""Isolated integration adapter for "Publish embeddings to Quantum Engineer"
(Model Registry). Composes three REAL, already-existing, unmodified
functions from `scm_dataset.modeling`:

    gnn_training_adapter.build_config()              [same config builder
                                                        training already uses]
    pipeline.prepare(config)                         [same benchmark-loading
                                                        step training already uses]
    graph_embedding_reduction.load_frozen_encoder()  [loads a saved
                                                        checkpoint, freezes it]
    graph_embedding_reduction.extract_supplier_embeddings()
                                                      [real encoder forward
                                                       pass, no classification
                                                       head -- the exact
                                                       function every
                                                       QGNN research script
                                                       already uses for this]

No research methodology changed: this only re-runs real inference (not
training) against a model that was already trained, using the exact same
config that produced its checkpoint.
"""

from __future__ import annotations

import os

from app.adapters.gnn_training_adapter import build_config
from scm_dataset.modeling.graph_embedding_reduction import extract_supplier_embeddings, load_frozen_encoder
from scm_dataset.modeling.pipeline import prepare


class EmbeddingPublicationError(ValueError):
    pass


def extract_and_save_embeddings(
    dataset_id: str,
    architecture: str,
    seed: int,
    hyperparameters: dict,
    checkpoint_path: str,
    output_path: str,
) -> dict:
    if not os.path.isfile(checkpoint_path):
        raise EmbeddingPublicationError(f"Checkpoint not found on disk: {checkpoint_path}")

    config = build_config(dataset_id=dataset_id, architecture=architecture, seed=seed, **hyperparameters)
    prepared = prepare(config)

    encoder = load_frozen_encoder(checkpoint_path, prepared)
    all_times = sorted(prepared.examples["time"].unique().tolist())
    embedding_frame = extract_supplier_embeddings(encoder, prepared, all_times)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    embedding_frame.to_csv(output_path)

    embedding_dim = sum(1 for c in embedding_frame.columns if c.startswith("emb_"))
    num_suppliers = embedding_frame.index.get_level_values("supplier_id").nunique()
    return {
        "embeddings_path": output_path,
        "num_suppliers": int(num_suppliers),
        "num_timesteps": len(all_times),
        "embedding_dim": embedding_dim,
        "num_rows": len(embedding_frame),
    }
