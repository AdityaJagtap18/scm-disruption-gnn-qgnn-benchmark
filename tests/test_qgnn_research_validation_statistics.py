"""Tests for qgnn_research_validation/statistics.py's paired
permutation test, validated against hand-derived/known-property
examples (Stage 1 of the QGNN Research Validation master prompt)."""

from __future__ import annotations

import numpy as np

from scm_dataset.modeling.qgnn_research_validation.statistics import paired_permutation_test


def test_permutation_test_identical_arms_gives_zero_diff_and_high_p():
    a = [0.8, 0.7, 0.9, 0.6, 0.75]
    result = paired_permutation_test(a, a, n_permutations=2000, seed=0)
    assert abs(result["observed_mean_diff"]) < 1e-12
    assert result["p_value"] > 0.5  # zero difference should never look significant


def test_permutation_test_large_consistent_difference_gives_small_p():
    rng = np.random.default_rng(0)
    a = rng.normal(0.5, 0.02, size=30)
    b = a + 0.3  # every pair shifted by a large, consistent amount
    result = paired_permutation_test(a, b, n_permutations=5000, seed=1)
    assert abs(result["observed_mean_diff"] - 0.3) < 1e-9
    assert result["p_value"] < 0.01


def test_permutation_test_p_value_never_exactly_zero():
    """The +1/+1 continuity correction must prevent p=0 even for an
    extremely large, all-same-sign difference."""
    a = [0.1] * 10
    b = [0.9] * 10
    result = paired_permutation_test(a, b, n_permutations=100, seed=0)
    assert result["p_value"] > 0.0


def test_permutation_test_matches_hand_computed_two_pair_example():
    """n=2 has only 4 possible sign-flip permutations
    ((+,+),(+,-),(-,+),(-,-)) -- hand-enumerable, so this checks the
    implementation against an exhaustive, hand-derived reference rather
    than only a large-sample asymptotic property."""
    a = [0.0, 0.0]
    b = [1.0, 3.0]  # diffs = [1.0, 3.0], observed mean = 2.0
    # all 4 sign patterns: (+1,+1)->2.0, (+1,-1)->-1.0, (-1,+1)->1.0, (-1,-1)->-2.0
    # |permuted| >= |2.0|: (+1,+1) and (-1,-1) -> 2 of 4 exact permutations are as extreme
    result = paired_permutation_test(a, b, n_permutations=20000, seed=0)
    assert abs(result["observed_mean_diff"] - 2.0) < 1e-9
    # with enough permutations, p should converge close to 0.5 (2/4) with +1/+1 correction headroom
    assert 0.45 < result["p_value"] < 0.55


def test_permutation_test_rejects_mismatched_lengths():
    try:
        paired_permutation_test([1, 2, 3], [1, 2])
        raised = False
    except ValueError:
        raised = True
    assert raised
