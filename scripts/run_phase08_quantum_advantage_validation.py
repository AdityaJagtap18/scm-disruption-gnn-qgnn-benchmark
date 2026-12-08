#!/usr/bin/env python3
"""Phase 08 (quantum advantage validation, approved scope: Workstreams B
and C plus the GraphSAGE primary-split rerun). Reuses Phase 04's
`FAMILIES` declaration and Phase 05's effect-size/CI methodology directly
-- adds median/IQR and jackknife outlier-sensitivity on top, and a new,
explicitly separate analysis of the newly-reconfirmed GraphSAGE
primary-split classical-vs-quantum pair. Does NOT retroactively modify
Phase 04's Family A correction (that family's artifact is preserved
exactly as computed); the GraphSAGE comparison is reported on its own,
with a note on what a future, explicit re-declaration of that family
would require.

Reads only already-saved `predictions.csv`/`metrics.json` files (plus the
new Phase 08 GraphSAGE rerun, already executed and saved under
`experiments/qgnn_v4/202611*_primary_phase08_rerun_*`). Never retrains or
modifies any model.

Usage:
    python scripts/run_phase08_quantum_advantage_validation.py
"""

from __future__ import annotations

import glob
import json
import os

import pandas as pd

from run_significance_tests import (  # noqa: E402 -- script-to-script import, same directory
    FAMILIES,
    _N30_GAT_PRIMARY_CLASSICAL,
    _N30_GAT_PRIMARY_QUANTUM,
    _latest,
    _pr_auc,
)

from scm_dataset.modeling.effect_size import (
    bootstrap_ci_paired,
    effect_size_paired,
    jackknife_mean_diff_sensitivity,
    paired_median_iqr,
)
from scm_dataset.modeling.significance import (
    bonferroni_correction,
    holm_bonferroni_correction,
    paired_t_test,
    wilcoxon_signed_rank,
)

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QGNN_V4_DIR = os.path.join(REPO_ROOT, "experiments", "qgnn_v4")
OUT_DIR = os.path.join(REPO_ROOT, "experiments", "phase08")
SEEDS_5 = [42, 43, 44, 45, 46]


def _gather_5seed(pattern_a: str, pattern_b: str) -> tuple[list[int], list[float], list[float]]:
    a_map, b_map = {}, {}
    for seed in SEEDS_5:
        da = _latest(pattern_a, seed)
        db = _latest(pattern_b, seed)
        if da is not None:
            a_map[seed] = _pr_auc(da)
        if db is not None:
            b_map[seed] = _pr_auc(db)
    seeds = sorted(set(a_map) & set(b_map))
    return seeds, [a_map[s] for s in seeds], [b_map[s] for s in seeds]


def full_analysis(seeds, a_vals, b_vals, label: str) -> dict:
    t_stat, t_p = paired_t_test(a_vals, b_vals)
    w_stat, w_p = wilcoxon_signed_rank(a_vals, b_vals)
    effect_name, effect_value = effect_size_paired(a_vals, b_vals)
    ci_lo, ci_hi = bootstrap_ci_paired(a_vals, b_vals, n_boot=10000, seed=0)
    med_iqr = paired_median_iqr(a_vals, b_vals)
    jk = jackknife_mean_diff_sensitivity(a_vals, b_vals)
    return {
        "label": label,
        "seeds": seeds,
        "n": len(seeds),
        "mean_a": sum(a_vals) / len(a_vals),
        "mean_b": sum(b_vals) / len(b_vals),
        "mean_diff": sum(b - a for a, b in zip(a_vals, b_vals)) / len(a_vals),
        "median_a": med_iqr["arm_a"]["median"], "iqr_a": med_iqr["arm_a"]["iqr"],
        "median_b": med_iqr["arm_b"]["median"], "iqr_b": med_iqr["arm_b"]["iqr"],
        "median_diff": med_iqr["diff"]["median"], "iqr_diff": med_iqr["diff"]["iqr"],
        "raw_p_ttest": t_p, "raw_p_wilcoxon": w_p,
        "effect_size_method": effect_name, "effect_size_value": effect_value,
        "ci_95_low": ci_lo, "ci_95_high": ci_hi,
        "jackknife_max_abs_deviation": jk["max_abs_deviation"],
        "jackknife_most_influential_seed": seeds[jk["most_influential_index"]],
        "jackknife_sign_flip": jk["sign_flips_when_any_single_seed_removed"],
    }


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = []

    # --- GAT/GCN 5-seed primary (Family A, reusing Phase 04's own patterns) ---
    for spec in FAMILIES["A_rq2_classical_vs_quantum_primary_standard5seed"]:
        if spec["metric"] != "pr_auc":
            continue  # Workstream B/C scope: PR-AUC only, matching the master-prompt tables
        seeds, a_vals, b_vals = _gather_5seed(spec["pattern_a"], spec["pattern_b"])
        result = full_analysis(seeds, a_vals, b_vals, spec["comparison"])
        result["source_family"] = "Phase 04 Family A (reused, not recomputed for correction)"
        rows.append(result)

    # --- GAT n=30 extended (Family C) ---
    seeds_30 = sorted(_N30_GAT_PRIMARY_CLASSICAL)
    a30 = [_N30_GAT_PRIMARY_CLASSICAL[s] for s in seeds_30]
    b30 = [_N30_GAT_PRIMARY_QUANTUM[s] for s in seeds_30]
    result30 = full_analysis(seeds_30, a30, b30, "GAT: matched-classical vs quantum (primary, extended n=30)")
    result30["source_family"] = "Phase 04 Family C (reused, not recomputed for correction)"
    rows.append(result30)

    # --- GraphSAGE 5-seed primary (NEW this phase, Phase 08 rerun) ---
    gs_pattern_a = os.path.join(QGNN_V4_DIR, "202611*_primary_phase08_rerun_matched_classical_seed{seed}")
    gs_pattern_b = os.path.join(QGNN_V4_DIR, "202611*_primary_phase08_rerun_quantum_seed{seed}")
    seeds_gs, a_gs, b_gs = _gather_5seed(gs_pattern_a, gs_pattern_b)
    result_gs = full_analysis(seeds_gs, a_gs, b_gs, "GraphSAGE: matched-classical vs quantum (primary) [NEW, Phase 08]")
    result_gs["source_family"] = "NEW -- not part of any Phase 04 family; reported standalone (family size 1), not merged into Family A"
    rows.append(result_gs)

    df = pd.DataFrame(rows)
    out_path = os.path.join(OUT_DIR, "phase08_statistical_validation.csv")
    df.to_csv(out_path, index=False)

    # Holm/Bonferroni for the standalone GraphSAGE row only (family size 1 -> no-op, reported for completeness)
    gs_idx = df[df["label"].str.contains("GraphSAGE")].index[0]
    df.loc[gs_idx, "holm_adjusted_p_ttest_standalone"] = holm_bonferroni_correction([df.loc[gs_idx, "raw_p_ttest"]])[0]
    df.loc[gs_idx, "bonferroni_adjusted_p_ttest_standalone"] = bonferroni_correction([df.loc[gs_idx, "raw_p_ttest"]])[0]
    df.to_csv(out_path, index=False)

    print(f"Wrote {len(df)} rows -> {out_path}")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    print(df[["label", "n", "mean_diff", "median_diff", "effect_size_method", "effect_size_value",
              "raw_p_ttest", "jackknife_max_abs_deviation", "jackknife_sign_flip", "source_family"]])


if __name__ == "__main__":
    main()
