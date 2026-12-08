#!/usr/bin/env python3
"""Phase 03 (prompts/phases/03_CALIBRATION_RECALIBRATION.md): applies
post-hoc recalibration (temperature scaling, Platt scaling) to the
already-saved severity-split predictions from Phase 01 (GAT/GCN) and
Phase 06 (GraphSAGE, confirmed-reproducible). Calibrators are fit on each
run's own VALIDATION-split predictions only, then applied to that run's
TEST-split predictions -- never the other way around, and never touching
test labels during fitting.

Reads only already-saved `predictions.csv` files. Never retrains or
modifies any model. Writes one consolidated CSV
(`experiments/recalibration/phase03_severity_recalibration.csv`) with
before/after metrics for every (arm, seed) combination -- the original
`calibration.json` files are never overwritten.

Usage:
    python scripts/run_recalibration.py
"""

from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from scm_dataset.modeling.calibration import compute_calibration
from scm_dataset.modeling.recalibration import (
    apply_platt_scaling,
    apply_temperature_scaling,
    fit_platt_scaling,
    fit_temperature_scaling,
)

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLASSICAL_DIR = os.path.join(REPO_ROOT, "experiments", "classical_gnn")
QGNN_V4_DIR = os.path.join(REPO_ROOT, "experiments", "qgnn_v4")
OUT_DIR = os.path.join(REPO_ROOT, "experiments", "recalibration")

SEEDS = [42, 43, 44, 45, 46]

# One glob pattern per (encoder, arm); {seed} is substituted per seed.
# Patterns pick the LATEST matching run per seed (sorted, last) -- same
# "most recent wins" convention `find_latest_encoder_checkpoint` already
# uses, so a reproducibility rerun (Phase 06) is picked over an older run.
RUN_PATTERNS = {
    ("gat", "own_classical_head"): os.path.join(CLASSICAL_DIR, "202611*_gat_severity_seed{seed}"),
    ("gat", "matched_classical_control"): os.path.join(QGNN_V4_DIR, "202611*_gat_severity_gat_matched_classical_seed{seed}"),
    ("gat", "quantum_head"): os.path.join(QGNN_V4_DIR, "202611*_gat_severity_gat_quantum_seed{seed}"),
    ("gcn", "own_classical_head"): os.path.join(CLASSICAL_DIR, "202611*_gcn_severity_seed{seed}"),
    ("gcn", "matched_classical_control"): os.path.join(QGNN_V4_DIR, "202611*_gcn_severity_gcn_matched_classical_seed{seed}"),
    ("gcn", "quantum_head"): os.path.join(QGNN_V4_DIR, "202611*_gcn_severity_gcn_quantum_seed{seed}"),
    ("graphsage", "own_classical_head"): os.path.join(CLASSICAL_DIR, "202611*_hetero_graphsage_severity_seed{seed}"),
    ("graphsage", "matched_classical_control"): os.path.join(QGNN_V4_DIR, "20260914T142*_severity_matched_classical_seed{seed}"),
    ("graphsage", "quantum_head"): os.path.join(QGNN_V4_DIR, "20260914T142*_severity_quantum_seed{seed}"),
}


def _latest_run_dir(pattern: str, seed: int) -> str | None:
    matches = sorted(glob.glob(pattern.format(seed=seed)))
    return matches[-1] if matches else None


def recalibrate_one_run(run_dir: str) -> dict:
    preds = pd.read_csv(os.path.join(run_dir, "predictions.csv"))
    val = preds[preds["split"] == "validation"]
    test = preds[preds["split"] == "test"]

    val_probs, val_labels = val["risk_probability"].values, val["actual_disruption"].values
    test_probs, test_labels = test["risk_probability"].values, test["actual_disruption"].values

    if len(np.unique(val_labels)) < 2 or len(np.unique(test_labels)) < 2:
        return {"run_dir": run_dir, "skipped_reason": "degenerate split (single class)"}

    T = fit_temperature_scaling(val_probs, val_labels)
    a, b = fit_platt_scaling(val_probs, val_labels)

    test_temp = apply_temperature_scaling(test_probs, T)
    test_platt = apply_platt_scaling(test_probs, a, b)

    raw_cal = compute_calibration(test_labels, test_probs)
    temp_cal = compute_calibration(test_labels, test_temp)
    platt_cal = compute_calibration(test_labels, test_platt)

    return {
        "run_dir": run_dir,
        "n_validation": len(val),
        "n_test": len(test),
        "fitted_temperature": T,
        "fitted_platt_a": a,
        "fitted_platt_b": b,
        "roc_auc_raw": roc_auc_score(test_labels, test_probs),
        "roc_auc_temperature_scaled": roc_auc_score(test_labels, test_temp),
        "roc_auc_platt_scaled": roc_auc_score(test_labels, test_platt),
        "brier_raw": raw_cal["brier_score"],
        "brier_temperature_scaled": temp_cal["brier_score"],
        "brier_platt_scaled": platt_cal["brier_score"],
        "ece_raw": raw_cal["expected_calibration_error"],
        "ece_temperature_scaled": temp_cal["expected_calibration_error"],
        "ece_platt_scaled": platt_cal["expected_calibration_error"],
    }


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = []
    for (encoder, arm), pattern in RUN_PATTERNS.items():
        for seed in SEEDS:
            run_dir = _latest_run_dir(pattern, seed)
            if run_dir is None:
                print(f"[skip] no run found for encoder={encoder} arm={arm} seed={seed} (pattern={pattern})")
                continue
            print(f"[recalibrate] encoder={encoder} arm={arm} seed={seed} -> {run_dir}")
            result = recalibrate_one_run(run_dir)
            result.update({"encoder": encoder, "arm": arm, "seed": seed})
            rows.append(result)

    df = pd.DataFrame(rows)
    out_path = os.path.join(OUT_DIR, "phase03_severity_recalibration.csv")
    df.to_csv(out_path, index=False)
    print(f"\nWrote {len(df)} rows -> {out_path}")

    numeric_cols = ["roc_auc_raw", "roc_auc_temperature_scaled", "brier_raw", "brier_temperature_scaled",
                    "brier_platt_scaled", "ece_raw", "ece_temperature_scaled", "ece_platt_scaled"]
    summary = df.groupby(["encoder", "arm"])[numeric_cols].agg(["mean", "std"])
    print("\n=== Summary (mean +/- std over seeds) ===")
    print(summary)


if __name__ == "__main__":
    main()
