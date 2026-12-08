"""Tests for modeling/effect_size.py (prompts/phases/05_EFFECT_SIZES_CONFIDENCE_INTERVALS.md):
Cohen's d / Hedges' g and bootstrap confidence intervals, independently
validated against hand-computed examples and known synthetic ground truth."""

from __future__ import annotations

import numpy as np

from scm_dataset.modeling.effect_size import (
    bootstrap_ci_paired,
    cliffs_delta,
    cohens_d_paired,
    cohens_d_unpaired,
    effect_size_paired,
    hedges_g_correction_factor,
    hedges_g_paired,
    jackknife_mean_diff_sensitivity,
    median_iqr,
    paired_median_iqr,
)

RNG = np.random.default_rng(0)


# ---------------------------------------------------------------------------
# Hand-computed reference example (paired Cohen's d / Hedges' g)
# ---------------------------------------------------------------------------

_BEFORE = [10, 12, 14, 16, 18]
_AFTER = [12, 15, 16, 20, 19]
# differences: 2, 3, 2, 4, 1 -> mean 2.4, sample std (ddof=1):
_DIFFS = np.array([2, 3, 2, 4, 1], dtype=float)
_EXPECTED_MEAN_DIFF = 2.4
_EXPECTED_STD_DIFF = float(np.sqrt(np.sum((_DIFFS - _DIFFS.mean()) ** 2) / (len(_DIFFS) - 1)))  # independently spelled out, not calling the module
_EXPECTED_D = _EXPECTED_MEAN_DIFF / _EXPECTED_STD_DIFF
_EXPECTED_J = 1 - 3 / (4 * (len(_DIFFS) - 1) - 1)
_EXPECTED_G = _EXPECTED_D * _EXPECTED_J


def test_cohens_d_paired_matches_hand_computed_example():
    d = cohens_d_paired(_BEFORE, _AFTER)
    assert abs(d - _EXPECTED_D) < 1e-9


def test_hedges_g_correction_factor_matches_hand_computed_value():
    # df=4: J = 1 - 3/(4*4-1) = 1 - 3/15 = 0.8
    j = hedges_g_correction_factor(5)
    assert abs(j - 0.8) < 1e-9


def test_hedges_g_paired_matches_hand_computed_example():
    g = hedges_g_paired(_BEFORE, _AFTER)
    assert abs(g - _EXPECTED_G) < 1e-9


def test_effect_size_paired_uses_hedges_g_below_20_and_cohens_d_above():
    name_small, val_small = effect_size_paired(_BEFORE, _AFTER)
    assert name_small == "hedges_g"
    assert abs(val_small - _EXPECTED_G) < 1e-9

    large_a = RNG.normal(0, 1, size=25)
    large_b = large_a + RNG.normal(2, 1, size=25)
    name_large, val_large = effect_size_paired(large_a, large_b)
    assert name_large == "cohens_d"
    assert abs(val_large - cohens_d_paired(large_a, large_b)) < 1e-9


def test_cohens_d_paired_zero_variance_returns_none():
    constant_diff_a = [1.0, 2.0, 3.0]
    constant_diff_b = [2.0, 3.0, 4.0]  # every diff is exactly 1.0 -> zero variance
    assert cohens_d_paired(constant_diff_a, constant_diff_b) is None


# ---------------------------------------------------------------------------
# Synthetic known-effect-size recovery
# ---------------------------------------------------------------------------


def test_cohens_d_paired_recovers_known_true_effect_size():
    true_mean_diff, true_sd = 0.04, 0.02
    true_d = true_mean_diff / true_sd
    a = RNG.normal(0.85, 0.05, size=2000)
    diffs = RNG.normal(true_mean_diff, true_sd, size=2000)
    b = a + diffs
    estimated_d = cohens_d_paired(a, b)
    assert abs(estimated_d - true_d) < 0.1  # large n -> tight recovery


def test_cohens_d_unpaired_recovers_known_true_effect_size():
    true_mean_diff, true_sd = 0.05, 0.03
    a = RNG.normal(0.80, true_sd, size=3000)
    b = RNG.normal(0.80 + true_mean_diff, true_sd, size=3000)
    estimated_d = cohens_d_unpaired(a, b)
    assert abs(estimated_d - true_mean_diff / true_sd) < 0.1


def test_cliffs_delta_is_one_when_b_always_greater():
    a = [0.1, 0.2, 0.3]
    b = [0.9, 0.95, 0.99]
    assert cliffs_delta(a, b) == 1.0


def test_cliffs_delta_is_zero_for_identical_distributions():
    a = [0.1, 0.5, 0.9]
    b = [0.1, 0.5, 0.9]
    assert abs(cliffs_delta(a, b)) < 1e-9


# ---------------------------------------------------------------------------
# Bootstrap CI: coverage behavior and reproducibility
# ---------------------------------------------------------------------------


def test_bootstrap_ci_width_shrinks_with_more_samples():
    true_mean_diff, true_sd = 0.05, 0.02
    small_a = RNG.normal(0.8, 0.05, size=5)
    small_diffs = RNG.normal(true_mean_diff, true_sd, size=5)
    small_b = small_a + small_diffs

    large_a = RNG.normal(0.8, 0.05, size=200)
    large_diffs = RNG.normal(true_mean_diff, true_sd, size=200)
    large_b = large_a + large_diffs

    lo_small, hi_small = bootstrap_ci_paired(small_a, small_b, n_boot=2000, seed=1)
    lo_large, hi_large = bootstrap_ci_paired(large_a, large_b, n_boot=2000, seed=1)

    assert (hi_large - lo_large) < (hi_small - lo_small)


def test_bootstrap_ci_contains_true_mean_difference_at_large_n():
    true_mean_diff, true_sd = 0.05, 0.02
    a = RNG.normal(0.8, 0.05, size=300)
    diffs = RNG.normal(true_mean_diff, true_sd, size=300)
    b = a + diffs
    lo, hi = bootstrap_ci_paired(a, b, n_boot=5000, seed=2)
    assert lo <= true_mean_diff <= hi


def test_bootstrap_ci_reproducible_with_same_seed():
    a = RNG.normal(0.8, 0.05, size=5)
    b = a + RNG.normal(0.04, 0.01, size=5)
    ci_1 = bootstrap_ci_paired(a, b, n_boot=1000, seed=42)
    ci_2 = bootstrap_ci_paired(a, b, n_boot=1000, seed=42)
    assert ci_1 == ci_2


def test_bootstrap_ci_differs_with_different_seed_for_small_n():
    """Not a correctness requirement, just confirming the seed argument
    actually controls the resampling (sanity check against a no-op bug)."""
    a = RNG.normal(0.8, 0.05, size=5)
    b = a + RNG.normal(0.04, 0.01, size=5)
    ci_1 = bootstrap_ci_paired(a, b, n_boot=200, seed=1)
    ci_2 = bootstrap_ci_paired(a, b, n_boot=200, seed=2)
    assert ci_1 != ci_2


# ---------------------------------------------------------------------------
# Median/IQR and jackknife outlier sensitivity (Phase 08 Workstream B)
# ---------------------------------------------------------------------------


def test_median_iqr_matches_hand_computed_example():
    # [1..9]: median=5 (index 4), Q1=3 (index 2), Q3=7 (index 6) under
    # numpy's default linear-interpolation quantile method -- verified by
    # hand: position = q*(n-1), n=9 -> Q1 pos=2, median pos=4, Q3 pos=6,
    # all exact integer positions for this evenly-spaced example.
    result = median_iqr([1, 2, 3, 4, 5, 6, 7, 8, 9])
    assert result == {"median": 5.0, "q1": 3.0, "q3": 7.0, "iqr": 4.0}


def test_paired_median_iqr_reports_all_three_distributions():
    a = [1, 2, 3, 4, 5, 6, 7, 8, 9]
    b = [v + 2 for v in a]
    result = paired_median_iqr(a, b)
    assert result["arm_a"]["median"] == 5.0
    assert result["arm_b"]["median"] == 7.0
    assert result["diff"]["median"] == 2.0
    assert result["diff"]["iqr"] == 0.0  # constant +2 offset -> zero spread in the diffs


def test_jackknife_full_sample_value_matches_plain_mean():
    a = RNG.normal(0.8, 0.05, size=7)
    b = a + RNG.normal(0.03, 0.01, size=7)
    result = jackknife_mean_diff_sensitivity(a, b)
    assert abs(result["full_sample_mean_diff"] - float(np.mean(np.asarray(b) - np.asarray(a)))) < 1e-9


def test_jackknife_detects_a_planted_influential_outlier():
    # 4 points with a tiny, consistent diff, plus one point with a huge
    # diff -- removing that one point should be the most influential by
    # far, and should be correctly identified by index.
    a = [0.80, 0.81, 0.79, 0.80, 0.80]
    b = [0.81, 0.82, 0.80, 0.81, 0.99]  # index 4 is the planted outlier
    result = jackknife_mean_diff_sensitivity(a, b)
    assert result["most_influential_index"] == 4
    assert result["max_abs_deviation"] > 0.03  # removing it should swing the mean substantially


def test_jackknife_no_sign_flip_for_a_large_consistent_effect():
    a = RNG.normal(0.80, 0.02, size=10)
    b = a + RNG.normal(0.10, 0.01, size=10)  # effect far larger than the noise
    result = jackknife_mean_diff_sensitivity(a, b)
    assert result["sign_flips_when_any_single_seed_removed"] is False


def test_jackknife_sign_flip_detected_for_a_planted_borderline_case():
    # 4 points near zero diff plus one point driving the only positive
    # mean -- removing that one point flips the sign.
    a = [0.80, 0.80, 0.80, 0.80, 0.80]
    b = [0.799, 0.801, 0.799, 0.801, 0.85]
    result = jackknife_mean_diff_sensitivity(a, b)
    assert result["sign_flips_when_any_single_seed_removed"] is True
    assert result["most_influential_index"] == 4
