"""Node-embedding-level measurements: similarity, dispersion, representation
collapse, and class-distinguishability. Every function here takes a plain
`torch.Tensor` of shape `[n_nodes, dim]` (already detached/no-grad) and
returns plain Python floats/dicts — no dependency on any specific model
class, so these apply identically to GraphSAGE/GAT/GCN and to any future
variant.
"""
from __future__ import annotations

import numpy as np
import torch


def _to_numpy(h: torch.Tensor) -> np.ndarray:
    return h.detach().cpu().numpy()


def mean_pairwise_cosine_similarity(h: torch.Tensor, max_pairs: int | None = None, seed: int = 0) -> float:
    """Mean cosine similarity over all (unordered) node pairs. 1.0 means
    every node's embedding points in exactly the same direction --
    the textbook signature of oversmoothing/representation collapse.
    `max_pairs`: if the node count makes all-pairs too slow, sample this
    many random pairs instead (deterministic given `seed`).
    """
    x = h.detach()
    n = x.shape[0]
    if n < 2:
        return float("nan")
    norm = x.norm(dim=1, keepdim=True).clamp_min(1e-12)
    unit = x / norm
    if max_pairs is None or n * (n - 1) // 2 <= max_pairs:
        sim = unit @ unit.T
        iu = torch.triu_indices(n, n, offset=1)
        return float(sim[iu[0], iu[1]].mean().item())
    rng = np.random.default_rng(seed)
    i = rng.integers(0, n, size=max_pairs)
    j = rng.integers(0, n, size=max_pairs)
    mask = i != j
    i, j = i[mask], j[mask]
    sims = (unit[i] * unit[j]).sum(dim=1)
    return float(sims.mean().item())


def mean_average_distance(h: torch.Tensor, max_pairs: int | None = None, seed: int = 0) -> float:
    """MAD (Mean Average Distance, Chen et al. 2020 "Measuring and
    Relieving the Over-smoothing Problem"): mean pairwise cosine
    DISTANCE (1 - cosine similarity) over node pairs. Falls toward 0 as
    embeddings collapse to a single direction; this is the complement of
    `mean_pairwise_cosine_similarity` reported separately because the
    oversmoothing literature conventionally reports distance, not
    similarity.
    """
    sim = mean_pairwise_cosine_similarity(h, max_pairs=max_pairs, seed=seed)
    return 1.0 - sim


def variance_dispersion(h: torch.Tensor) -> dict:
    """Per-dimension variance of the embedding matrix. `mean_dim_variance`
    near 0 means every node has converged to nearly the same vector in
    every dimension (collapse); `trace_variance` is the same thing summed
    across dimensions (total spread), useful for comparing across
    different `hidden_dim` settings only when normalized by dimension.
    """
    x = _to_numpy(h)
    per_dim_var = x.var(axis=0, ddof=0)
    return {
        "mean_dim_variance": float(per_dim_var.mean()),
        "trace_variance": float(per_dim_var.sum()),
        "min_dim_variance": float(per_dim_var.min()),
        "max_dim_variance": float(per_dim_var.max()),
    }


def effective_rank(h: torch.Tensor) -> float:
    """Entropy-based effective (numerical) rank of the embedding matrix:
    exp(entropy of the normalized singular-value distribution). Ranges
    from 1 (all variance in one direction -- total collapse) to
    min(n_nodes, dim) (variance spread evenly across every direction --
    no collapse). A standard representation-collapse diagnostic (Roy &
    Vetterli 2007's "effective rank"; used for GNN oversmoothing by
    several follow-ups to Chen et al. 2020).

    Deliberately NOT mean-centered first: oversmoothing collapses every
    node's embedding toward a shared (not necessarily zero) vector, and
    centering would subtract exactly that shared vector back out,
    leaving only whatever small residual noise remains and reporting a
    falsely HIGH effective rank for a matrix that is actually collapsed.
    Caught by `test_effective_rank_of_collapsed_embedding_is_near_one`
    during development -- an earlier centered version returned rank
    ~13.4 instead of ~1 for a matrix of near-identical rows.
    """
    x = _to_numpy(h).astype(np.float64)
    try:
        s = np.linalg.svd(x, compute_uv=False)
    except np.linalg.LinAlgError:
        return float("nan")
    s = s[s > 1e-12]
    if s.size == 0:
        return 0.0
    p = s / s.sum()
    entropy = -float((p * np.log(p)).sum())
    return float(np.exp(entropy))


def class_distinguishability(h: torch.Tensor, labels: np.ndarray) -> dict:
    """How separable the two (or more) classes in `labels` are in
    embedding space -- directly relevant to this project because
    oversmoothing is only a *problem* insofar as it erases the
    distinction between at-risk and not-at-risk suppliers, not merely
    because embeddings become similar in the abstract.

    Returns inter/intra class mean-distance ratio (>1 = classes are more
    separated than a same-class pair, on average) and, when there are at
    least 2 samples per class and more than one class present, a
    silhouette score (sklearn) as a second, independently-validated
    separability measure.
    """
    x = _to_numpy(h)
    labels = np.asarray(labels)
    unique = np.unique(labels)
    result: dict = {"n_classes_present": int(len(unique))}
    if len(unique) < 2:
        result["inter_intra_distance_ratio"] = float("nan")
        result["silhouette_score"] = float("nan")
        return result

    from scipy.spatial.distance import pdist, squareform

    dist = squareform(pdist(x, metric="euclidean"))
    same_class = labels[:, None] == labels[None, :]
    np.fill_diagonal(same_class, False)
    intra = dist[same_class]
    inter = dist[~same_class & ~np.eye(len(labels), dtype=bool)]
    intra_mean = float(intra.mean()) if intra.size else float("nan")
    inter_mean = float(inter.mean()) if inter.size else float("nan")
    result["intra_class_mean_distance"] = intra_mean
    result["inter_class_mean_distance"] = inter_mean
    if intra_mean == 0.0:
        # Zero within-class spread: perfect separation if classes also
        # differ at all, undefined (both classes are single identical
        # points coinciding) only in the degenerate inter_mean == 0 case.
        result["inter_intra_distance_ratio"] = float("inf") if inter_mean > 0.0 else float("nan")
    elif np.isnan(intra_mean):
        result["inter_intra_distance_ratio"] = float("nan")
    else:
        result["inter_intra_distance_ratio"] = inter_mean / intra_mean

    try:
        from sklearn.metrics import silhouette_score
        counts = np.array([(labels == u).sum() for u in unique])
        if (counts >= 2).all() and len(x) > len(unique):
            result["silhouette_score"] = float(silhouette_score(x, labels, metric="euclidean"))
        else:
            result["silhouette_score"] = float("nan")
    except ImportError:
        result["silhouette_score"] = float("nan")
    return result
