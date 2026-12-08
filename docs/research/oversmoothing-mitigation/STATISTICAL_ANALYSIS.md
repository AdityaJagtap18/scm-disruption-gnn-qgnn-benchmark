# Statistical Analysis

**Not applicable yet.** This phase ran a single-seed (42) pilot — no
statistical test (paired t-test, Wilcoxon, Welch's t-test, bootstrap CI,
Holm-Bonferroni correction) is meaningful with n=1 per arm, and none is
reported here rather than computing one on a single pair of numbers and
implying it means something it doesn't.

## What's ready to use once multi-seed data exists

The project's existing, unmodified `modeling/significance.py` and
`modeling/effect_size.py` already implement everything this comparison
will need:

- `significance.welch_t_test(arm_a, arm_b)` — per-metric significance
  between baseline and residual seed-arrays.
- `significance.holm_bonferroni_correction(p_values)` — required once
  more than one mitigation technique is compared (multiple-comparison
  correction), per the task's explicit instruction.
- `effect_size.cohens_d_unpaired` / `bootstrap_ci_unpaired` — effect size
  and confidence intervals for the PR-AUC/effective-rank deltas.

These will be called directly (not reimplemented) once a ≥5-seed run of
`scripts/run_oversmoothing_mitigation_pilot.py` (or its successor) exists.
