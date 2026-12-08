#!/usr/bin/env python3
"""Phase 12 Item 2 (prompts/phases/12_CALIBRATION_AND_RISK_PRIORITIZATION.md,
extended roadmap): severity-grouped ECE and Brier scores on severity-split
TEST predictions, for every (encoder, arm, seed) combination already
produced by Phase 01/02/06/11's severity-split training runs. Always
reports `n_examples`/`n_positive` per severity group via
`calibration_analysis.calibration_by_group`, including the
`small_group_warning` flag for groups below `SMALL_GROUP_THRESHOLD`.

Reads only already-saved `predictions.csv` and `config.yaml` files from
existing run directories plus the dataset's own `events.csv` (via
`_analysis_common.load_period_severity`, the same reconstruction already
verified zero-mismatch in Phase 10). Never retrains or modifies any model.

seed43 and seed44 (Phase 11 Workstream A's independently-composed
dataset) are processed and reported separately, never combined -- seed44
has own-head GAT/GCN only (no qgnn_v4 pipeline was run on seed44).

Writes `experiments/recalibration/phase12_severity_grouped_calibration.csv`.

Usage:
    python scripts/run_phase12_severity_calibration.py
"""

from __future__ import annotations

import glob
import os
import sys

import pandas as pd
import yaml

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from _analysis_common import load_period_severity  # noqa: E402

REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from scm_dataset.modeling.calibration_analysis import calibration_by_group  # noqa: E402

CLASSICAL_DIR = os.path.join(REPO_ROOT, "experiments", "classical_gnn")
QGNN_V4_DIR = os.path.join(REPO_ROOT, "experiments", "qgnn_v4")
OUT_DIR = os.path.join(REPO_ROOT, "experiments", "recalibration")

SEEDS = [42, 43, 44, 45, 46]

# Same severity-split run directories Phase 03's run_recalibration.py
# already recalibrates -- reused here unchanged, just grouped differently.
RUN_PATTERNS_SEED43 = {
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

RUN_PATTERNS_SEED44 = {
    ("gat", "own_classical_head"): os.path.join(CLASSICAL_DIR, "*_gat_severity_seed44_seed{seed}"),
    ("gcn", "own_classical_head"): os.path.join(CLASSICAL_DIR, "*_gcn_severity_seed44_seed{seed}"),
}


def _latest_run_dir(pattern: str, seed: int) -> str | None:
    matches = sorted(glob.glob(pattern.format(seed=seed)))
    return matches[-1] if matches else None


def _dataset_id_and_horizon(run_dir: str, test_preds: pd.DataFrame) -> tuple[str, int]:
    with open(os.path.join(run_dir, "config.yaml")) as f:
        cfg = yaml.safe_load(f)
    dataset_id = cfg["dataset"]["dataset_id"]
    horizon = int(test_preds["time"].max()) + 200
    return dataset_id, horizon


def severity_grouped_calibration_for_run(run_dir: str) -> pd.DataFrame | None:
    preds = pd.read_csv(os.path.join(run_dir, "predictions.csv"))
    test = preds[preds["split"] == "test"].copy()
    if test.empty or test["actual_disruption"].nunique() < 2:
        return None

    dataset_id, horizon = _dataset_id_and_horizon(run_dir, test)
    period_severity = load_period_severity(REPO_ROOT, dataset_id, horizon)
    if not period_severity:
        return None
    test["severity_level"] = test["time"].map(period_severity).fillna(0).astype(int)

    return calibration_by_group(
        test["actual_disruption"].values, test["risk_probability"].values, test["severity_level"].values,
    )


def _run_dataset(dataset: str, run_patterns: dict) -> list[pd.DataFrame]:
    frames = []
    for (encoder, arm), pattern in run_patterns.items():
        for seed in SEEDS:
            run_dir = _latest_run_dir(pattern, seed)
            if run_dir is None:
                print(f"[skip] dataset={dataset} no severity run found for encoder={encoder} arm={arm} seed={seed}")
                continue
            grouped = severity_grouped_calibration_for_run(run_dir)
            if grouped is None:
                print(f"[skip] dataset={dataset} encoder={encoder} arm={arm} seed={seed} -> no usable test predictions")
                continue
            grouped["dataset"] = dataset
            grouped["encoder"] = encoder
            grouped["arm"] = arm
            grouped["seed"] = seed
            grouped["run_dir"] = run_dir
            frames.append(grouped)
            print(f"[severity-grouped] dataset={dataset} encoder={encoder} arm={arm} seed={seed} "
                  f"-> {len(grouped)} severity groups from {run_dir}")
    return frames


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    frames = _run_dataset("seed43", RUN_PATTERNS_SEED43) + _run_dataset("seed44", RUN_PATTERNS_SEED44)
    df = pd.concat(frames, ignore_index=True)

    out_path = os.path.join(OUT_DIR, "phase12_severity_grouped_calibration.csv")
    df.to_csv(out_path, index=False)
    print(f"\nWrote {len(df)} rows -> {out_path}")

    n_small = int(df["small_group_warning"].sum())
    print(f"\n{n_small}/{len(df)} (encoder, arm, seed, severity-group) rows are below the "
          f"small-group threshold -- see small_group_warning column.")

    print("\n=== Mean Brier/ECE per (dataset, encoder, arm, severity group), averaged over seeds ===")
    summary = df.groupby(["dataset", "encoder", "arm", "group"])[["n_examples", "brier_score", "expected_calibration_error"]].mean()
    print(summary)


if __name__ == "__main__":
    main()
