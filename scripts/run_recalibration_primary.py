#!/usr/bin/env python3
"""Phase 12 Item 1 (prompts/phases/12_CALIBRATION_AND_RISK_PRIORITIZATION.md,
extended roadmap): extends Phase 03's post-hoc recalibration to PRIMARY-split
predictions. `recalibration.py` is reused completely unchanged -- only the
run-directory patterns and output path differ from
`scripts/run_recalibration.py`, which covers the severity split.

Calibrators are fit on each run's own VALIDATION-split predictions only,
then applied to that run's TEST-split predictions -- never the other way
around. Reads only already-saved `predictions.csv` files; never retrains or
modifies any model or checkpoint.

Covers seed43 (own-head GAT/GCN/GraphSAGE + matched-classical-control/
quantum-head arms from qgnn_v4) and seed44 (own-head GAT/GCN only -- no
qgnn_v4 pipeline was run on seed44 in Phase 11, so no matched-classical or
quantum-head arm exists there). seed43 and seed44 rows are written with an
explicit `dataset` column and never combined into one aggregate.

Writes one new consolidated CSV
(`experiments/recalibration/phase12_primary_recalibration.csv`); the
severity-split file from Phase 03 is never touched.

Usage:
    python scripts/run_recalibration_primary.py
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

# seed43 (the project's original dataset instance): own-head + both qgnn_v4
# control arms, primary split. Patterns pick the LATEST matching run per
# seed (sorted, last) -- the same convention `run_recalibration.py` and
# `find_latest_encoder_checkpoint` already use.
RUN_PATTERNS_SEED43 = {
    ("gat", "own_classical_head"): os.path.join(CLASSICAL_DIR, "*_gat_seed{seed}"),
    ("gat", "matched_classical_control"): os.path.join(QGNN_V4_DIR, "*_gat_primary_gat_matched_classical_seed{seed}"),
    ("gat", "quantum_head"): os.path.join(QGNN_V4_DIR, "*_gat_primary_gat_quantum_seed{seed}"),
    ("gcn", "own_classical_head"): os.path.join(CLASSICAL_DIR, "*_gcn_seed{seed}"),
    ("gcn", "matched_classical_control"): os.path.join(QGNN_V4_DIR, "*_gcn_primary_gcn_matched_classical_seed{seed}"),
    ("gcn", "quantum_head"): os.path.join(QGNN_V4_DIR, "*_gcn_primary_gcn_quantum_seed{seed}"),
    ("graphsage", "own_classical_head"): os.path.join(CLASSICAL_DIR, "202611*_hetero_graphsage_seed{seed}"),
    ("graphsage", "matched_classical_control"): os.path.join(QGNN_V4_DIR, "20261116*_primary_phase08_rerun_matched_classical_seed{seed}"),
    ("graphsage", "quantum_head"): os.path.join(QGNN_V4_DIR, "20261116*_primary_phase08_rerun_quantum_seed{seed}"),
}

# seed44 (Phase 11 Workstream A's independently-composed dataset): own-head
# GAT/GCN only. No qgnn_v4 pipeline was ever run on seed44, so no
# matched-classical-control or quantum-head arm exists for it -- this is a
# real coverage gap, not an omission, and is reported as such.
RUN_PATTERNS_SEED44 = {
    ("gat", "own_classical_head"): os.path.join(CLASSICAL_DIR, "*_gat_seed44_seed{seed}"),
    ("gcn", "own_classical_head"): os.path.join(CLASSICAL_DIR, "*_gcn_seed44_seed{seed}"),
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


def _run_dataset(dataset: str, run_patterns: dict) -> list[dict]:
    rows = []
    for (encoder, arm), pattern in run_patterns.items():
        for seed in SEEDS:
            run_dir = _latest_run_dir(pattern, seed)
            if run_dir is None:
                print(f"[skip] dataset={dataset} no run found for encoder={encoder} arm={arm} seed={seed} (pattern={pattern})")
                continue
            print(f"[recalibrate] dataset={dataset} encoder={encoder} arm={arm} seed={seed} -> {run_dir}")
            result = recalibrate_one_run(run_dir)
            result.update({"dataset": dataset, "encoder": encoder, "arm": arm, "seed": seed})
            rows.append(result)
    return rows


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = _run_dataset("seed43", RUN_PATTERNS_SEED43) + _run_dataset("seed44", RUN_PATTERNS_SEED44)

    df = pd.DataFrame(rows)
    out_path = os.path.join(OUT_DIR, "phase12_primary_recalibration.csv")
    df.to_csv(out_path, index=False)
    print(f"\nWrote {len(df)} rows -> {out_path}")

    numeric_cols = ["roc_auc_raw", "roc_auc_temperature_scaled", "brier_raw", "brier_temperature_scaled",
                    "brier_platt_scaled", "ece_raw", "ece_temperature_scaled", "ece_platt_scaled"]
    summary = df.groupby(["dataset", "encoder", "arm"])[numeric_cols].agg(["mean", "std"])
    print("\n=== Summary (mean +/- std over seeds), seed43 and seed44 reported separately ===")
    print(summary)


if __name__ == "__main__":
    main()
