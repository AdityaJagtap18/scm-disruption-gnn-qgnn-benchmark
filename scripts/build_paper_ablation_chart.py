#!/usr/bin/env python3
"""Clean ablation PR-AUC bar chart matching exactly the rows of Table 2
(tab:six-factors) -- unlike fig2_ablation_primary_pr_auc.png, which plots
every row in QGNN_V4_MASTER_RESULTS.csv (dozens of extra pilot configs
not in the paper's table), making it unreadably dense once shrunk to fit
the page. This version plots only the 12 configurations the paper's own
Table 2 reports, in the same order, so the figure and the table agree
one-to-one.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(REPO_ROOT)
OUT_DIR = os.path.join(REPO_ROOT, "final_figures")
os.makedirs(OUT_DIR, exist_ok=True)

# (label, mean, std, is_range, kind)
# kind: "reference" (30-seed), "full" (5-seed full evaluation), "pilot" (2-seed)
# Values verified against the consolidated experimental report table (30-seed
# reference reruns + 5-seed ablations / 2-seed pilots). Range rows (2-seed
# pilots across multiple sub-variants) use (min, max) in place of (mean, std).
ROWS = [
    ("Classical\nGraphSAGE-Full", 0.818, 0.057, False, "reference"),
    ("QGNN standing\nreference", 0.825, 0.129, False, "reference"),
    ("QGNN, amplitude\nencoding", 0.860, 0.076, False, "reference"),
    ("4 qubits", 0.847, 0.102, False, "full"),
    ("8 qubits", 0.810, 0.091, False, "full"),
    ("1 layer", 0.693, 0.198, False, "full"),
    ("3 layers", 0.804, 0.186, False, "full"),
    ("Hardware-efficient\nring", 0.807, 0.147, False, "full"),
    ("Reduced\nentanglement", 0.814, 0.105, False, "full"),
    ("Projection\n(nonlinear/pre-norm/PCA)", (0.391, 0.729), None, True, "pilot"),
    ("Initialization\n(small-Gaussian/identity)", (0.726, 0.828), None, True, "pilot"),
    ("Identity-like,\n5-seed", 0.777, 0.059, False, "full"),
    ("Encoding\n(scale/clip/re-upload)", (0.581, 0.803), None, True, "pilot"),
]

KIND_COLOR = {"reference": "#4C72B0", "full": "#55A868", "pilot": "#C44E52"}

labels = [r[0] for r in ROWS]
means = []
err_lo = []
err_hi = []
colors = []
for label, val, std, is_range, kind in ROWS:
    if is_range:
        lo, hi = val
        mean = (lo + hi) / 2
        means.append(mean)
        err_lo.append(mean - lo)
        err_hi.append(hi - mean)
    else:
        means.append(val)
        err_lo.append(std)
        err_hi.append(std)
    colors.append(KIND_COLOR[kind])

x = np.arange(len(labels))
fig, ax = plt.subplots(figsize=(9, 4.6))
ax.bar(x, means, yerr=[err_lo, err_hi], capsize=3, color=colors, width=0.62)
ax.axhline(0.825, color="black", linestyle="--", linewidth=1, label="QGNN standing reference (0.825, 30-seed)")
ax.axhline(0.818, color="gray", linestyle=":", linewidth=1, label="Classical reference (0.818, 30-seed)")
ax.set_ylim(0, 1.05)
ax.set_ylabel("Primary PR-AUC", fontweight="bold")
ax.set_xticks(x)
ax.set_xticklabels(labels, rotation=55, ha="right", fontsize=8, fontweight="bold")
for tick in ax.get_yticklabels():
    tick.set_fontweight("bold")

from matplotlib.patches import Patch
handles, _ = ax.get_legend_handles_labels()
handles += [Patch(facecolor="#4C72B0", label="30-seed reference"),
            Patch(facecolor="#55A868", label="5-seed full evaluation"),
            Patch(facecolor="#C44E52", label="2-seed pilot (range shown)")]
ax.legend(handles=handles, loc="lower left", fontsize=7.5)

fig.tight_layout()
out_path = os.path.join(OUT_DIR, "fig_ablation_table2_configs.png")
fig.savefig(out_path, dpi=200)
plt.close(fig)
print(f"saved {out_path}")
