#!/usr/bin/env python3
"""Phase 2 -- Fixed-Recall Operational Evaluation: GNN vs Hybrid-QGNN.

Research question: at equivalent disruption-detection recall requirements
(80% and 90% target recall, selected on validation only), do quantum-
enhanced graph models (angle_quantum / amplitude_quantum) achieve better
precision than classical graph models (classical_full / matched_classical)?

This is an operational evaluation, not a training experiment: it is
entirely read-only over already-saved `predictions.csv` files. It reuses,
unmodified:
  - `scm_dataset.modeling.metrics.compute_classification_metrics`
  - `scm_dataset.modeling.calibration.expected_calibration_error`
  - `scm_dataset.modeling.recalibration.{fit_platt_scaling,apply_platt_scaling}`
  - `scm_dataset.modeling.significance.{paired_t_test,wilcoxon_signed_rank,holm_bonferroni_correction}`
  - `scm_dataset.modeling.effect_size.{effect_size_paired,bootstrap_ci_paired}`
  - `scm_dataset.modeling.qgnn_research_validation.statistics.paired_permutation_test`
  - the exact `RUN_PATTERNS` directory mapping from
    `run_stage1_statistical_validation.py` (the authoritative source,
    already corrected for the angle/amplitude mislabeling found in the
    Phase 1 audit, `docs/platform-audit/21-threshold-calibration-statistics-audit.md`).

Writes only NEW files under `experiments/phase2_fixed_recall_evaluation/`
and `docs/results/qgnn_research_validation/phase2/` -- no production
metrics file, no Phase 1 deliverable, is ever opened for writing.

Usage:
    python scripts/run_phase2_fixed_recall_evaluation.py
"""

from __future__ import annotations

import glob
import itertools
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
sys.path.insert(0, SCRIPT_DIR)

from scm_dataset.modeling.calibration import expected_calibration_error  # noqa: E402
from scm_dataset.modeling.effect_size import bootstrap_ci_paired, effect_size_paired  # noqa: E402
from scm_dataset.modeling.metrics import compute_classification_metrics  # noqa: E402
from scm_dataset.modeling.qgnn_research_validation.statistics import paired_permutation_test  # noqa: E402
from scm_dataset.modeling.recalibration import apply_platt_scaling, fit_platt_scaling  # noqa: E402
from scm_dataset.modeling.significance import holm_bonferroni_correction, paired_t_test, wilcoxon_signed_rank  # noqa: E402

# RUN_PATTERNS copied verbatim from run_stage1_statistical_validation.py
# (the authoritative, already-corrected mapping) via direct import, to
# guarantee this script can never silently drift from it.
from run_stage1_statistical_validation import RUN_PATTERNS, _latest  # noqa: E402

OUT_DIR = os.path.join(REPO_ROOT, "experiments", "phase2_fixed_recall_evaluation")
CHARTS_DIR = os.path.join(OUT_DIR, "charts")
DOC_DIR = os.path.join(REPO_ROOT, "docs", "results", "qgnn_research_validation", "phase2")

ENCODERS = ["hetero_graphsage", "gat", "gcn"]
ARMS = ["classical_full", "matched_classical", "angle_quantum", "amplitude_quantum"]
SEEDS = list(range(42, 72))  # 30 seeds
TARGET_RECALLS = [0.80, 0.90]

COMPARISONS = [
    ("amplitude_quantum", "matched_classical"),
    ("amplitude_quantum", "classical_full"),
    ("angle_quantum", "matched_classical"),
    ("angle_quantum", "classical_full"),
]
COMPARISON_METRICS = ["test_precision", "test_recall", "test_f1", "false_positive_rate"]

ENCODER_LABEL = {"hetero_graphsage": "GraphSAGE", "gat": "GAT", "gcn": "GCN"}
ARM_COLOR = {
    "classical_full": "#4C72B0",
    "matched_classical": "#55A868",
    "angle_quantum": "#C44E52",
    "amplitude_quantum": "#8172B2",
}


def _run_dir(encoder: str, arm: str, seed: int) -> str:
    pattern_5seed, pattern_25seed = RUN_PATTERNS[(encoder, arm)]
    pattern = pattern_5seed if seed <= 46 else pattern_25seed
    run_dir = _latest(pattern.format(seed=seed))
    if run_dir is None:
        raise FileNotFoundError(f"no run found: encoder={encoder} arm={arm} seed={seed} pattern={pattern}")
    return run_dir


def select_fixed_recall_threshold(val_y: np.ndarray, val_p: np.ndarray, target_recall: float) -> dict:
    """Highest-precision threshold achieving validation recall >= target_recall.

    Deterministic tie-break: among thresholds tied on the maximum
    achievable precision, pick the LARGEST threshold (most conservative --
    fewest false positives among equally-precise candidates). Never uses
    test labels. Returns `feasible=False` (no threshold substituted) if no
    candidate threshold reaches the target recall on validation.
    """
    val_y = np.asarray(val_y).astype(int)
    val_p = np.asarray(val_p).astype(float)

    order = np.argsort(val_p)  # ascending score
    sorted_p = val_p[order]
    sorted_y = val_y[order]
    n = len(val_y)
    n_pos = int(val_y.sum())
    if n_pos == 0:
        return {"feasible": False, "threshold": None, "achieved_val_recall": None, "reason": "no positive examples in validation split"}

    # Candidate thresholds: every distinct observed probability value
    # (a human-size set for n~thousands) plus 0.0 (predict-all-positive).
    candidates = np.unique(sorted_p)
    best_threshold = None
    best_precision = -1.0
    best_recall = None
    for t in candidates:
        pred = (val_p >= t).astype(int)
        tp = int(((pred == 1) & (val_y == 1)).sum())
        fp = int(((pred == 1) & (val_y == 0)).sum())
        fn = int(((pred == 0) & (val_y == 1)).sum())
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        if recall < target_recall:
            continue
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        if precision > best_precision or (precision == best_precision and (best_threshold is None or t > best_threshold)):
            best_precision = precision
            best_threshold = float(t)
            best_recall = recall

    if best_threshold is None:
        return {"feasible": False, "threshold": None, "achieved_val_recall": None, "reason": f"no threshold reaches validation recall >= {target_recall}"}
    return {"feasible": True, "threshold": best_threshold, "achieved_val_recall": float(best_recall)}


def _full_metrics_row(y_true: np.ndarray, y_prob: np.ndarray, threshold: float) -> dict:
    m = compute_classification_metrics(y_true, y_prob, threshold)
    cm = m["confusion_matrix"]
    tn, fp, fn, tp = cm["tn"], cm["fp"], cm["fn"], cm["tp"]
    specificity = tn / (tn + fp) if (tn + fp) > 0 else None
    fpr = fp / (fp + tn) if (fp + tn) > 0 else None
    return {
        "test_recall": m["recall"],
        "test_precision": m["precision"],
        "test_f1": m["f1"],
        "test_accuracy": m["accuracy"],
        "test_specificity": specificity,
        "false_positive_rate": fpr,
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "true_negatives": tn,
        "pr_auc": m["pr_auc"],
        "roc_auc": m["roc_auc"],
        "brier_score": m["brier_score"],
    }


def evaluate_seed(encoder: str, arm: str, seed: int) -> list[dict]:
    run_dir = _run_dir(encoder, arm, seed)
    df = pd.read_csv(os.path.join(run_dir, "predictions.csv"))
    val = df[df["split"] == "validation"]
    test = df[df["split"] == "test"]
    val_y, val_p = val["actual_disruption"].to_numpy(), val["risk_probability"].to_numpy()
    test_y, test_p = test["actual_disruption"].to_numpy(), test["risk_probability"].to_numpy()

    # Platt scaling: fit on validation only, apply to untouched test probs.
    a, b = fit_platt_scaling(val_p, val_y)
    calibrated_val_p = apply_platt_scaling(val_p, a, b)
    calibrated_test_p = apply_platt_scaling(test_p, a, b)

    raw_pr_auc = compute_classification_metrics(test_y, test_p, 0.5)["pr_auc"]
    platt_pr_auc = compute_classification_metrics(test_y, calibrated_test_p, 0.5)["pr_auc"]
    monotonic = bool(a > 0)
    if monotonic:
        assert np.isclose(raw_pr_auc, platt_pr_auc, atol=1e-10), f"PR-AUC changed after monotonic Platt scaling: {run_dir}"

    raw_ece = expected_calibration_error(test_y, test_p)
    platt_ece = expected_calibration_error(test_y, calibrated_test_p)
    raw_brier = compute_classification_metrics(test_y, test_p, 0.5)["brier_score"]
    platt_brier = compute_classification_metrics(test_y, calibrated_test_p, 0.5)["brier_score"]

    rows = []
    for target_recall in TARGET_RECALLS:
        raw_sel = select_fixed_recall_threshold(val_y, val_p, target_recall)
        platt_sel = select_fixed_recall_threshold(val_y, calibrated_val_p, target_recall)

        row = {
            "encoder": encoder, "arm": arm, "seed": seed, "target_recall": target_recall,
            "run_dir": os.path.relpath(run_dir, REPO_ROOT),
            "n_test": int(len(test_y)), "n_test_positive": int(test_y.sum()),
            "raw_feasible": raw_sel["feasible"], "raw_threshold": raw_sel["threshold"],
            "raw_achieved_val_recall": raw_sel["achieved_val_recall"],
            "platt_feasible": platt_sel["feasible"], "platt_threshold": platt_sel["threshold"],
            "platt_achieved_val_recall": platt_sel["achieved_val_recall"],
            "platt_a": a, "platt_b": b, "platt_monotonic": monotonic,
            "raw_ece": raw_ece, "platt_ece": platt_ece,
            "raw_brier": raw_brier, "platt_brier": platt_brier,
            "calibration_improvement_ece": raw_ece - platt_ece if raw_ece is not None and platt_ece is not None else None,
        }

        if raw_sel["feasible"]:
            for k, v in _full_metrics_row(test_y, test_p, raw_sel["threshold"]).items():
                row[f"raw_{k}"] = v
        else:
            for k in ["test_recall", "test_precision", "test_f1", "test_accuracy", "test_specificity",
                      "false_positive_rate", "true_positives", "false_positives", "false_negatives",
                      "true_negatives", "pr_auc", "roc_auc", "brier_score"]:
                row[f"raw_{k}"] = None

        if platt_sel["feasible"]:
            for k, v in _full_metrics_row(test_y, calibrated_test_p, platt_sel["threshold"]).items():
                row[f"platt_{k}"] = v
        else:
            for k in ["test_recall", "test_precision", "test_f1", "test_accuracy", "test_specificity",
                      "false_positive_rate", "true_positives", "false_positives", "false_negatives",
                      "true_negatives", "pr_auc", "roc_auc", "brier_score"]:
                row[f"platt_{k}"] = None

        rows.append(row)
    return rows


def run_all() -> pd.DataFrame:
    rows = []
    missing = []
    for encoder in ENCODERS:
        for arm in ARMS:
            seen = set()
            for seed in SEEDS:
                try:
                    rows.extend(evaluate_seed(encoder, arm, seed))
                    seen.add(seed)
                except FileNotFoundError as exc:
                    missing.append((encoder, arm, seed, str(exc)))
            missing_seeds = set(SEEDS) - seen
            if missing_seeds:
                print(f"WARNING: {encoder}/{arm} missing seeds: {sorted(missing_seeds)}")
    if missing:
        for m in missing:
            print("MISSING:", m)
    df = pd.DataFrame(rows)
    expected = len(ENCODERS) * len(ARMS) * len(SEEDS) * len(TARGET_RECALLS)
    assert len(df) == expected, f"expected {expected} rows, got {len(df)}"
    dup = df.duplicated(subset=["encoder", "arm", "seed", "target_recall"])
    assert not dup.any(), "duplicate (encoder, arm, seed, target_recall) rows found"
    return df


def write_multiseed_summary(df: pd.DataFrame) -> pd.DataFrame:
    metric_cols = [c for c in df.columns if c.startswith(("raw_", "platt_")) and df[c].dtype != object and c not in
                   ("raw_feasible", "platt_feasible", "platt_monotonic")]
    feasibility = df.groupby(["encoder", "arm", "target_recall"])[["raw_feasible", "platt_feasible"]].mean()
    feasibility.columns = pd.MultiIndex.from_tuples(
        [("raw_feasible_fraction", "", ""), ("platt_feasible_fraction", "", "")]
    )
    summary = df.groupby(["encoder", "arm", "target_recall"])[metric_cols].agg(["mean", "std", "count"])
    summary = pd.concat([summary, feasibility], axis=1)
    return summary


def paired_arrays(df: pd.DataFrame, encoder: str, arm_b: str, arm_a: str, target_recall: float, metric: str, stage: str):
    sub = df[(df["encoder"] == encoder) & (df["target_recall"] == target_recall)]
    a_rows = sub[sub["arm"] == arm_a].sort_values("seed")
    b_rows = sub[sub["arm"] == arm_b].sort_values("seed")
    # Only pair seeds where BOTH arms achieved a feasible threshold.
    a_feasible = a_rows[a_rows[f"{stage}_feasible"]]
    b_feasible = b_rows[b_rows[f"{stage}_feasible"]]
    common_seeds = sorted(set(a_feasible["seed"]) & set(b_feasible["seed"]))
    a_vals = a_feasible.set_index("seed").loc[common_seeds, f"{stage}_{metric}"].to_numpy(dtype=float)
    b_vals = b_feasible.set_index("seed").loc[common_seeds, f"{stage}_{metric}"].to_numpy(dtype=float)
    return a_vals, b_vals, common_seeds


def run_statistical_tests(df: pd.DataFrame) -> pd.DataFrame:
    """Paired comparisons at the raw (uncalibrated) fixed-recall operating
    point -- the primary operational configuration requested (Phase 2E).
    Family = {4 comparisons} x {3 encoders} x {2 target recalls} x
    {4 metrics} = 96 tests; Holm correction applied PER METRIC, over its
    own full 24-test family (4 comparisons x 3 encoders x 2 targets),
    mirroring Phase 1's "per test-type, full predeclared family" rule --
    never mixed across metrics or with the other Phase's own families."""
    rows = []
    for metric in COMPARISON_METRICS:
        family_rows = []
        for encoder in ENCODERS:
            for target_recall in TARGET_RECALLS:
                for arm_b, arm_a in COMPARISONS:
                    # paired_arrays returns (a_vals, b_vals, seeds) -- unpack in that order.
                    a_vals, b_vals, seeds = paired_arrays(df, encoder, arm_b, arm_a, target_recall, metric, "raw")
                    n = len(seeds)
                    if n < 3:
                        family_rows.append({
                            "metric": metric, "encoder": encoder, "target_recall": target_recall,
                            "comparison": f"{arm_b}_minus_{arm_a}", "n_valid_pairs": n,
                            "mean_diff": None, "std_diff": None, "permutation_p_raw": None,
                            "wilcoxon_statistic": None, "wilcoxon_p_raw": None,
                            "t_statistic": None, "t_p_raw": None,
                            "effect_size_name": None, "effect_size_value": None,
                            "bootstrap_ci_95_lo": None, "bootstrap_ci_95_hi": None,
                            "note": "fewer than 3 seeds with feasible thresholds on both arms -- test skipped",
                        })
                        continue
                    perm = paired_permutation_test(a_vals, b_vals, n_permutations=10000, seed=0)
                    wilcoxon_stat, wilcoxon_p = wilcoxon_signed_rank(a_vals, b_vals)
                    t_stat, t_p = paired_t_test(a_vals, b_vals)
                    effect_name, effect_value = effect_size_paired(a_vals, b_vals)
                    ci_lo, ci_hi = bootstrap_ci_paired(a_vals, b_vals, n_boot=10000, seed=0)
                    family_rows.append({
                        "metric": metric, "encoder": encoder, "target_recall": target_recall,
                        "comparison": f"{arm_b}_minus_{arm_a}", "n_valid_pairs": n,
                        "mean_diff": float(np.mean(b_vals - a_vals)), "std_diff": float(np.std(b_vals - a_vals, ddof=1)) if n > 1 else 0.0,
                        "permutation_p_raw": perm["p_value"],
                        "wilcoxon_statistic": wilcoxon_stat, "wilcoxon_p_raw": wilcoxon_p,
                        "t_statistic": t_stat, "t_p_raw": t_p,
                        "effect_size_name": effect_name, "effect_size_value": effect_value,
                        "bootstrap_ci_95_lo": ci_lo, "bootstrap_ci_95_hi": ci_hi,
                        "note": "",
                    })
        fam_df = pd.DataFrame(family_rows)
        valid = fam_df["permutation_p_raw"].notna()
        fam_df["permutation_p_holm"] = np.nan
        fam_df["wilcoxon_p_holm"] = np.nan
        fam_df["t_p_holm"] = np.nan
        if valid.any():
            fam_df.loc[valid, "permutation_p_holm"] = holm_bonferroni_correction(fam_df.loc[valid, "permutation_p_raw"].values)
            fam_df.loc[valid, "wilcoxon_p_holm"] = holm_bonferroni_correction(fam_df.loc[valid, "wilcoxon_p_raw"].values)
            fam_df.loc[valid, "t_p_holm"] = holm_bonferroni_correction(fam_df.loc[valid, "t_p_raw"].values)
        rows.append(fam_df)
    return pd.concat(rows, ignore_index=True)


def make_charts(per_seed: pd.DataFrame, summary_flat: pd.DataFrame) -> None:
    os.makedirs(CHARTS_DIR, exist_ok=True)

    def _savefig(name):
        path = os.path.join(CHARTS_DIR, name)
        plt.tight_layout()
        plt.savefig(path, dpi=180, bbox_inches="tight")
        plt.close()
        print(f"wrote {path}")

    # 1/2: Precision at target recall across all models (bar, raw stage).
    for target in TARGET_RECALLS:
        fig, ax = plt.subplots(figsize=(9, 5))
        x = np.arange(len(ENCODERS))
        width = 0.2
        for i, arm in enumerate(ARMS):
            vals, errs = [], []
            for encoder in ENCODERS:
                sub = per_seed[(per_seed.encoder == encoder) & (per_seed.arm == arm) &
                               (per_seed.target_recall == target) & (per_seed.raw_feasible)]
                vals.append(sub["raw_test_precision"].mean() if len(sub) else np.nan)
                errs.append(sub["raw_test_precision"].std() if len(sub) else 0)
            ax.bar(x + (i - 1.5) * width, vals, width, yerr=errs, capsize=3, label=arm, color=ARM_COLOR[arm])
        ax.set_xticks(x)
        ax.set_xticklabels([ENCODER_LABEL[e] for e in ENCODERS])
        ax.set_ylabel("Test precision (mean +/- std, n<=30 seeds)")
        ax.set_title(f"Precision at {int(target*100)}% target recall (validation-selected threshold)")
        ax.legend(fontsize=8, ncol=2)
        ax.set_ylim(0, 1)
        _savefig(f"01_precision_at_{int(target*100)}pct_recall.png" if target == 0.80 else f"02_precision_at_{int(target*100)}pct_recall.png")

    # 3: Actual test recall vs. target recall.
    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(len(ENCODERS))
    width = 0.1
    offsets = np.linspace(-0.35, 0.35, len(ARMS) * len(TARGET_RECALLS))
    k = 0
    for arm in ARMS:
        for target in TARGET_RECALLS:
            vals = []
            for encoder in ENCODERS:
                sub = per_seed[(per_seed.encoder == encoder) & (per_seed.arm == arm) &
                               (per_seed.target_recall == target) & (per_seed.raw_feasible)]
                vals.append(sub["raw_test_recall"].mean() if len(sub) else np.nan)
            marker = "o" if target == 0.80 else "^"
            ax.scatter(x + offsets[k], vals, color=ARM_COLOR[arm], marker=marker,
                       label=f"{arm} @ target {int(target*100)}%", s=50)
            k += 1
    for target in TARGET_RECALLS:
        ax.axhline(target, color="gray", linestyle="--", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([ENCODER_LABEL[e] for e in ENCODERS])
    ax.set_ylabel("Actual test recall")
    ax.set_title("Actual test recall vs. target recall (dashed = target)")
    ax.legend(fontsize=6, ncol=2, loc="lower right")
    ax.set_ylim(0, 1.05)
    _savefig("03_actual_vs_target_recall.png")

    # 4: False positive rate comparison.
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
    for ax, target in zip(axes, TARGET_RECALLS):
        x = np.arange(len(ENCODERS))
        width = 0.2
        for i, arm in enumerate(ARMS):
            vals = []
            for encoder in ENCODERS:
                sub = per_seed[(per_seed.encoder == encoder) & (per_seed.arm == arm) &
                               (per_seed.target_recall == target) & (per_seed.raw_feasible)]
                vals.append(sub["raw_false_positive_rate"].mean() if len(sub) else np.nan)
            ax.bar(x + (i - 1.5) * width, vals, width, label=arm, color=ARM_COLOR[arm])
        ax.set_xticks(x)
        ax.set_xticklabels([ENCODER_LABEL[e] for e in ENCODERS])
        ax.set_title(f"Target recall {int(target*100)}%")
    axes[0].set_ylabel("False positive rate")
    axes[0].legend(fontsize=7, ncol=2)
    fig.suptitle("False positive rate at fixed recall targets")
    _savefig("04_false_positive_rate.png")

    # 5: Per-seed precision difference distributions (amplitude - matched_classical).
    fig, axes = plt.subplots(1, len(TARGET_RECALLS), figsize=(12, 5), sharey=True)
    for ax, target in zip(axes, TARGET_RECALLS):
        data, labels = [], []
        for encoder in ENCODERS:
            a_vals, b_vals, seeds = paired_arrays(per_seed, encoder, "amplitude_quantum", "matched_classical", target, "test_precision", "raw")
            if len(seeds):
                data.append(b_vals - a_vals)
                labels.append(ENCODER_LABEL[encoder])
        if data:
            ax.boxplot(data, tick_labels=labels, showmeans=True)
        ax.axhline(0, color="gray", linestyle="--", linewidth=0.8)
        ax.set_title(f"Target recall {int(target*100)}%")
    axes[0].set_ylabel("Per-seed precision diff\n(amplitude_quantum - matched_classical)")
    fig.suptitle("Per-seed precision difference distributions")
    _savefig("05_per_seed_precision_diff.png")

    # 6: Threshold distributions across seeds.
    fig, axes = plt.subplots(1, len(TARGET_RECALLS), figsize=(12, 5), sharey=True)
    for ax, target in zip(axes, TARGET_RECALLS):
        data, labels = [], []
        for arm in ARMS:
            sub = per_seed[(per_seed.arm == arm) & (per_seed.target_recall == target) & (per_seed.raw_feasible)]
            data.append(sub["raw_threshold"].dropna().to_numpy())
            labels.append(arm)
        ax.boxplot(data, tick_labels=labels, showmeans=True)
        ax.set_title(f"Target recall {int(target*100)}%")
        ax.tick_params(axis="x", rotation=30)
    axes[0].set_ylabel("Selected validation threshold")
    fig.suptitle("Threshold distributions across seeds and encoders (pooled)")
    _savefig("06_threshold_distributions.png")

    # 7: Precision-recall operating-point comparison.
    fig, ax = plt.subplots(figsize=(8, 6))
    markers = {"hetero_graphsage": "o", "gat": "s", "gcn": "^"}
    for encoder in ENCODERS:
        for arm in ARMS:
            for target in TARGET_RECALLS:
                sub = per_seed[(per_seed.encoder == encoder) & (per_seed.arm == arm) &
                               (per_seed.target_recall == target) & (per_seed.raw_feasible)]
                if len(sub):
                    ax.scatter(sub["raw_test_recall"].mean(), sub["raw_test_precision"].mean(),
                               color=ARM_COLOR[arm], marker=markers[encoder], s=80,
                               edgecolors="black", linewidths=0.5)
    handles = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=c, markersize=10, label=a) for a, c in ARM_COLOR.items()]
    handles += [plt.Line2D([0], [0], marker=m, color="black", linestyle="", markersize=8, label=ENCODER_LABEL[e]) for e, m in markers.items()]
    ax.legend(handles=handles, fontsize=7, loc="lower left", ncol=2)
    ax.set_xlabel("Mean test recall")
    ax.set_ylabel("Mean test precision")
    ax.set_title("Precision-recall operating points (fixed-recall targets, raw)")
    ax.set_xlim(0.5, 1.02)
    ax.set_ylim(0, 1.02)
    _savefig("07_pr_operating_points.png")


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(DOC_DIR, exist_ok=True)

    print("Running Phase 2 fixed-recall evaluation (3 encoders x 4 arms x 30 seeds x 2 targets)...")
    per_seed = run_all()
    per_seed_path = os.path.join(OUT_DIR, "phase2_per_seed_fixed_recall.csv")
    per_seed.to_csv(per_seed_path, index=False)
    print(f"wrote {per_seed_path} ({len(per_seed)} rows)")

    summary = write_multiseed_summary(per_seed)
    summary_path = os.path.join(OUT_DIR, "phase2_multiseed_summary.csv")
    summary.to_csv(summary_path)
    print(f"wrote {summary_path}")

    print("Running statistical comparisons...")
    stats_df = run_statistical_tests(per_seed)
    stats_path = os.path.join(OUT_DIR, "phase2_statistical_tests.csv")
    stats_df.to_csv(stats_path, index=False)
    print(f"wrote {stats_path} ({len(stats_df)} rows)")

    print("Generating visualizations...")
    make_charts(per_seed, summary)

    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 40)
    print("\nFeasibility (fraction of seeds where target recall was achievable on validation):")
    print(per_seed.groupby(["encoder", "arm", "target_recall"])["raw_feasible"].mean().unstack("target_recall"))


if __name__ == "__main__":
    main()
