#!/usr/bin/env python3
"""Recall/threshold recalibration analysis for the classical and quantum
QGNN-v4 runs (GraphSAGE/GAT/GCN x matched_classical/angle_quantum/
amplitude_quantum, n=30 seeds each).

Corrected version (see docs/platform-audit/21-threshold-calibration-statistics-audit.md,
Findings 1-2). The previous version of this script:
  - labelled the `experiments/qgnn_v4/*_quantum_seed{seed}` runs as
    "amplitude_quantum" when they are in fact "angle_quantum" (confirmed by
    comparing their PR-AUC to `experiments/quantum_encoding/results/`, the
    directory tree `scripts/run_stage1_statistical_validation.py` actually
    uses for amplitude_quantum);
  - reimplemented Platt scaling with a regularized `LogisticRegression()`
    instead of the project's own unregularized, numerically-robust
    `recalibration.fit_platt_scaling`/`apply_platt_scaling`.
Both are fixed here; `RUN_PATTERNS` below is copied directly from
`run_stage1_statistical_validation.py`'s own mapping (the authoritative
source), not re-derived.

Motivation (unchanged): pooled test-set recall looked reasonable on
average but had huge seed-to-seed variance (std 20-36 points) alongside
bad calibration (ECE 27-35% for the quantum arms vs ~5% classical). That
pattern means a fixed 0.5 decision threshold is an unreliable operating
point for these models, not necessarily that their rankings (PR-AUC/
ROC-AUC) are bad.

This script is read-only / analysis-only: it reuses the already-saved
`predictions.csv` per run, fits the threshold and the Platt recalibration
on the VALIDATION split only, then re-evaluates on the TEST split --
never tunes anything on test labels. It trains no model and reuses
`scm_dataset.modeling.metrics.{compute_classification_metrics,
select_threshold}`, `scm_dataset.modeling.calibration.expected_calibration_error`,
and `scm_dataset.modeling.recalibration.{fit_platt_scaling,apply_platt_scaling}`
unmodified. It writes NEW files only -- it never overwrites any existing
production metrics/results file.

For every (encoder, arm, seed) it reports four evaluations on the SAME
test predictions:
  1. raw_fixed       : threshold=0.5, raw probabilities (matches every
                        existing production metrics.json in this repo)
  2. raw_tuned       : F1-optimal threshold selected on validation, raw
                        probabilities
  3. platt_fixed     : threshold=0.5, Platt-calibrated probabilities
  4. platt_tuned     : F1-optimal threshold selected on Platt-calibrated
                        validation probabilities, Platt-calibrated test
                        probabilities

Asserts PR-AUC/ROC-AUC are unchanged between raw and Platt-calibrated
probabilities for every single run (Platt scaling is strictly monotonic
when its fitted slope a>0, so it cannot change rank order; this is
checked, not assumed).

Writes (new files, nothing existing is touched):
  experiments/recalibration/per_seed_recalibration.csv
  experiments/recalibration/multiseed_summary.csv

Usage:
    python scripts/run_recall_recalibration_analysis.py
"""

from __future__ import annotations

import glob
import os
import sys

import numpy as np
import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from scm_dataset.modeling.calibration import expected_calibration_error  # noqa: E402
from scm_dataset.modeling.metrics import compute_classification_metrics, select_threshold  # noqa: E402
from scm_dataset.modeling.recalibration import apply_platt_scaling, fit_platt_scaling  # noqa: E402

OUT_DIR = os.path.join(REPO_ROOT, "experiments", "recalibration")
PER_SEED_PATH = os.path.join(OUT_DIR, "per_seed_recalibration.csv")
SUMMARY_PATH = os.path.join(OUT_DIR, "multiseed_summary.csv")

SEEDS = list(range(42, 72))  # 30 seeds, matching run_stage1_statistical_validation.py
SEEDS_5 = [s for s in SEEDS if s <= 46]
SEEDS_25 = [s for s in SEEDS if s > 46]

ENCODERS = ["hetero_graphsage", "gat", "gcn"]
ARMS = ["matched_classical", "angle_quantum", "amplitude_quantum"]

# Copied verbatim from `run_stage1_statistical_validation.py`'s own
# RUN_PATTERNS (the authoritative mapping) -- restricted to the two arms
# this analysis cares about (matched_classical as the classical control,
# angle_quantum/amplitude_quantum as the two quantum encodings). Each
# value is (pattern for seeds 42-46, pattern for seeds 47-71).
RUN_PATTERNS = {
    ("hetero_graphsage", "matched_classical"): (
        "experiments/qgnn_v4/20261116T*_primary_phase08_rerun_matched_classical_seed{seed}",
        "experiments/qgnn_v4/*_primary_ext_all_matched_classical_seed{seed}",
    ),
    ("hetero_graphsage", "angle_quantum"): (
        "experiments/qgnn_v4/20261116T*_primary_phase08_rerun_quantum_seed{seed}",
        "experiments/qgnn_v4/*_primary_ext_all_quantum_seed{seed}",
    ),
    ("hetero_graphsage", "amplitude_quantum"): (
        "experiments/quantum_encoding/results/*_primary_amplitude_seed{seed}",
        "experiments/quantum_encoding/results/*_primary_ext_all_amplitude_seed{seed}",
    ),
    ("gat", "matched_classical"): (
        "experiments/qgnn_v4/20261030T04*_gat_primary_gat_matched_classical_seed{seed}",
        "experiments/qgnn_v4/*gat_primary_ext_all_gat_matched_classical_seed{seed}",
    ),
    ("gat", "angle_quantum"): (
        "experiments/qgnn_v4/20261030T04*_gat_primary_gat_quantum_seed{seed}",
        "experiments/qgnn_v4/*gat_primary_ext_all_gat_quantum_seed{seed}",
    ),
    ("gat", "amplitude_quantum"): (
        "experiments/quantum_encoding/results/*_primary_gat_amplitude_seed{seed}",
        "experiments/quantum_encoding/results/*_primary_ext_all_gat_amplitude_seed{seed}",
    ),
    ("gcn", "matched_classical"): (
        "experiments/qgnn_v4/20261030T04*_gcn_primary_gcn_matched_classical_seed{seed}",
        "experiments/qgnn_v4/*gcn_primary_ext_all_gcn_matched_classical_seed{seed}",
    ),
    ("gcn", "angle_quantum"): (
        "experiments/qgnn_v4/20261030T04*_gcn_primary_gcn_quantum_seed{seed}",
        "experiments/qgnn_v4/*gcn_primary_ext_all_gcn_quantum_seed{seed}",
    ),
    ("gcn", "amplitude_quantum"): (
        "experiments/quantum_encoding/results/*_primary_gcn_amplitude_seed{seed}",
        "experiments/quantum_encoding/results/*_primary_ext_all_gcn_amplitude_seed{seed}",
    ),
}

EVAL_METRICS = ["pr_auc", "roc_auc", "f1", "precision", "recall", "accuracy", "brier_score"]


def _latest(pattern: str) -> str | None:
    matches = sorted(glob.glob(os.path.join(REPO_ROOT, pattern)))
    # Same disambiguation rule as run_stage1_statistical_validation.py:
    # the bare hetero_graphsage patterns can incidentally match a
    # seed44-as-source-seed cross-dataset run; exclude it.
    if "hetero_graphsage" in pattern and "gat" not in pattern and "gcn" not in pattern:
        matches = [m for m in matches if "seed44_seed" not in m]
    return matches[-1] if matches else None


def _run_dir(encoder: str, arm: str, seed: int) -> str:
    pattern_5seed, pattern_25seed = RUN_PATTERNS[(encoder, arm)]
    pattern = pattern_5seed if seed <= 46 else pattern_25seed
    run_dir = _latest(pattern.format(seed=seed))
    if run_dir is None:
        raise FileNotFoundError(f"no run found: encoder={encoder} arm={arm} seed={seed} pattern={pattern}")
    return run_dir


def _metrics_row(y_true: np.ndarray, y_prob: np.ndarray, threshold: float) -> dict:
    m = compute_classification_metrics(y_true, y_prob, threshold)
    row = {k: m[k] for k in EVAL_METRICS}
    row["threshold"] = threshold
    row["expected_calibration_error"] = expected_calibration_error(y_true, y_prob)
    return row


def evaluate_run(run_dir: str) -> dict:
    df = pd.read_csv(os.path.join(run_dir, "predictions.csv"))
    val = df[df["split"] == "validation"]
    test = df[df["split"] == "test"]
    val_y, val_p = val["actual_disruption"].to_numpy(), val["risk_probability"].to_numpy()
    test_y, test_p = test["actual_disruption"].to_numpy(), test["risk_probability"].to_numpy()

    out = {}

    # 1. raw_fixed: threshold=0.5, raw probabilities.
    for k, v in _metrics_row(test_y, test_p, threshold=0.5).items():
        out[f"raw_fixed_{k}"] = v

    # 2. raw_tuned: F1-optimal threshold selected on validation (raw probs).
    raw_thresh = select_threshold(val_y, val_p, policy="f1_optimal")
    for k, v in _metrics_row(test_y, test_p, threshold=raw_thresh).items():
        out[f"raw_tuned_{k}"] = v

    # Platt scaling: fit exclusively on validation predictions/labels,
    # apply to untouched test predictions (and to validation, only to
    # pick the calibrated-space threshold -- never touches test labels).
    a, b = fit_platt_scaling(val_p, val_y)
    calibrated_val_p = apply_platt_scaling(val_p, a, b)
    calibrated_test_p = apply_platt_scaling(test_p, a, b)

    # Invariance check: strictly monotonic Platt calibration (a>0) cannot
    # change PR-AUC/ROC-AUC. Assert it, rather than assume it.
    raw_metrics_check = compute_classification_metrics(test_y, test_p, threshold=0.5)
    platt_metrics_check = compute_classification_metrics(test_y, calibrated_test_p, threshold=0.5)
    if a > 0:
        assert np.isclose(raw_metrics_check["pr_auc"], platt_metrics_check["pr_auc"], atol=1e-10), (
            f"PR-AUC changed after monotonic Platt calibration in {run_dir}: "
            f"{raw_metrics_check['pr_auc']} vs {platt_metrics_check['pr_auc']}"
        )
        if raw_metrics_check["roc_auc"] is not None:
            assert np.isclose(raw_metrics_check["roc_auc"], platt_metrics_check["roc_auc"], atol=1e-10), (
                f"ROC-AUC changed after monotonic Platt calibration in {run_dir}: "
                f"{raw_metrics_check['roc_auc']} vs {platt_metrics_check['roc_auc']}"
            )
    out["platt_a"] = a
    out["platt_b"] = b
    out["platt_monotonic"] = bool(a > 0)

    # 3. platt_fixed: threshold=0.5, Platt-calibrated probabilities.
    for k, v in _metrics_row(test_y, calibrated_test_p, threshold=0.5).items():
        out[f"platt_fixed_{k}"] = v

    # 4. platt_tuned: F1-optimal threshold selected on Platt-calibrated
    # validation probabilities, applied to Platt-calibrated test probabilities.
    platt_thresh = select_threshold(val_y, calibrated_val_p, policy="f1_optimal")
    for k, v in _metrics_row(test_y, calibrated_test_p, threshold=platt_thresh).items():
        out[f"platt_tuned_{k}"] = v

    return out


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = []
    for encoder in ENCODERS:
        for arm in ARMS:
            seen_seeds = set()
            for seed in SEEDS:
                run_dir = _run_dir(encoder, arm, seed)  # raises if missing -- no silent gaps
                assert seed not in seen_seeds, f"duplicate seed {seed} for {encoder}/{arm}"
                seen_seeds.add(seed)
                row = {"encoder": encoder, "arm": arm, "seed": seed, "run_dir": os.path.relpath(run_dir, REPO_ROOT)}
                row.update(evaluate_run(run_dir))
                rows.append(row)
            assert seen_seeds == set(SEEDS), (
                f"{encoder}/{arm}: expected seeds {sorted(SEEDS)}, got {sorted(seen_seeds)} "
                f"(missing={sorted(set(SEEDS) - seen_seeds)}, extra={sorted(seen_seeds - set(SEEDS))})"
            )

    per_seed = pd.DataFrame(rows)
    assert len(per_seed) == len(ENCODERS) * len(ARMS) * len(SEEDS), (
        f"expected {len(ENCODERS) * len(ARMS) * len(SEEDS)} rows, got {len(per_seed)}"
    )
    # Every (encoder, arm, seed) triple must appear exactly once.
    dup = per_seed.duplicated(subset=["encoder", "arm", "seed"])
    assert not dup.any(), f"duplicate (encoder, arm, seed) rows:\n{per_seed[dup]}"

    per_seed.to_csv(PER_SEED_PATH, index=False)
    print(f"wrote {PER_SEED_PATH} ({len(per_seed)} rows, {len(ENCODERS)} encoders x {len(ARMS)} arms x {len(SEEDS)} seeds)")

    stage_metric_cols = [
        f"{stage}_{m}"
        for stage in ["raw_fixed", "raw_tuned", "platt_fixed", "platt_tuned"]
        for m in EVAL_METRICS + ["threshold", "expected_calibration_error"]
    ]
    # Mean/std over the 30 PER-SEED values -- never pooling predictions
    # across seeds before computing a metric.
    summary = per_seed.groupby(["encoder", "arm"])[stage_metric_cols].agg(["mean", "std", "count"])
    summary.to_csv(SUMMARY_PATH)
    print(f"wrote {SUMMARY_PATH}")

    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 60)
    recall_view = per_seed.groupby(["encoder", "arm"])[
        ["raw_fixed_recall", "raw_tuned_recall", "platt_fixed_recall", "platt_tuned_recall"]
    ].agg(["mean", "std"])
    print("\nRecall by stage (mean +/- std over 30 seeds):")
    print(recall_view.round(4))


if __name__ == "__main__":
    main()
