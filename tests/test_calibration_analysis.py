"""Tests for modeling/calibration_analysis.py (Phase 12, extended
roadmap): grouped calibration metrics (with small-group flagging) and
Spearman ranking-stability, validated against hand-derived examples.
Probability calibration and ranking quality are tested separately here,
matching the module's own instruction never to blend them into one
reported number."""

from __future__ import annotations

import numpy as np
import pytest

from scm_dataset.modeling.calibration_analysis import (
    SMALL_GROUP_THRESHOLD,
    calibration_by_group,
    spearman_ranking_correlation,
)

RNG = np.random.default_rng(0)


# ---------------------------------------------------------------------------
# calibration_by_group
# ---------------------------------------------------------------------------


def test_calibration_by_group_matches_hand_computed_brier_per_group():
    # Group "a": y_true=[0,0,1,1], y_prob=[0.1,0.4,0.6,0.9] -> Brier =
    # mean((p-y)^2) = (0.01+0.16+0.16+0.01)/4 = 0.085 (same reference
    # example used in tests/test_recalibration.py's hand-computed check).
    # Group "b": all-correct, zero Brier.
    y_true = [0, 0, 1, 1, 0, 1]
    y_prob = [0.1, 0.4, 0.6, 0.9, 0.0, 1.0]
    groups = ["a", "a", "a", "a", "b", "b"]
    result = calibration_by_group(y_true, y_prob, groups)

    row_a = result[result["group"] == "a"].iloc[0]
    row_b = result[result["group"] == "b"].iloc[0]
    assert abs(row_a["brier_score"] - 0.085) < 1e-9
    assert abs(row_b["brier_score"] - 0.0) < 1e-9
    assert row_a["n_examples"] == 4 and row_a["n_positive"] == 2
    assert row_b["n_examples"] == 2 and row_b["n_positive"] == 1


def test_calibration_by_group_flags_small_groups():
    y_true = np.concatenate([RNG.integers(0, 2, size=5), RNG.integers(0, 2, size=50)])
    y_prob = RNG.uniform(0, 1, size=55)
    groups = np.concatenate([np.full(5, "small"), np.full(50, "large")])
    result = calibration_by_group(y_true, y_prob, groups)

    small_row = result[result["group"] == "small"].iloc[0]
    large_row = result[result["group"] == "large"].iloc[0]
    assert small_row["n_examples"] == 5 < SMALL_GROUP_THRESHOLD
    assert bool(small_row["small_group_warning"]) is True
    assert large_row["n_examples"] == 50 >= SMALL_GROUP_THRESHOLD
    assert bool(large_row["small_group_warning"]) is False


def test_calibration_by_group_reports_all_groups_present():
    y_true = [0, 1, 0, 1, 0, 1]
    y_prob = [0.1, 0.9, 0.2, 0.8, 0.3, 0.7]
    groups = [1, 1, 2, 2, 3, 3]
    result = calibration_by_group(y_true, y_prob, groups)
    assert sorted(result["group"].tolist()) == [1, 2, 3]
    assert result["n_examples"].sum() == 6


# ---------------------------------------------------------------------------
# spearman_ranking_correlation
# ---------------------------------------------------------------------------


def test_spearman_ranking_correlation_perfect_for_identical_order():
    a = [1, 2, 3, 4, 5]
    b = [10, 20, 30, 40, 50]
    result = spearman_ranking_correlation(a, b)
    assert abs(result["spearman_r"] - 1.0) < 1e-9
    assert result["n"] == 5


def test_spearman_ranking_correlation_perfect_negative_for_reversed_order():
    a = [1, 2, 3, 4, 5]
    b = [50, 40, 30, 20, 10]
    result = spearman_ranking_correlation(a, b)
    assert abs(result["spearman_r"] - (-1.0)) < 1e-9


def test_spearman_ranking_correlation_preserved_under_monotonic_transform():
    """Direct test of the module's documented property: a monotonic
    transform of an array leaves Spearman correlation with itself (via
    the transform) at exactly 1.0."""
    raw = RNG.uniform(1e-6, 1 - 1e-6, size=200)
    monotonic_transformed = 1 / (1 + np.exp(-(np.log(raw / (1 - raw)) / 2.5)))  # a temperature-scaling-like transform
    result = spearman_ranking_correlation(raw, monotonic_transformed)
    assert abs(result["spearman_r"] - 1.0) < 1e-9


def test_spearman_ranking_correlation_mismatched_lengths_raises():
    with pytest.raises(ValueError):
        spearman_ranking_correlation([1, 2, 3], [1, 2])


def test_spearman_ranking_correlation_too_few_points_returns_none():
    result = spearman_ranking_correlation([1], [2])
    assert result["spearman_r"] is None
    assert result["n"] == 1


def test_spearman_ranking_correlation_near_zero_for_unrelated_arrays():
    a = RNG.permutation(100)
    b = RNG.permutation(100)
    result = spearman_ranking_correlation(a, b)
    assert abs(result["spearman_r"]) < 0.3  # not exactly 0, but not strongly correlated either
