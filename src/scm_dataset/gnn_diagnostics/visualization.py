"""Publication-quality plots for diagnostics reports. Matplotlib only (no
new plotting dependency), consistent with `evaluate.py`'s existing
`plot_pr_curve`/`plot_roc_curve`/etc. conventions (Agg backend, saved to a
path, not shown interactively).
"""
from __future__ import annotations

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot_oversmoothing_trend(report: dict, out_path: str, title: str | None = None) -> str:
    """One figure, two panels: similarity-by-stage (should NOT keep
    rising if oversmoothing is absent/mitigated) and effective-rank-by-
    stage (should NOT keep collapsing)."""
    layers = report["oversmoothing"]["per_layer"]["layers"]
    stages = [l["stage"] for l in layers]
    sims = [l["mean_pairwise_cosine_similarity"] for l in layers]
    ranks = [l["effective_rank"] for l in layers]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].plot(stages, sims, marker="o")
    axes[0].set_xlabel("Stage (0 = input projection, i = after conv layer i)")
    axes[0].set_ylabel("Mean pairwise cosine similarity")
    axes[0].set_title("Embedding similarity by depth")
    axes[0].set_ylim(-0.05, 1.05)

    axes[1].plot(stages, ranks, marker="o", color="tab:orange")
    axes[1].set_xlabel("Stage")
    axes[1].set_ylabel("Effective rank")
    axes[1].set_title("Representation collapse by depth")

    if title:
        fig.suptitle(title)
    fig.tight_layout()
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_sensitivity_by_hop(report: dict, out_path: str, title: str | None = None) -> str:
    by_hop = report["oversquashing"]["measured"]["sensitivity_by_hop"]["by_hop"]
    hops = [h["hop"] for h in by_hop]
    means = [h["mean_sensitivity"] if h["mean_sensitivity"] is not None else 0.0 for h in by_hop]

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(hops, means, color="tab:blue")
    ax.set_xlabel("Hop distance from receiver node")
    ax.set_ylabel("Mean |Jacobian| sensitivity (measured)")
    ax.set_title(title or "Measured information flow by hop distance")
    ax.set_yscale("log")
    fig.tight_layout()
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_depth_sweep_comparison(depth_to_report: dict[int, dict], out_path: str, title: str | None = None) -> str:
    """One figure comparing final-stage similarity and effective rank
    across several `num_layers` settings -- the actual "does depth hurt"
    headline plot for a depth sweep across several trained/untrained
    models.
    """
    depths = sorted(depth_to_report.keys())
    final_sims = [depth_to_report[d]["oversmoothing"]["per_layer"]["layers"][-1]["mean_pairwise_cosine_similarity"] for d in depths]
    final_ranks = [depth_to_report[d]["oversmoothing"]["per_layer"]["layers"][-1]["effective_rank"] for d in depths]

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].plot(depths, final_sims, marker="o")
    axes[0].set_xlabel("num_layers")
    axes[0].set_ylabel("Final-layer mean pairwise cosine similarity")
    axes[0].set_title("Similarity vs. depth")

    axes[1].plot(depths, final_ranks, marker="o", color="tab:orange")
    axes[1].set_xlabel("num_layers")
    axes[1].set_ylabel("Final-layer effective rank")
    axes[1].set_title("Effective rank vs. depth")

    if title:
        fig.suptitle(title)
    fig.tight_layout()
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path

