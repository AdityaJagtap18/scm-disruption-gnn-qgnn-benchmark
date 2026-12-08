"""Tests for modeling/representation_analysis.py (Phase 10, extended
roadmap): embedding norms, the normalized-centroid-distance separability
statistic (NOT Cohen's d -- see the module's own docstring), and the
separately-reported embedding_distribution_shift statistic. Independently
validated against hand-derived examples, with explicit zero-variance and
class-imbalance coverage."""

from __future__ import annotations

import numpy as np
import pandas as pd

from scm_dataset.modeling.representation_analysis import (
    embedding_distribution_shift,
    embedding_l2_norms,
    normalized_centroid_distance,
    severity_grouped_separability,
)

RNG = np.random.default_rng(0)


def test_embedding_l2_norms_matches_hand_computed_example():
    e = np.array([[3.0, 4.0], [0.0, 0.0], [1.0, 1.0]])
    norms = embedding_l2_norms(e)
    assert np.allclose(norms, [5.0, 0.0, np.sqrt(2)])


def test_normalized_centroid_distance_matches_hand_derived_example():
    class_0 = np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]])
    class_1 = np.array([[10.0, 10.0], [11.0, 10.0], [10.0, 11.0]])
    # independently spelled out, not calling the module:
    v0 = float(np.mean(np.var(class_0, axis=0, ddof=1)))
    v1 = float(np.mean(np.var(class_1, axis=0, ddof=1)))
    pooled = ((3 - 1) * v0 + (3 - 1) * v1) / (3 + 3 - 2)
    expected = float(np.linalg.norm(class_1.mean(axis=0) - class_0.mean(axis=0))) / np.sqrt(pooled)
    assert abs(normalized_centroid_distance(class_0, class_1) - expected) < 1e-9


def test_normalized_centroid_distance_returns_none_for_zero_variance():
    class_0 = np.array([[1.0, 1.0], [1.0, 1.0], [1.0, 1.0]])
    class_1 = np.array([[1.0, 1.0], [1.0, 1.0], [1.0, 1.0]])
    assert normalized_centroid_distance(class_0, class_1) is None


def test_normalized_centroid_distance_returns_none_for_too_few_examples():
    class_0 = np.array([[1.0, 1.0]])  # n=1, variance undefined
    class_1 = np.array([[2.0, 2.0], [3.0, 3.0]])
    assert normalized_centroid_distance(class_0, class_1) is None


def test_normalized_centroid_distance_class_imbalance_weighting():
    """Pooled variance must be weighted toward the LARGER class's own
    variance via the (n-1) convention -- a small, low-variance class
    should not pull the pooled estimate down to a simple unweighted
    average of the two classes' variances."""
    small_low_variance_class = RNG.normal(0.0, 0.01, size=(3, 5))
    large_high_variance_class = RNG.normal(5.0, 1.0, size=(200, 5))

    v_small = float(np.mean(np.var(small_low_variance_class, axis=0, ddof=1)))
    v_large = float(np.mean(np.var(large_high_variance_class, axis=0, ddof=1)))
    unweighted_avg = (v_small + v_large) / 2
    n_small, n_large = len(small_low_variance_class), len(large_high_variance_class)
    pooled_expected = ((n_small - 1) * v_small + (n_large - 1) * v_large) / (n_small + n_large - 2)

    # the (n-1)-weighted pooled variance should sit much closer to the
    # large class's own variance than the naive unweighted average does
    assert abs(pooled_expected - v_large) < abs(unweighted_avg - v_large)

    d = normalized_centroid_distance(small_low_variance_class, large_high_variance_class)
    centroid_dist = float(np.linalg.norm(large_high_variance_class.mean(axis=0) - small_low_variance_class.mean(axis=0)))
    assert abs(d - centroid_dist / np.sqrt(pooled_expected)) < 1e-6


def test_normalized_centroid_distance_large_for_well_separated_clusters():
    class_0 = RNG.normal(0.0, 0.1, size=(50, 8))
    class_1 = RNG.normal(20.0, 0.1, size=(50, 8))
    d = normalized_centroid_distance(class_0, class_1)
    assert d > 50  # trivially, overwhelmingly separated

    close_0 = RNG.normal(0.0, 1.0, size=(50, 8))
    close_1 = RNG.normal(0.05, 1.0, size=(50, 8))
    d_close = normalized_centroid_distance(close_0, close_1)
    assert d_close < d


def test_embedding_distribution_shift_is_small_for_identical_distributions():
    a = RNG.normal(0.0, 1.0, size=(100, 10))
    b = RNG.normal(0.0, 1.0, size=(100, 10))
    shift = embedding_distribution_shift(a, b)
    assert shift < 0.5  # same generating distribution -> small shift, not exactly 0 due to sampling


def test_embedding_distribution_shift_is_large_for_shifted_distributions():
    a = RNG.normal(0.0, 1.0, size=(100, 10))
    b = RNG.normal(10.0, 1.0, size=(100, 10))
    shift = embedding_distribution_shift(a, b)
    assert shift > 5


def test_embedding_distribution_shift_returns_none_for_zero_variance():
    a = np.ones((5, 3))
    b = np.ones((5, 3))
    assert embedding_distribution_shift(a, b) is None


def test_shift_and_separability_are_independent_functions_not_interchangeable():
    """Confirms the two statistics are computed independently and are not
    simply aliases of each other with different names -- feeding the
    shift function two CLASSES gives the same numeric answer as feeding
    the separability function the same two groups, since they share
    identical formulas by construction, but they remain two distinct,
    separately-named, separately-documented entry points per the
    module's explicit instruction never to blend the two concepts in a
    report."""
    class_0 = RNG.normal(0.0, 1.0, size=(30, 4))
    class_1 = RNG.normal(3.0, 1.0, size=(30, 4))
    assert normalized_centroid_distance.__name__ != embedding_distribution_shift.__name__
    # same formula, different semantic entry points -- both callable independently
    sep = normalized_centroid_distance(class_0, class_1)
    shift = embedding_distribution_shift(class_0, class_1)
    assert sep is not None and shift is not None
    assert abs(sep - shift) < 1e-9  # identical inputs, identical formula -- by design, not by accident


def test_severity_grouped_separability_hand_computed():
    # Two severity groups: level 1 has well-separated classes, level 5 has
    # fully overlapping (identical) classes -> separability should be
    # clearly higher for level 1, and None (zero variance) for level 5.
    embeddings = np.array([
        [0.0, 0.0], [0.1, 0.1],      # level 1, class 0
        [10.0, 10.0], [10.1, 9.9],   # level 1, class 1
        [5.0, 5.0], [5.0, 5.0],      # level 5, class 0 (identical)
        [5.0, 5.0], [5.0, 5.0],      # level 5, class 1 (identical, same as class 0)
    ])
    labels = np.array([0, 0, 1, 1, 0, 0, 1, 1])
    severities = np.array([1, 1, 1, 1, 5, 5, 5, 5])
    result = severity_grouped_separability(embeddings, labels, severities)
    level1 = result[result["severity_level"] == 1].iloc[0]
    level5 = result[result["severity_level"] == 5].iloc[0]
    assert level1["normalized_centroid_distance"] > 10
    # None becomes NaN once stored in the DataFrame's float column --
    # documented in severity_grouped_separability's own docstring; check
    # with pd.isna(), not `is None`.
    assert pd.isna(level5["normalized_centroid_distance"])
    assert level1["n_examples"] == 4
    assert level5["n_examples"] == 4
