#!/usr/bin/env python3
"""QGNN Research Validation master prompt, Stage 3, Section 6.4's
"sensitivity to input perturbations" requirement: measures how much the
quantum expectation values change under a small, fixed-magnitude random
perturbation of the reduced (6-dim) embedding, for angle vs. amplitude
encoding, all three encoders. Uses one representative seed (42) --
cheaper, controlled perturbation-robustness check, not re-run across
all 30 seeds (the cross-seed STABILITY question is already answered
separately by Section 6.4's silhouette-score standard deviation across
seeds, a different kind of stability).

Usage:
    python scripts/run_stage3_perturbation_sensitivity.py
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np
import pandas as pd
import torch

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from run_stage3_representation_analysis import load_model_and_data  # noqa: E402
from scm_dataset.modeling.qgnn_v2 import _flatten  # noqa: E402

DOC_DIR = os.path.join(REPO_ROOT, "docs", "results", "qgnn_research_validation")
SEED = 42
N_SAMPLES = 200
EPSILON = 0.01
N_REPEATS = 10


def _encode(model, x: torch.Tensor) -> torch.Tensor:
    reduced = model.reduce(x)
    if hasattr(model, "encode"):
        return model.encode(x)
    return math.pi * torch.tanh(reduced)


def main() -> None:
    rows = []
    for encoder in ["hetero_graphsage", "gat", "gcn"]:
        for arm in ["angle_quantum", "amplitude_quantum"]:
            model, v4prepared, _ = load_model_and_data(encoder, arm, SEED)
            x, y, joined = _flatten(v4prepared, "test")
            x = x[:N_SAMPLES]
            model.eval()
            with torch.no_grad():
                q0 = model.quantum(_encode(model, x)).numpy()
                deltas = []
                for r in range(N_REPEATS):
                    torch.manual_seed(r)
                    x_pert = x + torch.randn_like(x) * EPSILON
                    q1 = model.quantum(_encode(model, x_pert)).numpy()
                    deltas.append(float(np.linalg.norm(q1 - q0, axis=1).mean()))
            rows.append({"encoder": encoder, "arm": arm, "epsilon": EPSILON, "n_samples": N_SAMPLES,
                         "n_repeats": N_REPEATS, "mean_expval_change": float(np.mean(deltas)),
                         "std_expval_change": float(np.std(deltas))})
            print(f"{encoder} {arm}: mean expval change = {np.mean(deltas):.5f} +/- {np.std(deltas):.5f}")

    df = pd.DataFrame(rows)
    out_path = os.path.join(DOC_DIR, "REPRESENTATION_PERTURBATION_SENSITIVITY.csv")
    df.to_csv(out_path, index=False)
    print(f"\nWrote {len(df)} rows -> {out_path}")


if __name__ == "__main__":
    main()
