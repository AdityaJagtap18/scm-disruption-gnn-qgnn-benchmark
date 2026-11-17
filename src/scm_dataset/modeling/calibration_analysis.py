"""Cross-cutting calibration and ranking-stability analysis (Phase 12,
extended roadmap). Reuses `calibration.py::compute_calibration` for the
underlying Brier/ECE computation -- this module only adds grouping and
ranking-comparison logic on top, never reimplementing the measurement
itself.

Probability calibration (how close predicted probabilities are to
observed frequencies) and ranking quality (whether the ORDER of
predictions is useful) are two different questions, measured by two
different functions here, never blended into one number -- see
`spearman_ranking_correlation`'s docstring for why a monotonic
calibration transform is expected to leave ranking correlation at (or
extremely close to) 1.0.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from .calibration import compute_calibration

SMALL_GROUP_THRESHOLD = 30


def calibration_by_group(y_true, y_prob, group_labels, n_bins: int = 10) -> pd.DataFrame:
    """Groups examples by `group_labels` (e.g. severity level) and
    computes Brier score and ECE within each group via
    `calibration.compute_calibration`, reused unmodified. Always reports
    `n_examples` and `n_positive` per group, and flags
    `small_group_warning=True` when a group has fewer than
    `SMALL_GROUP_THRESHOLD` examples -- calibration metrics on a small
    group carry much higher sampling uncertainty and must not be read
    with the same confidence as a large-group estimate."""
    y_true = np.asarray(y_true)
    y_prob = np.asarray(y_prob, dtype=float)
    groups = np.asarray(group_labels)

    rows = []
    for level in sorted(set(groups.tolist())):
        mask = groups == level
        n = int(mask.sum())
        if n == 0:
            continue
        sub_true, sub_prob = y_true[mask], y_prob[mask]
        n_positive = int(sub_true.sum())
        cal = compute_calibration(sub_true, sub_prob, n_bins=n_bins)
        rows.append({
            "group": level,
            "n_examples": n,
            "n_positive": n_positive,
            "brier_score": cal["brier_score"],
            "expected_calibration_error": cal["expected_calibration_error"],
            "small_group_warning": n < SMALL_GROUP_THRESHOLD,
        })
    return pd.DataFrame(rows)


def spearman_ranking_correlation(scores_a, scores_b) -> dict:
    """Spearman rank correlation between two equal-length, index-aligned
    score arrays (the caller is responsible for aligning them by whatever
    key -- supplier_id, time, seed -- makes the comparison meaningful;
    this function does not know what the scores represent). Returns the
    correlation, its p-value, and `n`.

    A monotonic transform of one array (e.g. temperature or Platt
    scaling applied to raw probabilities) is expected to leave this at
    (or extremely close to, allowing for tie-breaking in `scipy`'s rank
    computation) 1.0 -- this is a property of monotonic functions, not a
    claim this function makes about any specific model. Comparing a
    before/after-recalibration pair here is a sanity check on that
    property holding in practice, not a measure of calibration quality
    itself (which `calibration_by_group`/`compute_calibration` measure
    separately -- never combine the two into one reported figure)."""
    a = np.asarray(scores_a, dtype=float)
    b = np.asarray(scores_b, dtype=float)
    if len(a) != len(b):
        raise ValueError(f"scores_a (n={len(a)}) and scores_b (n={len(b)}) must be the same length and index-aligned")
    if len(a) < 2:
        return {"spearman_r": None, "p_value": None, "n": len(a)}
    result = spearmanr(a, b)
    return {"spearman_r": float(result.statistic), "p_value": float(result.pvalue), "n": len(a)}
