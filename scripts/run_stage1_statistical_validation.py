#!/usr/bin/env python3
"""QGNN Research Validation master prompt, Stage 1: 30-seed statistical
validation. Pools seeds 42-46 (existing, read-only, never rerun) with
seeds 47-71 (newly trained this stage) for four arms
(classical_full, matched_classical, angle_quantum, amplitude_quantum)
across three encoders (GraphSAGE/GAT/GCN), and runs the declared
statistical comparisons: Amplitude-MatchedClassical,
Amplitude-FullClassical, Amplitude-Angle, per encoder (9 comparisons
total -- the predeclared family Holm correction is applied to).

Reads only already-saved `metrics.json`/`calibration.json` files; trains
nothing. Reuses `significance.py` (paired t-test, Wilcoxon, Holm
correction) and `effect_size.py` (Cohen's d/Hedges' g, bootstrap CI)
unchanged; adds only the paired permutation test
(`qgnn_research_validation/statistics.py`, new this stage).

Usage:
    python scripts/run_stage1_statistical_validation.py
"""

from __future__ import annotations

import glob
import json
import os

import numpy as np
import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "experiments", "qgnn_research_validation", "stage1_statistical_validation")
DOC_DIR = os.path.join(REPO_ROOT, "docs", "results", "qgnn_research_validation")

import sys
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from scm_dataset.modeling.significance import holm_bonferroni_correction, paired_t_test, wilcoxon_signed_rank  # noqa: E402
from scm_dataset.modeling.effect_size import bootstrap_ci_paired, effect_size_paired  # noqa: E402
from scm_dataset.modeling.qgnn_research_validation.statistics import paired_permutation_test  # noqa: E402

SEEDS = list(range(42, 72))  # 30 seeds
ENCODERS = ["hetero_graphsage", "gat", "gcn"]
ARMS = ["classical_full", "matched_classical", "angle_quantum", "amplitude_quantum"]

# (encoder, arm) -> (pattern for seeds 42-46, pattern for seeds 47-71).
# Latest-match-wins within each pattern, same convention used throughout.
RUN_PATTERNS = {
    ("hetero_graphsage", "classical_full"): (
        "experiments/classical_gnn/202611*_hetero_graphsage_seed{seed}",
        "experiments/classical_gnn/*_hetero_graphsage_seed{seed}",
    ),
    ("hetero_graphsage", "matched_classical"): (
        "experiments/qgnn_v4/20261116T*_primary_phase08_rerun_matched_classical_seed{seed}",
        "experiments/qgnn_v4/*_primary_ext_all_matched_classical_seed{seed}",
    ),
    ("hetero_graphsage", "angle_quantum"): (
        "experiments/qgnn_v4/20261116T*_primary_phase08_rerun_quantum_seed{seed}",
        "experiments/qgnn_v4/*_primary_ext_all_quantum_seed{seed}",
    ),
    ("hetero_graphsage", "amplitude_quantum"): (
        "experiments/quantum_encoding/results/*_primary_amplitude_seed{seed}",
        "experiments/quantum_encoding/results/*_primary_ext_all_amplitude_seed{seed}",
    ),
    ("gat", "classical_full"): (
        "experiments/classical_gnn/*_gat_seed{seed}",
        "experiments/classical_gnn/*_gat_seed{seed}",
    ),
    ("gat", "matched_classical"): (
        "experiments/qgnn_v4/20261030T04*_gat_primary_gat_matched_classical_seed{seed}",
        "experiments/qgnn_v4/*gat_primary_ext_all_gat_matched_classical_seed{seed}",
    ),
    ("gat", "angle_quantum"): (
        "experiments/qgnn_v4/20261030T04*_gat_primary_gat_quantum_seed{seed}",
        "experiments/qgnn_v4/*gat_primary_ext_all_gat_quantum_seed{seed}",
    ),
    ("gat", "amplitude_quantum"): (
        "experiments/quantum_encoding/results/*_primary_gat_amplitude_seed{seed}",
        "experiments/quantum_encoding/results/*_primary_ext_all_gat_amplitude_seed{seed}",
    ),
    ("gcn", "classical_full"): (
        "experiments/classical_gnn/*_gcn_seed{seed}",
        "experiments/classical_gnn/*_gcn_seed{seed}",
    ),
    ("gcn", "matched_classical"): (
        "experiments/qgnn_v4/20261030T04*_gcn_primary_gcn_matched_classical_seed{seed}",
        "experiments/qgnn_v4/*gcn_primary_ext_all_gcn_matched_classical_seed{seed}",
    ),
    ("gcn", "angle_quantum"): (
        "experiments/qgnn_v4/20261030T04*_gcn_primary_gcn_quantum_seed{seed}",
        "experiments/qgnn_v4/*gcn_primary_ext_all_gcn_quantum_seed{seed}",
    ),
    ("gcn", "amplitude_quantum"): (
        "experiments/quantum_encoding/results/*_primary_gcn_amplitude_seed{seed}",
        "experiments/quantum_encoding/results/*_primary_ext_all_gcn_amplitude_seed{seed}",
    ),
}

METRICS = ["pr_auc", "roc_auc", "accuracy", "precision", "recall", "f1", "brier_score"]

COMPARISONS = [
    ("amplitude_quantum", "matched_classical"),
    ("amplitude_quantum", "classical_full"),
    ("amplitude_quantum", "angle_quantum"),
]


def _latest(pattern: str) -> str | None:
    matches = sorted(glob.glob(os.path.join(REPO_ROOT, pattern)))
    if "hetero_graphsage" in pattern and "gat" not in pattern and "gcn" not in pattern:
        matches = [m for m in matches if "seed44_seed" not in m]
    return matches[-1] if matches else None


def _run_dir(encoder: str, arm: str, seed: int) -> str:
    pattern_5seed, pattern_25seed = RUN_PATTERNS[(encoder, arm)]
    pattern = pattern_5seed if seed <= 46 else pattern_25seed
    run_dir = _latest(pattern.format(seed=seed))
    if run_dir is None:
        raise FileNotFoundError(f"no run found: encoder={encoder} arm={arm} seed={seed} pattern={pattern}")
    return run_dir


def load_per_seed_dataframe() -> pd.DataFrame:
    rows = []
    for encoder in ENCODERS:
        for arm in ARMS:
            for seed in SEEDS:
                run_dir = _run_dir(encoder, arm, seed)
                m = json.load(open(os.path.join(run_dir, "metrics.json")))["by_split"]["test"]
                cal_path = os.path.join(run_dir, "calibration.json")
                ece = None
                if os.path.exists(cal_path):
                    cal = json.load(open(cal_path))
                    cal_test = cal.get("test", cal)
                    ece = cal_test.get("expected_calibration_error")
                row = {"encoder": encoder, "arm": arm, "seed": seed, "run_dir": os.path.relpath(run_dir, REPO_ROOT),
                       "expected_calibration_error": ece}
                for metric in METRICS:
                    row[metric] = m.get(metric)
                rows.append(row)
    return pd.DataFrame(rows)


def run_statistical_tests(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for encoder in ENCODERS:
        for arm_b, arm_a in COMPARISONS:  # arm_b - arm_a, e.g. amplitude - matched_classical
            sub = df[df["encoder"] == encoder]
            a = sub[sub["arm"] == arm_a].sort_values("seed")["pr_auc"].values
            b = sub[sub["arm"] == arm_b].sort_values("seed")["pr_auc"].values
            seeds_a = sub[sub["arm"] == arm_a].sort_values("seed")["seed"].values
            seeds_b = sub[sub["arm"] == arm_b].sort_values("seed")["seed"].values
            assert np.array_equal(seeds_a, seeds_b), f"seed misalignment: {encoder} {arm_a} vs {arm_b}"
            assert len(a) == 30, f"expected 30 pairs, got {len(a)} for {encoder} {arm_a} vs {arm_b}"

            perm = paired_permutation_test(a, b, n_permutations=10000, seed=0)
            wilcoxon_stat, wilcoxon_p = wilcoxon_signed_rank(a, b)
            t_stat, t_p = paired_t_test(a, b)
            effect_name, effect_value = effect_size_paired(a, b)
            ci_lo, ci_hi = bootstrap_ci_paired(a, b, n_boot=10000, seed=0)

            rows.append({
                "encoder": encoder, "comparison": f"{arm_b}_minus_{arm_a}",
                "n_pairs": len(a), "mean_diff": float(np.mean(b - a)), "median_diff": float(np.median(b - a)),
                "std_diff": float(np.std(b - a, ddof=1)),
                "permutation_p_raw": perm["p_value"],
                "wilcoxon_statistic": wilcoxon_stat, "wilcoxon_p_raw": wilcoxon_p,
                "t_statistic": t_stat, "t_p_raw": t_p,
                "effect_size_name": effect_name, "effect_size_value": effect_value,
                "bootstrap_ci_95_lo": ci_lo, "bootstrap_ci_95_hi": ci_hi,
            })

    result_df = pd.DataFrame(rows)
    # Holm correction applied PER TEST TYPE, each over the full predeclared
    # family of 9 (3 encoders x 3 comparisons) -- never globally mixed
    # across test types, mirroring Phase 04's own "correction applied per
    # family" convention.
    result_df["permutation_p_holm"] = holm_bonferroni_correction(result_df["permutation_p_raw"].values)
    result_df["wilcoxon_p_holm"] = holm_bonferroni_correction(result_df["wilcoxon_p_raw"].values)
    result_df["t_p_holm"] = holm_bonferroni_correction(result_df["t_p_raw"].values)
    return result_df


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)

    print("Loading per-seed data for all encoder/arm/seed combinations...")
    per_seed_df = load_per_seed_dataframe()
    assert len(per_seed_df) == len(ENCODERS) * len(ARMS) * len(SEEDS), "incomplete per-seed data"
    per_seed_path = os.path.join(OUT_DIR, "per_seed_metrics.csv")
    per_seed_df.to_csv(per_seed_path, index=False)
    print(f"Wrote {len(per_seed_df)} rows -> {per_seed_path}")

    print("\nRunning statistical tests...")
    stats_df = run_statistical_tests(per_seed_df)
    stats_path = os.path.join(DOC_DIR, "STATISTICAL_RESULTS.csv")
    stats_df.to_csv(stats_path, index=False)
    print(f"Wrote {len(stats_df)} rows -> {stats_path}")
    print(stats_df[["encoder", "comparison", "mean_diff", "permutation_p_holm", "wilcoxon_p_holm", "t_p_holm", "effect_size_value"]].to_string(index=False))

    # Paired seed-level differences (for plotting/inspection)
    diff_rows = []
    for encoder in ENCODERS:
        for arm_b, arm_a in COMPARISONS:
            sub = df_sub = per_seed_df[per_seed_df["encoder"] == encoder]
            a = sub[sub["arm"] == arm_a].sort_values("seed").reset_index(drop=True)
            b = sub[sub["arm"] == arm_b].sort_values("seed").reset_index(drop=True)
            for i in range(len(a)):
                diff_rows.append({"encoder": encoder, "comparison": f"{arm_b}_minus_{arm_a}",
                                   "seed": int(a.loc[i, "seed"]), "pr_auc_diff": float(b.loc[i, "pr_auc"] - a.loc[i, "pr_auc"])})
    diffs_df = pd.DataFrame(diff_rows)
    diffs_path = os.path.join(DOC_DIR, "PAIRED_SEED_DIFFERENCES.csv")
    diffs_df.to_csv(diffs_path, index=False)
    print(f"\nWrote {len(diffs_df)} rows -> {diffs_path}")

    # Mean/median/CI summary per encoder/arm (all metrics)
    summary_rows = []
    for encoder in ENCODERS:
        for arm in ARMS:
            sub = per_seed_df[(per_seed_df["encoder"] == encoder) & (per_seed_df["arm"] == arm)]
            row = {"encoder": encoder, "arm": arm, "n": len(sub)}
            for metric in METRICS + ["expected_calibration_error"]:
                vals = sub[metric].dropna().values
                if len(vals):
                    row[f"{metric}_mean"] = float(np.mean(vals))
                    row[f"{metric}_std"] = float(np.std(vals, ddof=1))
                    row[f"{metric}_median"] = float(np.median(vals))
                    if metric == "pr_auc":
                        # Reuses bootstrap_ci_paired (tested, existing)
                        # against a zero array so "b - a" IS "vals" itself
                        # -- a single-sample 95% bootstrap CI without a
                        # second, redundant bootstrap implementation.
                        ci_lo, ci_hi = bootstrap_ci_paired(np.zeros_like(vals), vals, n_boot=10000, seed=0)
                        row["pr_auc_bootstrap_ci_95_lo"] = ci_lo
                        row["pr_auc_bootstrap_ci_95_hi"] = ci_hi
            summary_rows.append(row)
    ci_path = os.path.join(DOC_DIR, "CONFIDENCE_INTERVALS.csv")
    pd.DataFrame(summary_rows).to_csv(ci_path, index=False)
    print(f"Wrote summary -> {ci_path}")


if __name__ == "__main__":
    main()
