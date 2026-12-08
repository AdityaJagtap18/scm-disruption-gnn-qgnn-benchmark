#!/usr/bin/env python3
"""Phase 12 Item 4 (prompts/phases/12_CALIBRATION_AND_RISK_PRIORITIZATION.md,
extended roadmap): Spearman ranking stability, computed as THREE SEPARATE,
never-combined comparisons (per the user's explicit safeguard):

1. Across seeds: for the same (dataset, encoder, arm, split), pairwise
   Spearman correlation of per-row risk_probability between every pair of
   the 5 training seeds, aligned by (supplier_id, time) -- the test row
   set is identical across seeds for the same run type (verified: a
   row-for-row match), so this is a true apples-to-apples alignment, not
   an approximation.
2. Across training splits: for the same (encoder, arm, seed), Spearman
   correlation of SUPPLIER-LEVEL mean risk scores between the primary
   split's test predictions and the severity split's test predictions,
   aligned by supplier_id (the only key shared across the two splits'
   disjoint time windows).
3. Before/after recalibration: for every run, Spearman correlation
   between a run's raw test-split risk_probability and its temperature-
   and Platt-scaled counterparts (same calibrators Phase 03/Item 1 already
   fit -- recomputed here, not reusing a saved artifact, since the
   recalibration scripts never persisted row-level recalibrated arrays).
   This is a sanity check on monotonicity, not a calibration-quality
   measurement (that is Items 1/2/3's job, never blended with this).

All three outputs use `calibration_analysis.spearman_ranking_correlation`
unmodified. Reads only already-saved `predictions.csv` files; never
retrains or modifies any model.

Writes three separate CSVs under `experiments/recalibration/`:
`phase12_ranking_stability_across_seeds.csv`,
`phase12_ranking_stability_across_splits.csv`,
`phase12_ranking_stability_before_after_recal.csv`.

Usage:
    python scripts/run_phase12_ranking_stability.py
"""

from __future__ import annotations

import glob
import itertools
import os
import sys

import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from scm_dataset.modeling.calibration_analysis import spearman_ranking_correlation  # noqa: E402
from scm_dataset.modeling.recalibration import (  # noqa: E402
    apply_platt_scaling,
    apply_temperature_scaling,
    fit_platt_scaling,
    fit_temperature_scaling,
)

CLASSICAL_DIR = os.path.join(REPO_ROOT, "experiments", "classical_gnn")
QGNN_V4_DIR = os.path.join(REPO_ROOT, "experiments", "qgnn_v4")
OUT_DIR = os.path.join(REPO_ROOT, "experiments", "recalibration")
SEEDS = [42, 43, 44, 45, 46]

# (dataset, split) -> {(encoder, arm): pattern}. Reuses the exact patterns
# already validated in Items 1/2's scripts.
RUN_GROUPS = {
    ("seed43", "primary"): {
        ("gat", "own_classical_head"): os.path.join(CLASSICAL_DIR, "*_gat_seed{seed}"),
        ("gat", "matched_classical_control"): os.path.join(QGNN_V4_DIR, "*_gat_primary_gat_matched_classical_seed{seed}"),
        ("gat", "quantum_head"): os.path.join(QGNN_V4_DIR, "*_gat_primary_gat_quantum_seed{seed}"),
        ("gcn", "own_classical_head"): os.path.join(CLASSICAL_DIR, "*_gcn_seed{seed}"),
        ("gcn", "matched_classical_control"): os.path.join(QGNN_V4_DIR, "*_gcn_primary_gcn_matched_classical_seed{seed}"),
        ("gcn", "quantum_head"): os.path.join(QGNN_V4_DIR, "*_gcn_primary_gcn_quantum_seed{seed}"),
        ("graphsage", "own_classical_head"): os.path.join(CLASSICAL_DIR, "202611*_hetero_graphsage_seed{seed}"),
        ("graphsage", "matched_classical_control"): os.path.join(QGNN_V4_DIR, "20261116*_primary_phase08_rerun_matched_classical_seed{seed}"),
        ("graphsage", "quantum_head"): os.path.join(QGNN_V4_DIR, "20261116*_primary_phase08_rerun_quantum_seed{seed}"),
    },
    ("seed43", "severity"): {
        ("gat", "own_classical_head"): os.path.join(CLASSICAL_DIR, "202611*_gat_severity_seed{seed}"),
        ("gat", "matched_classical_control"): os.path.join(QGNN_V4_DIR, "202611*_gat_severity_gat_matched_classical_seed{seed}"),
        ("gat", "quantum_head"): os.path.join(QGNN_V4_DIR, "202611*_gat_severity_gat_quantum_seed{seed}"),
        ("gcn", "own_classical_head"): os.path.join(CLASSICAL_DIR, "202611*_gcn_severity_seed{seed}"),
        ("gcn", "matched_classical_control"): os.path.join(QGNN_V4_DIR, "202611*_gcn_severity_gcn_matched_classical_seed{seed}"),
        ("gcn", "quantum_head"): os.path.join(QGNN_V4_DIR, "202611*_gcn_severity_gcn_quantum_seed{seed}"),
        ("graphsage", "own_classical_head"): os.path.join(CLASSICAL_DIR, "202611*_hetero_graphsage_severity_seed{seed}"),
        ("graphsage", "matched_classical_control"): os.path.join(QGNN_V4_DIR, "20260914T142*_severity_matched_classical_seed{seed}"),
        ("graphsage", "quantum_head"): os.path.join(QGNN_V4_DIR, "20260914T142*_severity_quantum_seed{seed}"),
    },
    ("seed44", "primary"): {
        ("gat", "own_classical_head"): os.path.join(CLASSICAL_DIR, "*_gat_seed44_seed{seed}"),
        ("gcn", "own_classical_head"): os.path.join(CLASSICAL_DIR, "*_gcn_seed44_seed{seed}"),
    },
    ("seed44", "severity"): {
        ("gat", "own_classical_head"): os.path.join(CLASSICAL_DIR, "*_gat_severity_seed44_seed{seed}"),
        ("gcn", "own_classical_head"): os.path.join(CLASSICAL_DIR, "*_gcn_severity_seed44_seed{seed}"),
    },
}


def _latest_run_dir(pattern: str, seed: int) -> str | None:
    matches = sorted(glob.glob(pattern.format(seed=seed)))
    return matches[-1] if matches else None


def _load_test(run_dir: str) -> pd.DataFrame:
    preds = pd.read_csv(os.path.join(run_dir, "predictions.csv"))
    return preds[preds["split"] == "test"].sort_values(["supplier_id", "time"]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 1. Across seeds
# ---------------------------------------------------------------------------


def across_seeds_rows() -> list[dict]:
    rows = []
    for (dataset, split), arms in RUN_GROUPS.items():
        for (encoder, arm), pattern in arms.items():
            test_by_seed = {}
            for seed in SEEDS:
                run_dir = _latest_run_dir(pattern, seed)
                if run_dir is None:
                    continue
                test_by_seed[seed] = _load_test(run_dir)
            seeds_present = sorted(test_by_seed)
            for s1, s2 in itertools.combinations(seeds_present, 2):
                t1, t2 = test_by_seed[s1], test_by_seed[s2]
                if not t1[["supplier_id", "time"]].equals(t2[["supplier_id", "time"]]):
                    print(f"[warn] row-set mismatch dataset={dataset} split={split} encoder={encoder} arm={arm} seeds=({s1},{s2}) -- skipped")
                    continue
                result = spearman_ranking_correlation(t1["risk_probability"].values, t2["risk_probability"].values)
                rows.append({"dataset": dataset, "split": split, "encoder": encoder, "arm": arm,
                             "seed_a": s1, "seed_b": s2, **result})
    return rows


# ---------------------------------------------------------------------------
# 2. Across training splits (primary vs. severity), supplier-level
# ---------------------------------------------------------------------------


def across_splits_rows() -> list[dict]:
    rows = []
    for dataset in ["seed43", "seed44"]:
        primary_arms = RUN_GROUPS[(dataset, "primary")]
        severity_arms = RUN_GROUPS[(dataset, "severity")]
        for key in set(primary_arms) & set(severity_arms):
            encoder, arm = key
            for seed in SEEDS:
                p_dir = _latest_run_dir(primary_arms[key], seed)
                s_dir = _latest_run_dir(severity_arms[key], seed)
                if p_dir is None or s_dir is None:
                    continue
                p_test = _load_test(p_dir)
                s_test = _load_test(s_dir)
                p_supplier = p_test.groupby("supplier_id")["risk_probability"].mean()
                s_supplier = s_test.groupby("supplier_id")["risk_probability"].mean()
                common = sorted(set(p_supplier.index) & set(s_supplier.index))
                if len(common) < 2:
                    continue
                result = spearman_ranking_correlation(p_supplier.loc[common].values, s_supplier.loc[common].values)
                rows.append({"dataset": dataset, "encoder": encoder, "arm": arm, "seed": seed,
                             "n_common_suppliers": len(common), **result})
    return rows


# ---------------------------------------------------------------------------
# 3. Before/after recalibration (monotonicity sanity check)
# ---------------------------------------------------------------------------


def before_after_recal_rows() -> list[dict]:
    rows = []
    for (dataset, split), arms in RUN_GROUPS.items():
        for (encoder, arm), pattern in arms.items():
            for seed in SEEDS:
                run_dir = _latest_run_dir(pattern, seed)
                if run_dir is None:
                    continue
                preds = pd.read_csv(os.path.join(run_dir, "predictions.csv"))
                val = preds[preds["split"] == "validation"]
                test = preds[preds["split"] == "test"]
                val_probs, val_labels = val["risk_probability"].values, val["actual_disruption"].values
                test_probs = test["risk_probability"].values
                if len(set(val_labels.tolist())) < 2:
                    continue
                T = fit_temperature_scaling(val_probs, val_labels)
                a, b = fit_platt_scaling(val_probs, val_labels)
                test_temp = apply_temperature_scaling(test_probs, T)
                test_platt = apply_platt_scaling(test_probs, a, b)
                rows.append({"dataset": dataset, "split": split, "encoder": encoder, "arm": arm, "seed": seed,
                             "comparison": "raw_vs_temperature_scaled",
                             **spearman_ranking_correlation(test_probs, test_temp)})
                rows.append({"dataset": dataset, "split": split, "encoder": encoder, "arm": arm, "seed": seed,
                             "comparison": "raw_vs_platt_scaled",
                             **spearman_ranking_correlation(test_probs, test_platt)})
    return rows


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)

    seeds_df = pd.DataFrame(across_seeds_rows())
    seeds_df.to_csv(os.path.join(OUT_DIR, "phase12_ranking_stability_across_seeds.csv"), index=False)
    print(f"Across-seeds: {len(seeds_df)} seed-pair rows")
    print(seeds_df.groupby(["dataset", "split", "encoder", "arm"])["spearman_r"].agg(["mean", "min"]))

    splits_df = pd.DataFrame(across_splits_rows())
    splits_df.to_csv(os.path.join(OUT_DIR, "phase12_ranking_stability_across_splits.csv"), index=False)
    print(f"\nAcross-splits: {len(splits_df)} rows")
    print(splits_df.groupby(["dataset", "encoder", "arm"])["spearman_r"].agg(["mean", "min"]))

    recal_df = pd.DataFrame(before_after_recal_rows())
    recal_df.to_csv(os.path.join(OUT_DIR, "phase12_ranking_stability_before_after_recal.csv"), index=False)
    print(f"\nBefore/after recalibration: {len(recal_df)} rows")
    print(recal_df.groupby(["dataset", "split", "comparison"])["spearman_r"].agg(["mean", "min"]))


if __name__ == "__main__":
    main()
