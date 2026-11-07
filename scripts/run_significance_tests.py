#!/usr/bin/env python3
"""Phase 04 (prompts/phases/04_MULTIPLE_COMPARISONS.md): audits every
comparison this extension has made or could make across Phases 01/02/06
and the pre-existing n=30 GAT comparison, groups them into explicitly
pre-declared comparison families (declared below, BEFORE any p-value is
computed -- the families are not retrofitted after seeing results), runs
a paired t-test and Wilcoxon signed-rank test for every comparison, and
applies both Holm-Bonferroni and Bonferroni correction PER FAMILY.

Reads only already-saved `predictions.csv`/`metrics.json` files. Never
retrains or modifies any model. Writes one consolidated CSV
(`experiments/significance/phase04_significance_tests.csv`).

Usage:
    python scripts/run_significance_tests.py
"""

from __future__ import annotations

import glob
import json
import os

import pandas as pd

from scm_dataset.modeling.significance import (
    bonferroni_correction,
    holm_bonferroni_correction,
    paired_t_test,
    wilcoxon_signed_rank,
)

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLASSICAL_DIR = os.path.join(REPO_ROOT, "experiments", "classical_gnn")
QGNN_V4_DIR = os.path.join(REPO_ROOT, "experiments", "qgnn_v4")
OUT_DIR = os.path.join(REPO_ROOT, "experiments", "significance")

SEEDS_5 = [42, 43, 44, 45, 46]


def _latest(pattern: str, seed: int) -> str | None:
    matches = sorted(glob.glob(pattern.format(seed=seed)))
    return matches[-1] if matches else None


def _pr_auc(run_dir: str) -> float:
    return json.load(open(os.path.join(run_dir, "metrics.json")))["by_split"]["test"]["pr_auc"]


def _roc_auc(run_dir: str) -> float:
    return json.load(open(os.path.join(run_dir, "metrics.json")))["by_split"]["test"]["roc_auc"]


def _values_for(pattern: str, seeds: list[int], metric_fn) -> dict[int, float]:
    out = {}
    for seed in seeds:
        d = _latest(pattern, seed)
        if d is not None:
            out[seed] = metric_fn(d)
    return out


# ---------------------------------------------------------------------------
# Comparison families -- declared explicitly, before any test is run.
# Each entry: (family, comparison, metric, arm_a_pattern, arm_b_pattern,
#              seeds, pairing_note, confirmatory_or_exploratory)
# arm_b is the "treatment"/quantum/second architecture; paired tests report
# arm_b - arm_a.
# ---------------------------------------------------------------------------

FAMILIES: dict[str, list[dict]] = {
    "A_rq2_classical_vs_quantum_primary_standard5seed": [
        dict(comparison="GAT: matched-classical vs quantum (primary)", metric="pr_auc",
             pattern_a=os.path.join(QGNN_V4_DIR, "20261030T041*_gat_primary_gat_matched_classical_seed{seed}"),
             pattern_b=os.path.join(QGNN_V4_DIR, "20261030T041*_gat_primary_gat_quantum_seed{seed}"),
             seeds=SEEDS_5, pairing="strong (shared frozen encoder checkpoint per seed)", kind="confirmatory"),
        dict(comparison="GAT: matched-classical vs quantum (primary)", metric="roc_auc",
             pattern_a=os.path.join(QGNN_V4_DIR, "20261030T041*_gat_primary_gat_matched_classical_seed{seed}"),
             pattern_b=os.path.join(QGNN_V4_DIR, "20261030T041*_gat_primary_gat_quantum_seed{seed}"),
             seeds=SEEDS_5, pairing="strong (shared frozen encoder checkpoint per seed)", kind="confirmatory"),
        dict(comparison="GCN: matched-classical vs quantum (primary)", metric="pr_auc",
             pattern_a=os.path.join(QGNN_V4_DIR, "20261030T041*_gcn_primary_gcn_matched_classical_seed{seed}"),
             pattern_b=os.path.join(QGNN_V4_DIR, "20261030T041*_gcn_primary_gcn_quantum_seed{seed}"),
             seeds=SEEDS_5, pairing="strong (shared frozen encoder checkpoint per seed)", kind="confirmatory"),
        dict(comparison="GCN: matched-classical vs quantum (primary)", metric="roc_auc",
             pattern_a=os.path.join(QGNN_V4_DIR, "20261030T041*_gcn_primary_gcn_matched_classical_seed{seed}"),
             pattern_b=os.path.join(QGNN_V4_DIR, "20261030T041*_gcn_primary_gcn_quantum_seed{seed}"),
             seeds=SEEDS_5, pairing="strong (shared frozen encoder checkpoint per seed)", kind="confirmatory"),
    ],
    "B_rq2_classical_vs_quantum_severity_standard5seed": [
        dict(comparison="GAT: matched-classical vs quantum (severity)", metric="pr_auc",
             pattern_a=os.path.join(QGNN_V4_DIR, "202611*_gat_severity_gat_matched_classical_seed{seed}"),
             pattern_b=os.path.join(QGNN_V4_DIR, "202611*_gat_severity_gat_quantum_seed{seed}"),
             seeds=SEEDS_5, pairing="strong (shared frozen encoder checkpoint per seed)", kind="confirmatory"),
        dict(comparison="GAT: matched-classical vs quantum (severity)", metric="roc_auc",
             pattern_a=os.path.join(QGNN_V4_DIR, "202611*_gat_severity_gat_matched_classical_seed{seed}"),
             pattern_b=os.path.join(QGNN_V4_DIR, "202611*_gat_severity_gat_quantum_seed{seed}"),
             seeds=SEEDS_5, pairing="strong (shared frozen encoder checkpoint per seed)", kind="confirmatory"),
        dict(comparison="GCN: matched-classical vs quantum (severity)", metric="pr_auc",
             pattern_a=os.path.join(QGNN_V4_DIR, "202611*_gcn_severity_gcn_matched_classical_seed{seed}"),
             pattern_b=os.path.join(QGNN_V4_DIR, "202611*_gcn_severity_gcn_quantum_seed{seed}"),
             seeds=SEEDS_5, pairing="strong (shared frozen encoder checkpoint per seed)", kind="confirmatory"),
        dict(comparison="GCN: matched-classical vs quantum (severity)", metric="roc_auc",
             pattern_a=os.path.join(QGNN_V4_DIR, "202611*_gcn_severity_gcn_matched_classical_seed{seed}"),
             pattern_b=os.path.join(QGNN_V4_DIR, "202611*_gcn_severity_gcn_quantum_seed{seed}"),
             seeds=SEEDS_5, pairing="strong (shared frozen encoder checkpoint per seed)", kind="confirmatory"),
        dict(comparison="GraphSAGE (historical, unconfirmed under det. fix): matched-classical vs quantum (severity)",
             metric="pr_auc",
             pattern_a=os.path.join(QGNN_V4_DIR, "20260914T142*_severity_matched_classical_seed{seed}"),
             pattern_b=os.path.join(QGNN_V4_DIR, "20260914T142*_severity_quantum_seed{seed}"),
             seeds=SEEDS_5, pairing="strong (shared frozen encoder checkpoint per seed); LOWER CONFIDENCE TIER -- historical, not reconfirmed by Phase 06", kind="confirmatory"),
        dict(comparison="GraphSAGE (historical, unconfirmed under det. fix): matched-classical vs quantum (severity)",
             metric="roc_auc",
             pattern_a=os.path.join(QGNN_V4_DIR, "20260914T142*_severity_matched_classical_seed{seed}"),
             pattern_b=os.path.join(QGNN_V4_DIR, "20260914T142*_severity_quantum_seed{seed}"),
             seeds=SEEDS_5, pairing="strong (shared frozen encoder checkpoint per seed); LOWER CONFIDENCE TIER -- historical, not reconfirmed by Phase 06", kind="confirmatory"),
    ],
    "C_rq2_classical_vs_quantum_GAT_primary_extended_n30": [
        dict(comparison="GAT: matched-classical vs quantum (primary, extended n=30)", metric="pr_auc",
             pattern_a=None, pattern_b=None,  # filled from hardcoded arrays below -- separate protocol, not a glob
             seeds=list(range(42, 47)) + list(range(47, 72)),
             pairing="strong (shared frozen encoder checkpoint per seed); SEPARATE PROTOCOL from Family A -- same hypothesis as Family A's GAT/primary/pr_auc row, re-tested with 6x the sample size after Family A's n=5 result was underpowered. Not independent of Family A -- a replication/extension, not a fresh finding.",
             kind="confirmatory (power follow-up, not independent)"),
    ],
    "D_rq1_cross_architecture_ranking": [
        dict(comparison="GraphSAGE vs GAT (own head, primary)", metric="pr_auc",
             pattern_a=os.path.join(CLASSICAL_DIR, "20261107T0*_hetero_graphsage_seed{seed}"),
             pattern_b=os.path.join(CLASSICAL_DIR, "20261030T0*_gat_seed{seed}"),
             seeds=SEEDS_5, pairing="weak (shared explicit seed value and data split only -- NOT shared model weights, since architectures differ)", kind="confirmatory for RQ1; specific pairwise breakdown exploratory"),
        dict(comparison="GraphSAGE vs GCN (own head, primary)", metric="pr_auc",
             pattern_a=os.path.join(CLASSICAL_DIR, "20261107T0*_hetero_graphsage_seed{seed}"),
             pattern_b=os.path.join(CLASSICAL_DIR, "20261030T0*_gcn_seed{seed}"),
             seeds=SEEDS_5, pairing="weak (shared explicit seed value and data split only)", kind="confirmatory for RQ1; specific pairwise breakdown exploratory"),
        dict(comparison="GAT vs GCN (own head, primary)", metric="pr_auc",
             pattern_a=os.path.join(CLASSICAL_DIR, "20261030T0*_gat_seed{seed}"),
             pattern_b=os.path.join(CLASSICAL_DIR, "20261030T0*_gcn_seed{seed}"),
             seeds=SEEDS_5, pairing="weak (shared explicit seed value and data split only)", kind="confirmatory for RQ1; specific pairwise breakdown exploratory"),
        dict(comparison="GAT vs GCN (own head, severity)", metric="pr_auc",
             pattern_a=os.path.join(CLASSICAL_DIR, "202611*_gat_severity_seed{seed}"),
             pattern_b=os.path.join(CLASSICAL_DIR, "202611*_gcn_severity_seed{seed}"),
             seeds=SEEDS_5, pairing="weak (shared explicit seed value and data split only)", kind="confirmatory for RQ1; specific pairwise breakdown exploratory"),
    ],
}

# Hardcoded n=30 raw PR-AUC arrays for Family C (separate protocol spanning
# two non-contiguous seed ranges across two distinct run-dir tag patterns;
# a single glob can't express this cleanly, so gathered once and pinned
# here -- same values locked in by tests/test_significance.py's regression
# test, traced to their exact source run directories in the Phase 04
# experiment report).
_N30_GAT_PRIMARY_CLASSICAL = {
    42: 0.9002886556, 43: 0.889010681, 44: 0.8731148073, 45: 0.8754838227, 46: 0.8762009459,
    47: 0.7224357851, 48: 0.9536542069, 49: 0.7477837182, 50: 0.8997136547, 51: 0.8859228915,
    52: 0.8071935004, 53: 0.843303645, 54: 0.8613916985, 55: 0.7935321994, 56: 0.7835515946,
    57: 0.8851274291, 58: 0.8025242409, 59: 0.8468090264, 60: 0.7840082045, 61: 0.8632699001,
    62: 0.8515343641, 63: 0.8942251607, 64: 0.8776329289, 65: 0.8382889558, 66: 0.8677573279,
    67: 0.7624544929, 68: 0.8799886306, 69: 0.8316576248, 70: 0.8619154295, 71: 0.8638736635,
}
_N30_GAT_PRIMARY_QUANTUM = {
    42: 0.8478711775, 43: 0.9251677873, 44: 0.9439954828, 45: 0.9526825397, 46: 0.8734174933,
    47: 0.7484900461, 48: 0.9442320929, 49: 0.9283212925, 50: 0.8980862177, 51: 0.9582511668,
    52: 0.8273032135, 53: 0.9476880195, 54: 0.9546314877, 55: 0.8941935401, 56: 0.8491604769,
    57: 0.8923741458, 58: 0.8716110985, 59: 0.956329466, 60: 0.7754198954, 61: 0.9479086065,
    62: 0.7173277065, 63: 0.9585767757, 64: 0.9062708536, 65: 0.887578334, 66: 0.9069382707,
    67: 0.9276612916, 68: 0.8865280074, 69: 0.8341455459, 70: 0.8485772065, 71: 0.9489737344,
}


def run_one_comparison(spec: dict) -> dict | None:
    if spec["metric"] == "pr_auc" and spec["pattern_a"] is None:
        # Family C: hardcoded arrays
        seeds = spec["seeds"]
        a_vals = [_N30_GAT_PRIMARY_CLASSICAL[s] for s in seeds]
        b_vals = [_N30_GAT_PRIMARY_QUANTUM[s] for s in seeds]
    else:
        metric_fn = _pr_auc if spec["metric"] == "pr_auc" else _roc_auc
        a = _values_for(spec["pattern_a"], spec["seeds"], metric_fn)
        b = _values_for(spec["pattern_b"], spec["seeds"], metric_fn)
        common = sorted(set(a) & set(b))
        if len(common) < 2:
            print(f"[skip] insufficient paired data for {spec['comparison']} ({spec['metric']}): n={len(common)}")
            return None
        a_vals = [a[s] for s in common]
        b_vals = [b[s] for s in common]

    t_stat, t_p = paired_t_test(a_vals, b_vals)
    w_stat, w_p = wilcoxon_signed_rank(a_vals, b_vals)
    mean_diff = sum(bv - av for av, bv in zip(a_vals, b_vals)) / len(a_vals)

    return {
        "comparison": spec["comparison"],
        "metric": spec["metric"],
        "n": len(a_vals),
        "pairing": spec["pairing"],
        "kind": spec["kind"],
        "mean_arm_a": sum(a_vals) / len(a_vals),
        "mean_arm_b": sum(b_vals) / len(b_vals),
        "mean_diff_b_minus_a": mean_diff,
        "ttest_statistic": t_stat,
        "raw_p_ttest": t_p,
        "wilcoxon_statistic": w_stat,
        "raw_p_wilcoxon": w_p,
    }


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = []
    for family, specs in FAMILIES.items():
        family_rows = []
        for spec in specs:
            result = run_one_comparison(spec)
            if result is not None:
                result["family"] = family
                family_rows.append(result)

        if not family_rows:
            continue

        raw_p_ttest = [r["raw_p_ttest"] for r in family_rows]
        raw_p_wilcoxon = [r["raw_p_wilcoxon"] for r in family_rows]
        holm_ttest = holm_bonferroni_correction(raw_p_ttest)
        holm_wilcoxon = holm_bonferroni_correction(raw_p_wilcoxon)
        bonf_ttest = bonferroni_correction(raw_p_ttest)
        bonf_wilcoxon = bonferroni_correction(raw_p_wilcoxon)

        for r, ht, hw, bt, bw in zip(family_rows, holm_ttest, holm_wilcoxon, bonf_ttest, bonf_wilcoxon):
            r["family_size"] = len(family_rows)
            r["holm_adjusted_p_ttest"] = ht
            r["holm_adjusted_p_wilcoxon"] = hw
            r["bonferroni_adjusted_p_ttest"] = bt
            r["bonferroni_adjusted_p_wilcoxon"] = bw
            rows.append(r)

    df = pd.DataFrame(rows)
    out_path = os.path.join(OUT_DIR, "phase04_significance_tests.csv")
    df.to_csv(out_path, index=False)
    print(f"Wrote {len(df)} rows across {df['family'].nunique()} families -> {out_path}")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 20)
    print(df[["family", "comparison", "metric", "n", "raw_p_ttest", "holm_adjusted_p_ttest", "bonferroni_adjusted_p_ttest"]])


if __name__ == "__main__":
    main()
