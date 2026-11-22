#!/usr/bin/env python3
"""QGNN Research Validation master prompt, Stage 2: statistical
comparison of the parameter-matched nonlinear classical control against
its corresponding quantum arm (nonlinear3_h1/h2 vs. amplitude_quantum;
nonlinear6_h2 vs. angle_quantum), all three encoders, n=30 seeds.
Reads only already-saved `metrics.json` files; trains nothing.

Usage:
    python scripts/run_stage2_statistical_analysis.py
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
STAGE1_DATA = os.path.join(REPO_ROOT, "experiments", "qgnn_research_validation", "stage1_statistical_validation", "per_seed_metrics.csv")
STAGE2_RUN_DIR = os.path.join(REPO_ROOT, "experiments", "qgnn_research_validation", "stage2_classical_controls")

sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
from scm_dataset.modeling.significance import holm_bonferroni_correction, paired_t_test, wilcoxon_signed_rank  # noqa: E402
from scm_dataset.modeling.effect_size import bootstrap_ci_paired, effect_size_paired  # noqa: E402
from scm_dataset.modeling.qgnn_research_validation.statistics import paired_permutation_test  # noqa: E402
from scm_dataset.modeling.qgnn_research_validation.nonlinear_control import CANDIDATE_CONFIGS  # noqa: E402

SEEDS = list(range(42, 72))
ENCODERS = ["hetero_graphsage", "gat", "gcn"]
ENCODER_TAGS = {"hetero_graphsage": "", "gat": "_gat", "gcn": "_gcn"}

# (nonlinear_config, compared_quantum_arm)
PAIRINGS = [("nonlinear3_h1", "amplitude_quantum"), ("nonlinear3_h2", "amplitude_quantum"), ("nonlinear6_h2", "angle_quantum")]


def load_nonlinear_pr_auc(encoder: str, config: str) -> np.ndarray:
    tag = ENCODER_TAGS[encoder]
    values = {}
    for seed in SEEDS:
        pattern = os.path.join(STAGE2_RUN_DIR, f"*stage2{tag}_{config}_seed{seed}")
        matches = sorted(glob.glob(pattern))
        matches = [m for m in matches if not m.endswith(".json")]
        assert len(matches) == 1, f"expected exactly 1 match for {encoder}/{config}/seed{seed}, got {matches}"
        m = json.load(open(os.path.join(matches[0], "metrics.json")))["by_split"]["test"]
        values[seed] = m["pr_auc"]
    return np.array([values[s] for s in SEEDS])


def main() -> None:
    stage1 = pd.read_csv(STAGE1_DATA)
    rows = []
    for encoder in ENCODERS:
        for nl_config, quantum_arm in PAIRINGS:
            nl_values = load_nonlinear_pr_auc(encoder, nl_config)
            q_sub = stage1[(stage1["encoder"] == encoder) & (stage1["arm"] == quantum_arm)].sort_values("seed")
            assert list(q_sub["seed"]) == SEEDS, "seed misalignment between Stage 1 quantum arm and Stage 2 nonlinear control"
            q_values = q_sub["pr_auc"].values

            perm = paired_permutation_test(nl_values, q_values, n_permutations=10000, seed=0)
            wilcoxon_stat, wilcoxon_p = wilcoxon_signed_rank(nl_values, q_values)
            t_stat, t_p = paired_t_test(nl_values, q_values)
            effect_name, effect_value = effect_size_paired(nl_values, q_values)
            ci_lo, ci_hi = bootstrap_ci_paired(nl_values, q_values, n_boot=10000, seed=0)

            nl_params = CANDIDATE_CONFIGS[nl_config]["target_params"]
            rows.append({
                "encoder": encoder, "comparison": f"{quantum_arm}_minus_{nl_config}",
                "nonlinear_config": nl_config, "quantum_arm": quantum_arm,
                "nonlinear_total_params": None,  # filled from an actual run's saved summary below
                "quantum_target_params": nl_params,
                "n_pairs": len(nl_values),
                "nonlinear_mean_pr_auc": float(np.mean(nl_values)), "quantum_mean_pr_auc": float(np.mean(q_values)),
                "mean_diff": float(np.mean(q_values - nl_values)), "std_diff": float(np.std(q_values - nl_values, ddof=1)),
                "permutation_p_raw": perm["p_value"], "wilcoxon_p_raw": wilcoxon_p, "t_p_raw": t_p,
                "effect_size_name": effect_name, "effect_size_value": effect_value,
                "bootstrap_ci_95_lo": ci_lo, "bootstrap_ci_95_hi": ci_hi,
            })

    # Fill in the ACTUAL (not target) parameter count from one saved run's own parameter_count_summary.json
    for row in rows:
        tag = ENCODER_TAGS[row["encoder"]]
        pattern = os.path.join(STAGE2_RUN_DIR, f"*stage2{tag}_{row['nonlinear_config']}_seed42")
        run_dir = sorted(m for m in glob.glob(pattern) if not m.endswith(".json"))[0]
        param_summary = json.load(open(os.path.join(run_dir, "parameter_count_summary.json")))
        row["nonlinear_total_params"] = param_summary["total_trainable_parameters"]

    df = pd.DataFrame(rows)
    df["permutation_p_holm"] = holm_bonferroni_correction(df["permutation_p_raw"].values)
    df["wilcoxon_p_holm"] = holm_bonferroni_correction(df["wilcoxon_p_raw"].values)
    df["t_p_holm"] = holm_bonferroni_correction(df["t_p_raw"].values)

    out_path = os.path.join(DOC_DIR, "CLASSICAL_VS_QUANTUM_REPORT.csv")
    df.to_csv(out_path, index=False)
    print(f"Wrote {len(df)} rows -> {out_path}")
    print(df[["encoder", "comparison", "nonlinear_total_params", "quantum_target_params", "mean_diff",
              "permutation_p_holm", "wilcoxon_p_holm", "t_p_holm", "effect_size_value"]].to_string(index=False))


if __name__ == "__main__":
    main()
