"""Tests for modeling/significance.py (prompts/phases/04_MULTIPLE_COMPARISONS.md):
hypothesis tests and multiple-comparisons correction, independently
validated against hand-computed reference examples."""

from __future__ import annotations

import numpy as np

from scm_dataset.modeling.significance import (
    bonferroni_correction,
    holm_bonferroni_correction,
    paired_t_test,
    welch_t_test,
    wilcoxon_signed_rank,
)

RNG = np.random.default_rng(0)


# ---------------------------------------------------------------------------
# Holm-Bonferroni / Bonferroni -- hand-computed reference example
# ---------------------------------------------------------------------------

# Classic worked example (same one used in standard references, e.g. the
# Handbook of Biological Statistics' Holm correction walkthrough):
# raw p-values already sorted ascending.
_REFERENCE_RAW = [0.01, 0.02, 0.03, 0.04, 0.05]
_REFERENCE_HOLM = [0.05, 0.08, 0.09, 0.09, 0.09]
_REFERENCE_BONFERRONI = [0.05, 0.10, 0.15, 0.20, 0.25]


def test_holm_bonferroni_matches_hand_computed_reference_example():
    adjusted = holm_bonferroni_correction(_REFERENCE_RAW)
    assert np.allclose(adjusted, _REFERENCE_HOLM, atol=1e-9)


def test_bonferroni_matches_hand_computed_reference_example():
    adjusted = bonferroni_correction(_REFERENCE_RAW)
    assert np.allclose(adjusted, _REFERENCE_BONFERRONI, atol=1e-9)


def test_holm_bonferroni_preserves_input_order_not_sorted_order():
    """Feeding the reference example in a shuffled order must return
    adjusted values in that SAME shuffled order, not sorted order."""
    shuffled_indices = [3, 0, 4, 1, 2]
    shuffled_raw = [_REFERENCE_RAW[i] for i in shuffled_indices]
    expected = [_REFERENCE_HOLM[i] for i in shuffled_indices]
    adjusted = holm_bonferroni_correction(shuffled_raw)
    assert np.allclose(adjusted, expected, atol=1e-9)


def test_holm_bonferroni_never_smaller_than_raw_pvalue():
    """Core invariant: an adjusted p-value must never be smaller than its
    own raw p-value, for any family. Property-tested over many random
    families, not just the one hand-computed example."""
    for _ in range(200):
        m = RNG.integers(1, 20)
        raw = RNG.uniform(0.0, 1.0, size=m)
        adjusted = holm_bonferroni_correction(raw)
        assert np.all(np.asarray(adjusted) >= raw - 1e-12)


def test_bonferroni_never_smaller_than_raw_pvalue():
    for _ in range(200):
        m = RNG.integers(1, 20)
        raw = RNG.uniform(0.0, 1.0, size=m)
        adjusted = bonferroni_correction(raw)
        assert np.all(np.asarray(adjusted) >= raw - 1e-12)


def test_bonferroni_at_least_as_conservative_as_holm():
    """Bonferroni's single-step correction is always at least as
    conservative (>=) as Holm's step-down correction, for the same
    family -- a standard property of the two methods."""
    for _ in range(100):
        m = RNG.integers(1, 15)
        raw = RNG.uniform(0.0, 1.0, size=m)
        holm = np.asarray(holm_bonferroni_correction(raw))
        bonf = np.asarray(bonferroni_correction(raw))
        assert np.all(bonf >= holm - 1e-12)


def test_family_size_one_is_a_near_noop():
    """A family of size 1: Holm's multiplier is exactly 1, so the
    adjusted value equals the raw value (still capped at 1.0)."""
    adjusted = holm_bonferroni_correction([0.03])
    assert np.allclose(adjusted, [0.03], atol=1e-9)
    adjusted_bonf = bonferroni_correction([0.03])
    assert np.allclose(adjusted_bonf, [0.03], atol=1e-9)


def test_family_of_identical_pvalues():
    raw = [0.02] * 6
    adjusted = holm_bonferroni_correction(raw)
    # Holm: sorted multipliers are 6,5,4,3,2,1 -> 0.12,0.10,0.08,0.06,0.04,0.02
    # then running max from the start -> all become 0.12 (monotonicity).
    assert np.allclose(adjusted, [0.12] * 6, atol=1e-9)


def test_pvalue_exactly_at_conventional_threshold():
    raw = [0.05, 0.05, 0.05]
    adjusted = holm_bonferroni_correction(raw)
    assert np.all(np.asarray(adjusted) >= 0.05 - 1e-12)
    assert np.allclose(adjusted, [0.15, 0.15, 0.15], atol=1e-9)


def test_correction_output_capped_at_one():
    adjusted_holm = holm_bonferroni_correction([0.9, 0.95, 0.99])
    adjusted_bonf = bonferroni_correction([0.9, 0.95, 0.99])
    assert all(v <= 1.0 for v in adjusted_holm)
    assert all(v <= 1.0 for v in adjusted_bonf)


def test_family_size_matches_input_length():
    for m in (1, 2, 5, 10, 30):
        raw = RNG.uniform(0, 1, size=m).tolist()
        assert len(holm_bonferroni_correction(raw)) == m
        assert len(bonferroni_correction(raw)) == m


# ---------------------------------------------------------------------------
# Hypothesis test wrappers -- regression test against the real, independently
# recomputed n=30 GAT classical-vs-quantum comparison (Phase 04 report)
# ---------------------------------------------------------------------------


_N30_GAT_CLASSICAL_PR_AUC = [
    0.9002886556, 0.889010681, 0.8731148073, 0.8754838227, 0.8762009459, 0.7224357851, 0.9536542069, 0.7477837182,
    0.8997136547, 0.8859228915, 0.8071935004, 0.843303645, 0.8613916985, 0.7935321994, 0.7835515946, 0.8851274291,
    0.8025242409, 0.8468090264, 0.7840082045, 0.8632699001, 0.8515343641, 0.8942251607, 0.8776329289, 0.8382889558,
    0.8677573279, 0.7624544929, 0.8799886306, 0.8316576248, 0.8619154295, 0.8638736635,
]
_N30_GAT_QUANTUM_PR_AUC = [
    0.8478711775, 0.9251677873, 0.9439954828, 0.9526825397, 0.8734174933, 0.7484900461, 0.9442320929, 0.9283212925,
    0.8980862177, 0.9582511668, 0.8273032135, 0.9476880195, 0.9546314877, 0.8941935401, 0.8491604769, 0.8923741458,
    0.8716110985, 0.956329466, 0.7754198954, 0.9479086065, 0.7173277065, 0.9585767757, 0.9062708536, 0.887578334,
    0.9069382707, 0.9276612916, 0.8865280074, 0.8341455459, 0.8485772065, 0.9489737344,
]


def test_paired_t_test_reproduces_n30_gat_comparison():
    """Regression test locking in the exact values this project's n=30 GAT
    classical-vs-quantum comparison reproduces to -- resolving a
    previously untraceable provenance gap (no committed script existed
    for the p=0.0005/p=0.0004 figures in
    docs/phases/GAT_GCN_EXTENSION_PLAN.md; this independently recomputes
    them from the raw, still-on-disk per-seed artifacts, matching exactly;
    see docs/results/PHASE_04_MULTIPLE_COMPARISONS_EXPERIMENT_REPORT.md)."""
    stat, p = paired_t_test(_N30_GAT_CLASSICAL_PR_AUC, _N30_GAT_QUANTUM_PR_AUC)
    assert abs(stat - 3.8849815656914197) < 1e-9
    assert abs(p - 0.0005462297452901521) < 1e-9


def test_wilcoxon_reproduces_n30_gat_comparison():
    stat, p = wilcoxon_signed_rank(_N30_GAT_CLASSICAL_PR_AUC, _N30_GAT_QUANTUM_PR_AUC)
    assert abs(stat - 68.0) < 1e-9
    assert abs(p - 0.0003800932317972183) < 1e-9


def test_wilcoxon_matches_scipy_directly():
    from scipy import stats as scipy_stats
    a = RNG.normal(0.85, 0.05, size=20)
    b = a + RNG.normal(0.04, 0.01, size=20)
    stat, p = wilcoxon_signed_rank(a, b)
    expected = scipy_stats.wilcoxon(b, a)
    assert abs(stat - expected.statistic) < 1e-9
    assert abs(p - expected.pvalue) < 1e-9


def test_welch_t_test_matches_scipy_directly():
    from scipy import stats as scipy_stats
    a = RNG.normal(0.80, 0.05, size=15)
    b = RNG.normal(0.85, 0.07, size=18)
    stat, p = welch_t_test(a, b)
    expected = scipy_stats.ttest_ind(b, a, equal_var=False)
    assert abs(stat - expected.statistic) < 1e-9
    assert abs(p - expected.pvalue) < 1e-9
