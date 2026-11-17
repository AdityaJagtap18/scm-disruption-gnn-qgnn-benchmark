#!/usr/bin/env python3
"""Phase 12 (prompts/phases/12_CALIBRATION_AND_RISK_PRIORITIZATION.md,
extended roadmap): consolidates the EXISTING precision@K, recall@K,
lead-time, and false-alarm metrics for the own-classical-head primary and
severity runs (seed43 and seed44) into one table, alongside the
calibration/ranking-stability results from Items 1-4 -- per the user's
explicit instruction to "include existing precision@K, recall@K,
lead-time and false-alarm metrics in the consolidated analysis."

All three numbers already have dedicated, already-tested implementations
reused unmodified here:
- `risk_ranking_metrics.risk_ranking_summary` (precision@K / recall@K)
- `early_warning_metrics.false_alarms_per_window`
- lead time: reads the already-saved `early_warning.csv` per run (mean of
  its `warning_periods` column over non-null rows) rather than recomputing
  `evaluate.compute_warning_times` -- that function's output is already
  persisted per run and is read directly, not regenerated.

Writes `experiments/recalibration/phase12_consolidated_operational_metrics.csv`.

Usage:
    python scripts/run_phase12_consolidated_operational_metrics.py
"""

from __future__ import annotations

import glob
import os
import sys

import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from scm_dataset.modeling.early_warning_metrics import false_alarms_per_window  # noqa: E402
from scm_dataset.modeling.risk_ranking_metrics import risk_ranking_summary  # noqa: E402

CLASSICAL_DIR = os.path.join(REPO_ROOT, "experiments", "classical_gnn")
OUT_DIR = os.path.join(REPO_ROOT, "experiments", "recalibration")
SEEDS = [42, 43, 44, 45, 46]

RUN_PATTERNS = {
    ("seed43", "primary", "gat"): os.path.join(CLASSICAL_DIR, "*_gat_seed{seed}"),
    ("seed43", "primary", "gcn"): os.path.join(CLASSICAL_DIR, "*_gcn_seed{seed}"),
    ("seed43", "primary", "graphsage"): os.path.join(CLASSICAL_DIR, "202611*_hetero_graphsage_seed{seed}"),
    ("seed43", "severity", "gat"): os.path.join(CLASSICAL_DIR, "202611*_gat_severity_seed{seed}"),
    ("seed43", "severity", "gcn"): os.path.join(CLASSICAL_DIR, "202611*_gcn_severity_seed{seed}"),
    ("seed43", "severity", "graphsage"): os.path.join(CLASSICAL_DIR, "202611*_hetero_graphsage_severity_seed{seed}"),
    ("seed44", "primary", "gat"): os.path.join(CLASSICAL_DIR, "*_gat_seed44_seed{seed}"),
    ("seed44", "primary", "gcn"): os.path.join(CLASSICAL_DIR, "*_gcn_seed44_seed{seed}"),
    ("seed44", "severity", "gat"): os.path.join(CLASSICAL_DIR, "*_gat_severity_seed44_seed{seed}"),
    ("seed44", "severity", "gcn"): os.path.join(CLASSICAL_DIR, "*_gcn_severity_seed44_seed{seed}"),
}


def _latest_run_dir(pattern: str, seed: int) -> str | None:
    matches = sorted(glob.glob(pattern.format(seed=seed)))
    return matches[-1] if matches else None


def one_run(run_dir: str) -> dict:
    preds = pd.read_csv(os.path.join(run_dir, "predictions.csv"))
    ranking = risk_ranking_summary(preds, split="test", k_percents=(5.0, 10.0))
    alarms = false_alarms_per_window(preds, split="test")

    ew_path = os.path.join(run_dir, "early_warning.csv")
    lead_time = {"mean_warning_periods": None, "n_onsets_with_warning": 0, "n_onsets_total": 0}
    if os.path.exists(ew_path):
        ew = pd.read_csv(ew_path)
        lead_time["n_onsets_total"] = len(ew)
        warned = ew["warning_periods"].dropna()
        lead_time["n_onsets_with_warning"] = len(warned)
        lead_time["mean_warning_periods"] = float(warned.mean()) if len(warned) else None

    return {
        "run_dir": run_dir,
        "precision_at_5pct": ranking["k=5.0%"]["precision_at_k"],
        "recall_at_5pct": ranking["k=5.0%"]["recall_at_k"],
        "precision_at_10pct": ranking["k=10.0%"]["precision_at_k"],
        "recall_at_10pct": ranking["k=10.0%"]["recall_at_k"],
        "mean_false_alarms_per_window": alarms.get("mean"),
        "median_false_alarms_per_window": alarms.get("median"),
        "max_false_alarms_per_window": alarms.get("max"),
        **lead_time,
    }


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = []
    for (dataset, split, encoder), pattern in RUN_PATTERNS.items():
        for seed in SEEDS:
            run_dir = _latest_run_dir(pattern, seed)
            if run_dir is None:
                print(f"[skip] dataset={dataset} split={split} encoder={encoder} seed={seed}")
                continue
            row = one_run(run_dir)
            row.update({"dataset": dataset, "split": split, "encoder": encoder, "seed": seed})
            rows.append(row)
            print(f"[consolidated] dataset={dataset} split={split} encoder={encoder} seed={seed} -> {run_dir}")

    df = pd.DataFrame(rows)
    out_path = os.path.join(OUT_DIR, "phase12_consolidated_operational_metrics.csv")
    df.to_csv(out_path, index=False)
    print(f"\nWrote {len(df)} rows -> {out_path}")

    numeric_cols = ["precision_at_5pct", "recall_at_5pct", "precision_at_10pct", "recall_at_10pct",
                    "mean_false_alarms_per_window", "mean_warning_periods"]
    print("\n=== Mean over seeds, by (dataset, split, encoder) ===")
    print(df.groupby(["dataset", "split", "encoder"])[numeric_cols].mean())


if __name__ == "__main__":
    main()
