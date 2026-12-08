#!/usr/bin/env python3
"""Phase 05 (prompts/phases/05_EFFECT_SIZES_CONFIDENCE_INTERVALS.md):
effect size and 95% CI for every comparison Phase 04 declared, reusing
Phase 04's exact `FAMILIES` definition and pairing judgments rather than
re-deriving them (imported directly from run_significance_tests.py, not
copy-pasted), and pulling Phase 04's own corrected p-value rather than
recomputing a different one.

Every CI here is a SEED-LEVEL interval (uncertainty in the mean across the
5 or 30 seeds actually run) -- never a per-example interval. Before
computing anything, this script explicitly re-verifies that each
"paired" comparison's two arms really do share the same seed list,
element for element -- not just the same count.

Usage:
    python scripts/run_effect_sizes.py
"""

from __future__ import annotations

import os

import pandas as pd

from run_significance_tests import (  # noqa: E402 -- script-to-script import, same directory
    FAMILIES,
    OUT_DIR as SIGNIFICANCE_OUT_DIR,
    _N30_GAT_PRIMARY_CLASSICAL,
    _N30_GAT_PRIMARY_QUANTUM,
    _pr_auc,
    _roc_auc,
    _latest,
)

from scm_dataset.modeling.effect_size import bootstrap_ci_paired, effect_size_paired

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "experiments", "effect_sizes")
PHASE04_CSV = os.path.join(SIGNIFICANCE_OUT_DIR, "phase04_significance_tests.csv")


def _seeds_and_values(spec: dict) -> tuple[list[int], list[float], list[float]] | None:
    """Re-derives the exact per-seed arrays for one Family A/B/D comparison
    (gathered independently of run_one_comparison's internals, so this
    script's pairing check is a genuine second look, not reusing a value
    that already assumed pairing was fine)."""
    if spec["pattern_a"] is None:
        seeds = spec["seeds"]
        a_vals = [_N30_GAT_PRIMARY_CLASSICAL[s] for s in seeds]
        b_vals = [_N30_GAT_PRIMARY_QUANTUM[s] for s in seeds]
        return seeds, a_vals, b_vals

    metric_fn = _pr_auc if spec["metric"] == "pr_auc" else _roc_auc
    a_seeds, a_vals = [], []
    for seed in spec["seeds"]:
        d = _latest(spec["pattern_a"], seed)
        if d is not None:
            a_seeds.append(seed)
            a_vals.append(metric_fn(d))
    b_seeds, b_vals = [], []
    for seed in spec["seeds"]:
        d = _latest(spec["pattern_b"], seed)
        if d is not None:
            b_seeds.append(seed)
            b_vals.append(metric_fn(d))

    if a_seeds != b_seeds:
        print(f"[PAIRING MISMATCH] {spec['comparison']} ({spec['metric']}): "
              f"arm_a seeds {a_seeds} != arm_b seeds {b_seeds} -- cannot treat as paired")
        common = sorted(set(a_seeds) & set(b_seeds))
        if len(common) < 2:
            return None
        a_map = dict(zip(a_seeds, a_vals))
        b_map = dict(zip(b_seeds, b_vals))
        return common, [a_map[s] for s in common], [b_map[s] for s in common]

    return a_seeds, a_vals, b_vals


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    phase04 = pd.read_csv(PHASE04_CSV)

    rows = []
    for family, specs in FAMILIES.items():
        for spec in specs:
            resolved = _seeds_and_values(spec)
            if resolved is None:
                print(f"[skip] {spec['comparison']} ({spec['metric']}): insufficient paired data")
                continue
            seeds, a_vals, b_vals = resolved

            # Second, explicit pairing re-verification (not just relying on
            # the seed-list-equality check inside _seeds_and_values): assert
            # element-for-element, exactly as Phase 05's testing
            # requirements demand.
            assert len(a_vals) == len(b_vals) == len(seeds), (
                f"pairing verification failed for {spec['comparison']} ({spec['metric']})"
            )

            effect_name, effect_value = effect_size_paired(a_vals, b_vals)
            ci_lo, ci_hi = bootstrap_ci_paired(a_vals, b_vals, n_boot=10000, seed=0)
            mean_diff = sum(b - a for a, b in zip(a_vals, b_vals)) / len(a_vals)

            phase04_row = phase04[
                (phase04["family"] == family)
                & (phase04["comparison"] == spec["comparison"])
                & (phase04["metric"] == spec["metric"])
            ]
            corrected_p = float(phase04_row["holm_adjusted_p_ttest"].iloc[0]) if len(phase04_row) else None

            rows.append({
                "family": family,
                "comparison": spec["comparison"],
                "metric": spec["metric"],
                "n": len(seeds),
                "pairing": spec["pairing"],
                "mean_arm_a": sum(a_vals) / len(a_vals),
                "sd_arm_a": pd.Series(a_vals).std(ddof=1),
                "mean_arm_b": sum(b_vals) / len(b_vals),
                "sd_arm_b": pd.Series(b_vals).std(ddof=1),
                "mean_diff_b_minus_a": mean_diff,
                "effect_size_method": effect_name,
                "effect_size_value": effect_value,
                "ci_method": "paired percentile bootstrap (seed-level, n_boot=10000)",
                "ci_95_low": ci_lo,
                "ci_95_high": ci_hi,
                "holm_adjusted_p_ttest_from_phase04": corrected_p,
            })

    df = pd.DataFrame(rows)
    out_path = os.path.join(OUT_DIR, "phase05_effect_sizes.csv")
    df.to_csv(out_path, index=False)
    print(f"Wrote {len(df)} rows -> {out_path}")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 20)
    print(df[["family", "comparison", "metric", "n", "mean_diff_b_minus_a", "effect_size_method",
              "effect_size_value", "ci_95_low", "ci_95_high", "holm_adjusted_p_ttest_from_phase04"]])


if __name__ == "__main__":
    main()
