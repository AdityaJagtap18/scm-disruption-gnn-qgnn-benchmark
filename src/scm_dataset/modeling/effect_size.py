"""Effect sizes and confidence intervals (prompts/phases/05_EFFECT_SIZES_CONFIDENCE_INTERVALS.md).

Every comparison this project has made is seed-level: the uncertainty
these functions quantify is "how much does this architecture's
performance vary across random seeds," never "how much does one model's
prediction vary across individual examples" -- that second, different
kind of uncertainty would need a per-example bootstrap over a single
run's test predictions, which no function here computes. Callers must
state explicitly which kind of interval they are reporting.
"""

from __future__ import annotations

import numpy as np


def cohens_d_paired(arm_a, arm_b) -> float:
    """Paired Cohen's d: mean(b - a) / std(b - a), sample std (ddof=1).
    Undefined (returns None) if the differences have zero variance."""
    a = np.asarray(arm_a, dtype=float)
    b = np.asarray(arm_b, dtype=float)
    diffs = b - a
    sd = np.std(diffs, ddof=1)
    if sd == 0:
        return None
    return float(np.mean(diffs) / sd)


def hedges_g_correction_factor(n: int) -> float:
    """Small-sample bias-correction factor J for converting a paired
    Cohen's d (n = number of pairs, df = n-1) into Hedges' g:
    J = 1 - 3/(4*df - 1). Applied whenever n < 20, per standard practice
    (the correction's effect is negligible for larger samples)."""
    df = n - 1
    return 1 - 3 / (4 * df - 1)


def hedges_g_paired(arm_a, arm_b) -> float | None:
    d = cohens_d_paired(arm_a, arm_b)
    if d is None:
        return None
    n = len(np.asarray(arm_a))
    return float(d * hedges_g_correction_factor(n))


def effect_size_paired(arm_a, arm_b) -> tuple[str, float | None]:
    """Returns (`"hedges_g"` | `"cohens_d"`, value): Hedges' g for n<20
    (the small-sample-corrected estimator), plain Cohen's d otherwise."""
    n = len(np.asarray(arm_a))
    if n < 20:
        return "hedges_g", hedges_g_paired(arm_a, arm_b)
    return "cohens_d", cohens_d_paired(arm_a, arm_b)


def cohens_d_unpaired(arm_a, arm_b) -> float | None:
    """Unpaired Cohen's d with pooled standard deviation."""
    a = np.asarray(arm_a, dtype=float)
    b = np.asarray(arm_b, dtype=float)
    n_a, n_b = len(a), len(b)
    var_a, var_b = np.var(a, ddof=1), np.var(b, ddof=1)
    pooled_sd = np.sqrt(((n_a - 1) * var_a + (n_b - 1) * var_b) / (n_a + n_b - 2))
    if pooled_sd == 0:
        return None
    return float((np.mean(b) - np.mean(a)) / pooled_sd)


def cliffs_delta(arm_a, arm_b) -> float:
    """Non-parametric effect size (Cliff 1993): P(b > a) - P(b < a) over
    all pairwise comparisons between the two (not necessarily paired)
    samples. Bounded in [-1, 1]. Does not assume normality -- the
    alternative this module's docstring points to when that assumption is
    doubtful, which it generally is at n=5."""
    a = np.asarray(arm_a, dtype=float)
    b = np.asarray(arm_b, dtype=float)
    greater = sum(1 for bv in b for av in a if bv > av)
    less = sum(1 for bv in b for av in a if bv < av)
    return float((greater - less) / (len(a) * len(b)))


def bootstrap_ci_paired(arm_a, arm_b, n_boot: int = 10000, ci: float = 0.95, seed: int = 0) -> tuple[float, float]:
    """Percentile bootstrap CI for the mean paired difference `b - a`:
    resamples PAIR INDICES with replacement (preserving each pair's a/b
    correspondence), recomputes the mean difference each time. This is a
    seed-level CI (uncertainty in the mean across the 5 or 30 seeds
    actually run), not a per-example CI."""
    a = np.asarray(arm_a, dtype=float)
    b = np.asarray(arm_b, dtype=float)
    n = len(a)
    rng = np.random.default_rng(seed)
    diffs = b - a
    boot_means = np.empty(n_boot)
    for i in range(n_boot):
        idx = rng.integers(0, n, size=n)
        boot_means[i] = diffs[idx].mean()
    alpha = (1 - ci) / 2
    lo, hi = np.quantile(boot_means, [alpha, 1 - alpha])
    return float(lo), float(hi)


def median_iqr(values) -> dict:
    """Median and interquartile range (Q1, Q3, IQR) for a single array,
    using numpy's default linear-interpolation quantile method. A robust
    alternative to mean/std -- added for Phase 08's Workstream B, which
    asks for median/IQR alongside the mean/std already reported in
    Phases 04-05."""
    v = np.asarray(values, dtype=float)
    q1, median, q3 = np.quantile(v, [0.25, 0.5, 0.75])
    return {"median": float(median), "q1": float(q1), "q3": float(q3), "iqr": float(q3 - q1)}


def paired_median_iqr(arm_a, arm_b) -> dict:
    """Median/IQR for each arm individually and for the paired
    differences `b - a`."""
    a = np.asarray(arm_a, dtype=float)
    b = np.asarray(arm_b, dtype=float)
    return {"arm_a": median_iqr(a), "arm_b": median_iqr(b), "diff": median_iqr(b - a)}


def jackknife_mean_diff_sensitivity(arm_a, arm_b) -> dict:
    """Leave-one-out (jackknife) outlier-sensitivity check on the paired
    mean difference `mean(b - a)`: recomputes the mean difference with
    each seed held out in turn, one at a time. Reports the full-sample
    value, every leave-one-out value (indexed the same way as the input
    arrays -- the caller maps index back to its seed), the largest
    absolute deviation any single held-out seed causes, which index that
    is, and whether removing any single seed flips the sign of the mean
    difference (a strong instability signal at small n)."""
    a = np.asarray(arm_a, dtype=float)
    b = np.asarray(arm_b, dtype=float)
    diffs = b - a
    n = len(diffs)
    full_value = float(diffs.mean())
    loo_values = []
    for i in range(n):
        mask = np.ones(n, dtype=bool)
        mask[i] = False
        loo_values.append(float(diffs[mask].mean()))
    loo_values = np.array(loo_values)
    deviations = np.abs(loo_values - full_value)
    most_influential_index = int(np.argmax(deviations))
    sign_flip = bool(full_value != 0 and np.any(np.sign(loo_values) != np.sign(full_value)))
    return {
        "full_sample_mean_diff": full_value,
        "leave_one_out_values": loo_values.tolist(),
        "max_abs_deviation": float(deviations.max()),
        "most_influential_index": most_influential_index,
        "sign_flips_when_any_single_seed_removed": sign_flip,
    }


def bootstrap_ci_unpaired(arm_a, arm_b, n_boot: int = 10000, ci: float = 0.95, seed: int = 0) -> tuple[float, float]:
    """Percentile bootstrap CI for the mean difference of two
    INDEPENDENTLY resampled groups (each resampled on its own, not
    pair-preserving)."""
    a = np.asarray(arm_a, dtype=float)
    b = np.asarray(arm_b, dtype=float)
    rng = np.random.default_rng(seed)
    boot_diffs = np.empty(n_boot)
    for i in range(n_boot):
        a_sample = a[rng.integers(0, len(a), size=len(a))]
        b_sample = b[rng.integers(0, len(b), size=len(b))]
        boot_diffs[i] = b_sample.mean() - a_sample.mean()
    alpha = (1 - ci) / 2
    lo, hi = np.quantile(boot_diffs, [alpha, 1 - alpha])
    return float(lo), float(hi)
