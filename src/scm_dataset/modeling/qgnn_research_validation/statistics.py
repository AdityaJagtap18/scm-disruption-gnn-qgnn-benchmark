"""New statistical primitive for the QGNN Research Validation master
prompt's Stage 1: a paired (sign-flip) permutation test. Every other
test Stage 1 needs (paired t-test, Wilcoxon signed-rank, Holm-Bonferroni
correction, Hedges'/Cohen's effect size, paired bootstrap CI) already
exists, tested, in `significance.py`/`effect_size.py` and is reused
unchanged -- this module adds only the one test that was missing, in
its own new, isolated package, per this project's standing practice of
never modifying existing, already-validated modules to add a new,
unrelated function."""

from __future__ import annotations

import numpy as np


def paired_permutation_test(arm_a, arm_b, n_permutations: int = 10000, seed: int = 0) -> dict:
    """Paired sign-flip permutation test for `mean(b - a)`. Under the
    null hypothesis (no systematic difference between the paired arms),
    the sign of each pair's difference is exchangeable -- so the null
    distribution of the mean difference is built by independently
    flipping each pair's difference's sign with probability 0.5,
    `n_permutations` times, and comparing the observed mean difference's
    magnitude against that distribution (two-sided test).

    Returns the observed mean difference, the two-sided p-value
    (fraction of permuted statistics at least as extreme as observed,
    with the standard +1/+1 continuity correction so a p-value of
    exactly 0 is never reported from a finite number of permutations),
    and `n_permutations` for the record."""
    a = np.asarray(arm_a, dtype=float)
    b = np.asarray(arm_b, dtype=float)
    if len(a) != len(b):
        raise ValueError(f"arm_a (n={len(a)}) and arm_b (n={len(b)}) must be the same length and paired")
    diffs = b - a
    observed = float(diffs.mean())

    rng = np.random.default_rng(seed)
    n = len(diffs)
    signs = rng.choice([-1.0, 1.0], size=(n_permutations, n))
    permuted_means = (signs * diffs).mean(axis=1)

    extreme_count = int(np.sum(np.abs(permuted_means) >= abs(observed) - 1e-12))
    p_value = (extreme_count + 1) / (n_permutations + 1)

    return {
        "observed_mean_diff": observed,
        "p_value": float(p_value),
        "n_permutations": n_permutations,
        "n_pairs": n,
    }
