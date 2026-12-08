#!/usr/bin/env python3
"""QGNN Research Validation master prompt, Stage 5: statistical
comparison of amplitude encoding against matched-classical and angle
encoding, within each rolling-origin split, all three encoders, n=5
seeds (NOT 30 -- a documented power limitation, per the master prompt's
own "if additional temporal windows have limited data, document the
statistical power limitations and do not silently reduce seed counts"
instruction; the reduction itself was approved explicitly before this
stage's training began, given GAT's otherwise-prohibitive compute cost).

Usage:
    python scripts/run_stage5_statistical_analysis.py
"""

from __future__ import annotations

import glob
import json
import os
import sys

import numpy as np
import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC_DIR = os.path.join(REPO_ROOT, "docs", "results", "qgnn_research_validation")
STAGE5_DIR = os.path.join(REPO_ROOT, "experiments", "qgnn_research_validation", "stage5_temporal_generalization")
STAGE1_DATA = os.path.join(REPO_ROOT, "experiments", "qgnn_research_validation", "stage1_statistical_validation", "per_seed_metrics.csv")

sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
from scm_dataset.modeling.significance import holm_bonferroni_correction, paired_t_test, wilcoxon_signed_rank  # noqa: E402
from scm_dataset.modeling.effect_size import effect_size_paired  # noqa: E402
from scm_dataset.modeling.qgnn_research_validation.statistics import paired_permutation_test  # noqa: E402

ENCODERS = ["hetero_graphsage", "gat", "gcn"]
ENCODER_TAGS = {"hetero_graphsage": "", "gat": "_gat", "gcn": "_gcn"}
ARMS = ["classical_full", "matched_classical", "angle_quantum", "amplitude_quantum"]
ROLLING_SPLITS = ["rolling1", "rolling2"]
SEEDS = [42, 43, 44, 45, 46]
COMPARISONS = [("amplitude_quantum", "matched_classical"), ("amplitude_quantum", "angle_quantum")]


def load_rolling_pr_auc(rolling: str, encoder: str, arm: str) -> np.ndarray:
    tag = ENCODER_TAGS[encoder]
    values = []
    for seed in SEEDS:
        matches = sorted(glob.glob(os.path.join(STAGE5_DIR, f"*{rolling}{tag}_{arm}_seed{seed}")))
        assert len(matches) == 1, f"expected 1 match for {rolling}/{encoder}/{arm}/seed{seed}, got {matches}"
        m = json.load(open(os.path.join(matches[0], "metrics.json")))["by_split"]["test"]
        values.append(m["pr_auc"])
    return np.array(values)


def load_primary_split_pr_auc_at_matching_seeds(encoder: str, arm: str) -> np.ndarray:
    """The primary split's own 5-seed (42-46) PR-AUC, for a side-by-side
    comparison against the rolling splits at the SAME seed count (never
    comparing a 30-seed number against a 5-seed one as though they were
    equally powered)."""
    stage1 = pd.read_csv(STAGE1_DATA)
    sub = stage1[(stage1["encoder"] == encoder) & (stage1["arm"] == arm) & (stage1["seed"].isin(SEEDS))]
    return sub.sort_values("seed")["pr_auc"].values


def main() -> None:
    # 1. Consolidated per-rolling-split, per-encoder, per-arm summary, alongside the primary split's own 5-seed figures.
    summary_rows = []
    for encoder in ENCODERS:
        for arm in ARMS:
            row = {"encoder": encoder, "arm": arm}
            primary_vals = load_primary_split_pr_auc_at_matching_seeds(encoder, arm)
            row["primary_5seed_mean"] = float(np.mean(primary_vals))
            row["primary_5seed_std"] = float(np.std(primary_vals))
            for rolling in ROLLING_SPLITS:
                vals = load_rolling_pr_auc(rolling, encoder, arm)
                row[f"{rolling}_mean"] = float(np.mean(vals))
                row[f"{rolling}_std"] = float(np.std(vals))
            summary_rows.append(row)
    summary_df = pd.DataFrame(summary_rows)
    summary_path = os.path.join(DOC_DIR, "TEMPORAL_GENERALIZATION_RESULTS.csv")
    summary_df.to_csv(summary_path, index=False)
    print(f"Wrote {len(summary_df)} rows -> {summary_path}")

    # 2. Statistical tests within each rolling split (n=5), same battery as Stage 1, own Holm family.
    test_rows = []
    for rolling in ROLLING_SPLITS:
        for encoder in ENCODERS:
            for arm_b, arm_a in COMPARISONS:
                a = load_rolling_pr_auc(rolling, encoder, arm_a)
                b = load_rolling_pr_auc(rolling, encoder, arm_b)
                perm = paired_permutation_test(a, b, n_permutations=10000, seed=0)
                wilcoxon_stat, wilcoxon_p = wilcoxon_signed_rank(a, b)
                t_stat, t_p = paired_t_test(a, b)
                effect_name, effect_value = effect_size_paired(a, b)
                test_rows.append({
                    "rolling_split": rolling, "encoder": encoder, "comparison": f"{arm_b}_minus_{arm_a}",
                    "n_pairs": len(a), "mean_diff": float(np.mean(b - a)),
                    "permutation_p_raw": perm["p_value"], "wilcoxon_p_raw": wilcoxon_p, "t_p_raw": t_p,
                    "effect_size_name": effect_name, "effect_size_value": effect_value,
                })
    test_df = pd.DataFrame(test_rows)
    test_df["permutation_p_holm"] = holm_bonferroni_correction(test_df["permutation_p_raw"].values)
    test_df["wilcoxon_p_holm"] = holm_bonferroni_correction(test_df["wilcoxon_p_raw"].values)
    test_df["t_p_holm"] = holm_bonferroni_correction(test_df["t_p_raw"].values)

    out_path = os.path.join(DOC_DIR, "TEMPORAL_GENERALIZATION_STATISTICAL_TESTS.csv")
    test_df.to_csv(out_path, index=False)
    print(f"Wrote {len(test_df)} rows -> {out_path}")
    print(test_df[["rolling_split", "encoder", "comparison", "n_pairs", "mean_diff",
                    "permutation_p_holm", "wilcoxon_p_holm", "t_p_holm", "effect_size_value"]].to_string(index=False))


if __name__ == "__main__":
    main()
