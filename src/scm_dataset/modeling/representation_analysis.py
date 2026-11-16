"""Embedding-level representation analysis (Phase 10, extended roadmap):
embedding norms, class separability, and distribution shift. These are
descriptive statistics about frozen embeddings, not causal claims about
why any downstream head does or does not exploit them -- callers must
not conflate an observed pattern here with an explanation of it.

Class separability and distribution shift share the same underlying
normalization machinery (a pooled-variance-normalized distance between
two group means) but are kept as two distinct public functions with
distinct semantics, reported separately: `normalized_centroid_distance`
answers "how separated are the two classes," `embedding_distribution_shift`
answers "how different are these two populations of embeddings"
(e.g. train vs. test, or one split vs. another). Neither is Cohen's d:
Cohen's d normalizes a scalar mean difference by a scalar pooled standard
deviation; here the "difference" is a vector (the centroid difference in
R^d), normalized by a scalar pooled per-dimension variance rather than a
full covariance (no whitening/Mahalanobis step) -- a deliberately simpler,
separately-named statistic.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def embedding_l2_norms(embeddings: np.ndarray) -> np.ndarray:
    """Per-row L2 norm of a `[n_examples, n_dims]` embedding matrix."""
    e = np.asarray(embeddings, dtype=float)
    return np.linalg.norm(e, axis=1)


def _pooled_per_dimension_variance(group_a: np.ndarray, group_b: np.ndarray) -> float | None:
    """Pooled per-dimension variance scalar: `((n_a-1)*v_a + (n_b-1)*v_b) / (n_a+n_b-2)`,
    where `v_g = mean_d(var(group_g[:, d], ddof=1))` -- the average, across
    embedding dimensions, of each group's own per-dimension sample
    variance. The `(n-1)` weighting is the same pooled-variance convention
    `effect_size.cohens_d_unpaired` uses for its pooled standard deviation,
    so a class with fewer examples contributes proportionally less to the
    pooled estimate -- this is how class imbalance is handled, not by any
    separate reweighting step. Returns `None` if either group has fewer
    than 2 examples (variance undefined) or the pooled variance is exactly
    zero (degenerate, e.g. every embedding in both groups identical)."""
    a = np.asarray(group_a, dtype=float)
    b = np.asarray(group_b, dtype=float)
    n_a, n_b = len(a), len(b)
    if n_a < 2 or n_b < 2:
        return None
    v_a = float(np.mean(np.var(a, axis=0, ddof=1)))
    v_b = float(np.mean(np.var(b, axis=0, ddof=1)))
    pooled = ((n_a - 1) * v_a + (n_b - 1) * v_b) / (n_a + n_b - 2)
    if pooled == 0:
        return None
    return pooled


def normalized_centroid_distance(class_0_embeddings: np.ndarray, class_1_embeddings: np.ndarray) -> float | None:
    """Class-separability statistic: `||centroid_1 - centroid_0||_2 / sqrt(pooled_variance)`,
    where `centroid_k` is the mean embedding vector of class `k` and
    `pooled_variance` is `_pooled_per_dimension_variance` (see that
    function's docstring for the exact class-imbalance weighting and the
    zero-variance/too-few-examples guard, both of which this function
    inherits and returns `None` for, matching
    `effect_size.cohens_d_paired`'s existing zero-variance convention).
    This is NOT Cohen's d -- see this module's docstring."""
    a = np.asarray(class_0_embeddings, dtype=float)
    b = np.asarray(class_1_embeddings, dtype=float)
    pooled_var = _pooled_per_dimension_variance(a, b)
    if pooled_var is None:
        return None
    centroid_distance = float(np.linalg.norm(b.mean(axis=0) - a.mean(axis=0)))
    return centroid_distance / np.sqrt(pooled_var)


def embedding_distribution_shift(group_a: np.ndarray, group_b: np.ndarray) -> float | None:
    """Distribution-shift statistic between two POPULATIONS of embeddings
    (e.g. train vs. test, or one split vs. another) -- same formula and
    same guards as `normalized_centroid_distance`, but reported as a
    distinct function/metric: this answers "how different are these two
    sets of embeddings," not "how separated are these two classes." Never
    blend this value with a separability value in the same reported
    number."""
    pooled_var = _pooled_per_dimension_variance(group_a, group_b)
    if pooled_var is None:
        return None
    a = np.asarray(group_a, dtype=float)
    b = np.asarray(group_b, dtype=float)
    mean_distance = float(np.linalg.norm(b.mean(axis=0) - a.mean(axis=0)))
    return mean_distance / np.sqrt(pooled_var)


def severity_grouped_separability(embeddings: np.ndarray, labels: np.ndarray, severities: np.ndarray) -> pd.DataFrame:
    """Groups examples by their period's active severity level and
    computes `normalized_centroid_distance` (class 0 vs. class 1,
    `labels`) and mean/median L2 norm within each severity group
    separately. A severity group with fewer than 2 examples of either
    class returns `None` for separability (propagated from
    `normalized_centroid_distance`'s own guard) rather than a misleading
    number -- note that once placed in the returned DataFrame's
    `normalized_centroid_distance` column (a float column), pandas
    represents that `None` as `NaN`; check with `pd.isna(...)`, not
    `is None`, when reading the column back. Purely descriptive -- see
    this module's docstring on not conflating an observed pattern with a
    causal explanation."""
    e = np.asarray(embeddings, dtype=float)
    y = np.asarray(labels)
    sev = np.asarray(severities)
    rows = []
    for level in sorted(set(sev.tolist())):
        mask = sev == level
        e_level, y_level = e[mask], y[mask]
        class_0 = e_level[y_level == 0]
        class_1 = e_level[y_level == 1]
        norms = embedding_l2_norms(e_level)
        rows.append({
            "severity_level": level,
            "n_examples": int(mask.sum()),
            "n_class_0": int(len(class_0)),
            "n_class_1": int(len(class_1)),
            "normalized_centroid_distance": normalized_centroid_distance(class_0, class_1) if len(class_0) and len(class_1) else None,
            "mean_norm": float(norms.mean()) if len(norms) else None,
            "median_norm": float(np.median(norms)) if len(norms) else None,
        })
    return pd.DataFrame(rows)
