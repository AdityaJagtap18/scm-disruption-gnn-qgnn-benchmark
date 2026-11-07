"""Statistical significance testing and multiple-comparisons correction
(prompts/phases/04_MULTIPLE_COMPARISONS.md). Confirmed by Phase 00's audit
to not exist anywhere in this repo before this module -- every prior
multi-seed comparison in this project was mean +/- std only
(`docs/results/QGNN_V4_LIMITATIONS.md` explicitly states this).

Hypothesis tests wrap scipy.stats directly rather than reimplementing
them. Holm-Bonferroni/Bonferroni are implemented directly (not via
`statsmodels`, which this project does not otherwise depend on, to avoid
an unnecessary new dependency for two short, independently-verifiable
algorithms) -- both are validated against hand-computed reference examples
in `tests/test_significance.py`.
"""

from __future__ import annotations

import numpy as np
from scipy import stats as _scipy_stats


def paired_t_test(arm_a, arm_b) -> tuple[float, float]:
    """Paired (related-samples) t-test, `arm_b - arm_a`. Wraps
    `scipy.stats.ttest_rel`. Caller is responsible for confirming the two
    arrays are genuinely seed-paired (same seed index in both arrays) --
    this function only computes the test, it does not verify pairing."""
    a = np.asarray(arm_a, dtype=float)
    b = np.asarray(arm_b, dtype=float)
    result = _scipy_stats.ttest_rel(b, a)
    return float(result.statistic), float(result.pvalue)


def wilcoxon_signed_rank(arm_a, arm_b) -> tuple[float, float]:
    """Wilcoxon signed-rank test (non-parametric paired alternative to the
    t-test), `arm_b - arm_a`. Wraps `scipy.stats.wilcoxon`."""
    a = np.asarray(arm_a, dtype=float)
    b = np.asarray(arm_b, dtype=float)
    result = _scipy_stats.wilcoxon(b, a)
    return float(result.statistic), float(result.pvalue)


def welch_t_test(arm_a, arm_b) -> tuple[float, float]:
    """Welch's unpaired t-test (unequal variance), for comparisons where
    no legitimate pairing exists between the two arms. Wraps
    `scipy.stats.ttest_ind(equal_var=False)`."""
    a = np.asarray(arm_a, dtype=float)
    b = np.asarray(arm_b, dtype=float)
    result = _scipy_stats.ttest_ind(b, a, equal_var=False)
    return float(result.statistic), float(result.pvalue)


def holm_bonferroni_correction(p_values) -> list[float]:
    """Holm (1979) step-down correction. Returns adjusted p-values in the
    SAME order as the input `p_values` (not sorted) -- each adjusted value
    corresponds to the raw value at the same index.

    Algorithm: sort ascending, adjusted_(i) = raw_(i) * (m - i + 1) for
    1-indexed i, then enforce monotonicity (adjusted values must be
    non-decreasing along the sorted order) by taking a running maximum,
    then cap at 1.0, then map back to the original index order."""
    p = np.asarray(p_values, dtype=float)
    m = len(p)
    order = np.argsort(p)
    sorted_p = p[order]
    multipliers = np.arange(m, 0, -1)  # m, m-1, ..., 1
    raw_adjusted = sorted_p * multipliers
    monotone_adjusted = np.maximum.accumulate(raw_adjusted)
    capped = np.minimum(monotone_adjusted, 1.0)

    result = np.empty(m, dtype=float)
    result[order] = capped
    return result.tolist()


def bonferroni_correction(p_values) -> list[float]:
    """Classic (single-step) Bonferroni correction: each p-value
    multiplied by the family size, capped at 1.0. More conservative than
    Holm-Bonferroni (every adjusted value here is >= the corresponding
    Holm-adjusted value) -- included as the conventional reference point,
    not the primary method."""
    p = np.asarray(p_values, dtype=float)
    m = len(p)
    return np.minimum(p * m, 1.0).tolist()
