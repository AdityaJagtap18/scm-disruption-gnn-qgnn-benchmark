#!/usr/bin/env python3
"""Stage 1 (QGNN Research Validation): comparative plots from
`per_seed_metrics.csv`, `STATISTICAL_RESULTS.csv`, and
`PAIRED_SEED_DIFFERENCES.csv` -- reads only already-saved CSVs, no new
computation.

Usage:
    python scripts/run_stage1_plots.py
"""

from __future__ import annotations

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC_DIR = os.path.join(REPO_ROOT, "docs", "results", "qgnn_research_validation")
PLOTS_DIR = os.path.join(REPO_ROOT, "experiments", "qgnn_research_validation", "stage1_statistical_validation", "plots")

ENCODERS = ["hetero_graphsage", "gat", "gcn"]
ENCODER_LABELS = {"hetero_graphsage": "GraphSAGE", "gat": "GAT", "gcn": "GCN"}
ARMS = ["classical_full", "matched_classical", "angle_quantum", "amplitude_quantum"]
ARM_LABELS = {"classical_full": "Classical\n(full)", "matched_classical": "Classical\n(matched)",
              "angle_quantum": "Angle", "amplitude_quantum": "Amplitude"}
ARM_COLORS = {"classical_full": "#8c8c8c", "matched_classical": "#4c72b0", "angle_quantum": "#dd8452", "amplitude_quantum": "#55a868"}


def plot_pr_auc_by_arm_and_encoder(per_seed: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), sharey=True)
    for ax, encoder in zip(axes, ENCODERS):
        sub = per_seed[per_seed["encoder"] == encoder]
        means = [sub[sub["arm"] == arm]["pr_auc"].mean() for arm in ARMS]
        stds = [sub[sub["arm"] == arm]["pr_auc"].std() for arm in ARMS]
        ax.bar(range(len(ARMS)), means, yerr=stds, color=[ARM_COLORS[a] for a in ARMS], capsize=4)
        ax.set_xticks(range(len(ARMS)))
        ax.set_xticklabels([ARM_LABELS[a] for a in ARMS], fontsize=9)
        ax.set_title(ENCODER_LABELS[encoder])
        ax.set_ylim(0, 1.05)
    axes[0].set_ylabel("PR-AUC (test, mean +/- std, n=30 seeds)")
    fig.suptitle("Stage 1: PR-AUC by arm and encoder (n=30 seeds, pooled 42-46 + 47-71)")
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "01_pr_auc_by_arm_and_encoder_n30.png"), dpi=120)
    plt.close(fig)


def plot_paired_differences(diffs: pd.DataFrame) -> None:
    comparisons = diffs["comparison"].unique()
    fig, axes = plt.subplots(1, len(comparisons), figsize=(5 * len(comparisons), 4.5), sharey=True)
    for ax, comparison in zip(axes, comparisons):
        sub = diffs[diffs["comparison"] == comparison]
        data = [sub[sub["encoder"] == e]["pr_auc_diff"].values for e in ENCODERS]
        ax.boxplot(data, tick_labels=[ENCODER_LABELS[e] for e in ENCODERS])
        ax.axhline(0, color="gray", linestyle="--", linewidth=1)
        ax.set_title(comparison.replace("_minus_", " - ").replace("_", " "), fontsize=10)
    axes[0].set_ylabel("Paired PR-AUC difference (n=30 seeds)")
    fig.suptitle("Stage 1: Paired seed-level PR-AUC differences")
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "02_paired_differences_boxplot.png"), dpi=120)
    plt.close(fig)


def plot_holm_adjusted_pvalues(stats: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(9, 5))
    labels = [f"{ENCODER_LABELS[row.encoder]}: {row.comparison.replace('amplitude_quantum_minus_', '').replace('_', ' ')}"
              for row in stats.itertuples()]
    x = np.arange(len(stats))
    width = 0.25
    ax.bar(x - width, stats["permutation_p_holm"], width, label="Permutation (Holm)")
    ax.bar(x, stats["wilcoxon_p_holm"], width, label="Wilcoxon (Holm)")
    ax.bar(x + width, stats["t_p_holm"], width, label="Paired t-test (Holm, supplementary)")
    ax.axhline(0.05, color="red", linestyle="--", linewidth=1, label="alpha=0.05")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("Holm-adjusted p-value")
    ax.set_title("Stage 1: Holm-adjusted p-values, all 9 predeclared comparisons")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "03_holm_adjusted_pvalues.png"), dpi=120)
    plt.close(fig)


def plot_effect_sizes(stats: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    labels = [f"{ENCODER_LABELS[row.encoder]}: {row.comparison.replace('amplitude_quantum_minus_', '').replace('_', ' ')}"
              for row in stats.itertuples()]
    colors = ["#2ca02c" if p < 0.05 else "#999999" for p in stats["wilcoxon_p_holm"]]
    ax.barh(labels, stats["effect_size_value"], color=colors)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("Effect size (Cohen's d, paired, n=30)")
    ax.set_title("Stage 1: Effect sizes (green = survives Holm correction, Wilcoxon, alpha=0.05)")
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS_DIR, "04_effect_sizes.png"), dpi=120)
    plt.close(fig)


def main() -> None:
    os.makedirs(PLOTS_DIR, exist_ok=True)
    per_seed = pd.read_csv(os.path.join(REPO_ROOT, "experiments", "qgnn_research_validation",
                                         "stage1_statistical_validation", "per_seed_metrics.csv"))
    diffs = pd.read_csv(os.path.join(DOC_DIR, "PAIRED_SEED_DIFFERENCES.csv"))
    stats = pd.read_csv(os.path.join(DOC_DIR, "STATISTICAL_RESULTS.csv"))

    plot_pr_auc_by_arm_and_encoder(per_seed)
    plot_paired_differences(diffs)
    plot_holm_adjusted_pvalues(stats)
    plot_effect_sizes(stats)
    print(f"Wrote 4 plots -> {PLOTS_DIR}")


if __name__ == "__main__":
    main()
