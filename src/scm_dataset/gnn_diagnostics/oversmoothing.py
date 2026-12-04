"""Layer-wise oversmoothing diagnostics for the existing encoders
(HeteroGraphSAGE/HeteroGAT/HeteroGCN and their Phase 3 mitigation variants).

`layerwise_encode` calls the model's OWN, real `encode(..., on_layer=...)`
method and records whatever that callback reports -- it does not guess at
or reimplement any encoder's internal per-layer computation. An earlier
version of this function reimplemented the plain conv+relu+dropout loop
OUTSIDE the model, reading only `input_proj`/`convs`/`dropout`; that
silently produced WRONG per-layer embeddings for
`graphsage_variants.HeteroGraphSAGEResidual` (it skipped the residual add
entirely, since the add isn't visible to code that doesn't call
`encode()` itself). Found via the Phase 3 pilot: baseline and residual
reported byte-identical untrained diagnostics at every depth, which is
only possible if the residual path was never exercised. Fixed by adding
an `on_layer` hook to every encoder's `encode()` (see each encoder's own
docstring) and using it here instead.
"""
from __future__ import annotations

import numpy as np
import torch

from . import embedding_analysis as ea


def layerwise_encode(
    model: torch.nn.Module,
    x_dict: dict[str, torch.Tensor],
    edge_index_dict: dict[tuple[str, str, str], torch.Tensor],
) -> list[dict[str, torch.Tensor]]:
    """Returns one `h_dict` per stage, via `model.encode(..., on_layer=...)`:
    index 0 is whatever the model reports right after its input
    projection, index i (for i >= 1) is whatever it reports after its
    i-th message-passing layer's full processing (conv, activation,
    dropout, AND any residual/normalization the specific encoder adds) --
    i.e. `len(result) == num_layers + 1`, faithful to that model's actual
    computation regardless of which variant it is. Runs under
    `torch.no_grad()` in `model.eval()` mode so dropout is a no-op and
    results are deterministic given the model's current weights (the same
    convention `graph_embedding_reduction.py`'s frozen-encoder extraction
    already uses).

    Requires the model's `encode()` to accept an `on_layer` keyword
    (every encoder in `modeling/` does, as of Phase 3); raises a clear
    `TypeError` otherwise rather than silently falling back to a guess.
    """
    was_training = model.training
    model.eval()
    stages: list[dict[str, torch.Tensor]] = []

    def record(stage_idx: int, h_dict: dict[str, torch.Tensor]) -> None:
        stages.append({nt: h.detach().clone() for nt, h in h_dict.items()})

    try:
        with torch.no_grad():
            model.encode(x_dict, edge_index_dict, on_layer=record)
    except TypeError as exc:
        raise TypeError(
            f"{type(model).__name__}.encode() does not accept an on_layer callback -- "
            "gnn_diagnostics requires every encoder to support it (see graphsage.py's "
            "encode() docstring). Add it rather than letting this diagnostic silently "
            "guess at the per-layer computation."
        ) from exc
    finally:
        if was_training:
            model.train()
    return stages


def analyze_oversmoothing(
    model: torch.nn.Module,
    x_dict: dict[str, torch.Tensor],
    edge_index_dict: dict[tuple[str, str, str], torch.Tensor],
    node_type: str = "supplier",
    labels: np.ndarray | None = None,
    max_pairs_for_similarity: int = 200_000,
) -> dict:
    """Runs `layerwise_encode` and computes every embedding_analysis
    metric at every stage for `node_type`. `labels` (optional): a 0/1
    array aligned with that node type's node order at this snapshot
    (e.g. `supplier_disrupted` at a given prediction time) -- when given,
    class-distinguishability is reported per layer too, which is the
    metric that actually matters for this project (not just "did
    embeddings get more similar" but "did they get less informative for
    the thing we're predicting").
    """
    stages = layerwise_encode(model, x_dict, edge_index_dict)
    report = {"node_type": node_type, "num_stages": len(stages), "layers": []}
    for stage_idx, h_dict in enumerate(stages):
        if node_type not in h_dict:
            continue
        h = h_dict[node_type]
        layer_report = {
            "stage": stage_idx,
            "stage_label": "input_projection" if stage_idx == 0 else f"after_conv_{stage_idx}",
            "n_nodes": int(h.shape[0]),
            "mean_pairwise_cosine_similarity": ea.mean_pairwise_cosine_similarity(h, max_pairs=max_pairs_for_similarity),
            "mean_average_distance": ea.mean_average_distance(h, max_pairs=max_pairs_for_similarity),
            "variance_dispersion": ea.variance_dispersion(h),
            "effective_rank": ea.effective_rank(h),
        }
        if labels is not None:
            layer_report["class_distinguishability"] = ea.class_distinguishability(h, labels)
        report["layers"].append(layer_report)
    return report


def oversmoothing_trend_summary(report: dict) -> dict:
    """Collapses a full `analyze_oversmoothing` report into the headline
    question: does similarity rise (and effective rank fall) with depth?

    Uses Spearman rank correlation between stage index and each metric,
    not strict adjacent-stage monotonicity: a model that has already
    collapsed by stage 3 of 16 will show tiny numerical noise in later
    stages (its similarity oscillating between e.g. 0.987 and 0.995) that
    breaks a strict monotonicity check without meaning the trend
    reversed. Caught during development -- the strict-monotonicity
    version flagged `oversmoothing_signature_present=False` on a
    16-layer GraphSAGE run whose similarity visibly rose from 0.14 to
    >0.98 and whose effective rank fell from 20.2 to ~1.3, simply
    because of +/-0.01 noise once saturated near the collapse point.

    `oversmoothing_signature_present` additionally requires the final
    stage to show substantial absolute collapse (similarity > 0.85 AND
    effective rank < num_nodes/10), so a model that trends toward
    collapse but never gets there isn't flagged as already collapsed.
    """
    layers = report["layers"]
    sims = [l["mean_pairwise_cosine_similarity"] for l in layers]
    ranks = [l["effective_rank"] for l in layers]
    n_nodes = layers[-1].get("n_nodes", 0) if layers else 0
    stages = list(range(len(sims)))

    sim_trend_corr = rank_trend_corr = float("nan")
    if len(sims) >= 3:
        from scipy.stats import spearmanr
        sim_trend_corr = float(spearmanr(stages, sims).statistic)
        rank_trend_corr = float(spearmanr(stages, ranks).statistic)

    final_collapsed = bool(sims and sims[-1] > 0.85 and n_nodes > 0 and ranks[-1] < max(2.0, n_nodes / 10))
    trending_toward_collapse = bool(not np.isnan(sim_trend_corr) and sim_trend_corr > 0.7 and rank_trend_corr < -0.7)

    return {
        "similarity_by_stage": sims,
        "effective_rank_by_stage": ranks,
        "similarity_vs_depth_spearman": sim_trend_corr,
        "effective_rank_vs_depth_spearman": rank_trend_corr,
        "final_stage_collapsed": final_collapsed,
        "trending_toward_collapse": trending_toward_collapse,
        "oversmoothing_signature_present": bool(final_collapsed and trending_toward_collapse),
        "final_minus_initial_similarity": (sims[-1] - sims[0]) if len(sims) >= 2 else float("nan"),
    }
