#!/usr/bin/env python3
"""Phase 12 Item 3 (prompts/phases/12_CALIBRATION_AND_RISK_PRIORITIZATION.md,
extended roadmap): calibration transfer. Phase 10's Workstream C only ever
saved AGGREGATE PR-AUC/ROC-AUC/F1 for its cross-split transfer probes
(`experiments/phase10/phase10_workstream_c_transfer_probes.csv`) -- no raw
per-row predictions were persisted, so Brier score and ECE cannot be
recovered from that file. This script RE-DERIVES the identical per-row
predictions by re-calling Phase 10's own, already-approved
`load_cross_split_prepared` / `to_xy` / `build_a1_models` pipeline
unchanged: the PRIMARY-trained frozen GAT/GCN encoder's weights are never
touched; only a fresh sklearn probe (logistic regression / linear SVM /
random forest) is fit on severity-TRAIN embeddings, exactly as Phase 10
did. This is the same deterministic computation already run and approved
in Phase 10 -- no new training or checkpoint modification is introduced by
re-running it to read out probabilities instead of only aggregate metrics.

For each transfer probe's severity-test predictions, computes Brier score
and ECE (`calibration.compute_calibration`), both on the full severity-test
population and excluding Phase 10's confirmed 16.2% primary-train/
severity-test time-window overlap
(`PRIMARY_TRAIN_SEVERITY_TEST_OVERLAP_TIMES`).

Compares against the WITHIN-SPLIT severity-trained model's own calibration
on the same evaluation population wherever possible: the already-saved
`predictions.csv` from each encoder's own severity-split training run
(Phase 01), read directly, never retrained. The two model families (a
frozen-embedding sklearn probe vs. an end-to-end-trained GNN head) are
reported side by side, never blended into one number -- each row's
`source` column says which.

Writes `experiments/recalibration/phase12_calibration_transfer.csv`.

Usage:
    python scripts/run_phase12_calibration_transfer.py
"""

from __future__ import annotations

import glob
import os
import sys

import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from run_phase4_stage1_diagnostics import SEEDS, build_a1_models, to_xy  # noqa: E402
from run_phase10_representation_analysis import (  # noqa: E402
    PRIMARY_TRAIN_SEVERITY_TEST_OVERLAP_TIMES,
    SEVERITY_CONFIG,
    load_cross_split_prepared,
)

REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from scm_dataset.modeling.calibration import compute_calibration  # noqa: E402

CLASSICAL_DIR = os.path.join(REPO_ROOT, "experiments", "classical_gnn")
OUT_DIR = os.path.join(REPO_ROOT, "experiments", "recalibration")

WITHIN_SPLIT_PATTERNS = {
    "gat": os.path.join(CLASSICAL_DIR, "202611*_gat_severity_seed{seed}"),
    "gcn": os.path.join(CLASSICAL_DIR, "202611*_gcn_severity_seed{seed}"),
}


def _latest_run_dir(pattern: str, seed: int) -> str | None:
    matches = sorted(glob.glob(pattern.format(seed=seed)))
    return matches[-1] if matches else None


def _calibration_row(y_true, y_prob, **extra) -> dict:
    n = len(y_true)
    if n == 0 or len(set(y_true.tolist())) < 2:
        return {"n_examples": n, "brier_score": None, "expected_calibration_error": None, **extra}
    cal = compute_calibration(y_true, y_prob)
    return {"n_examples": n, "n_positive": int(sum(y_true)), "brier_score": cal["brier_score"],
            "expected_calibration_error": cal["expected_calibration_error"], **extra}


def transfer_probe_rows(encoder: str, seed: int) -> list[dict]:
    v4prepared, primary_checkpoint_dir = load_cross_split_prepared(SEVERITY_CONFIG, seed, encoder)
    X_train, y_train, _ = to_xy(v4prepared, "train")
    X_test, y_test, joined_test = to_xy(v4prepared, "test")
    overlap_mask = joined_test["time"].isin(PRIMARY_TRAIN_SEVERITY_TEST_OVERLAP_TIMES).values
    clean_mask = ~overlap_mask

    rows = []
    for model_name, model in build_a1_models().items():
        if model_name == "mlp" or len(set(y_train.tolist())) < 2:
            continue
        model.fit(X_train, y_train)  # severity-TRAIN only, same as Phase 10
        prob_test = model.predict_proba(X_test)[:, 1]
        rows.append(_calibration_row(
            y_test, prob_test, source="transfer_probe", encoder=encoder, model=model_name, seed=seed,
            overlap_scope="full_severity_test", primary_checkpoint_dir=primary_checkpoint_dir,
        ))
        rows.append(_calibration_row(
            y_test[clean_mask], prob_test[clean_mask], source="transfer_probe", encoder=encoder, model=model_name,
            seed=seed, overlap_scope="excluding_primary_train_overlap", primary_checkpoint_dir=primary_checkpoint_dir,
        ))
    return rows


def within_split_rows(encoder: str, seed: int) -> list[dict]:
    run_dir = _latest_run_dir(WITHIN_SPLIT_PATTERNS[encoder], seed)
    if run_dir is None:
        return []
    preds = pd.read_csv(os.path.join(run_dir, "predictions.csv"))
    test = preds[preds["split"] == "test"]
    overlap_mask = test["time"].isin(PRIMARY_TRAIN_SEVERITY_TEST_OVERLAP_TIMES).values
    clean_mask = ~overlap_mask

    rows = [
        _calibration_row(
            test["actual_disruption"].values, test["risk_probability"].values,
            source="within_split_trained", encoder=encoder, model="own_classical_head", seed=seed,
            overlap_scope="full_severity_test", primary_checkpoint_dir=run_dir,
        ),
        _calibration_row(
            test["actual_disruption"].values[clean_mask], test["risk_probability"].values[clean_mask],
            source="within_split_trained", encoder=encoder, model="own_classical_head", seed=seed,
            overlap_scope="excluding_primary_train_overlap", primary_checkpoint_dir=run_dir,
        ),
    ]
    return rows


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = []
    for encoder in ["gat", "gcn"]:
        for seed in SEEDS:
            print(f"[calibration-transfer] encoder={encoder} seed={seed}")
            rows.extend(transfer_probe_rows(encoder, seed))
            rows.extend(within_split_rows(encoder, seed))

    df = pd.DataFrame(rows)
    out_path = os.path.join(OUT_DIR, "phase12_calibration_transfer.csv")
    df.to_csv(out_path, index=False)
    print(f"\nWrote {len(df)} rows -> {out_path}")

    print("\n=== Mean Brier/ECE per (source, encoder, model, overlap_scope), averaged over seeds ===")
    summary = df.groupby(["source", "encoder", "model", "overlap_scope"])[["n_examples", "brier_score", "expected_calibration_error"]].mean()
    print(summary)


if __name__ == "__main__":
    main()
