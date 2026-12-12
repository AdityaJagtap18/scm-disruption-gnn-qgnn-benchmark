#!/usr/bin/env python3
"""Phase 3D/3E/3F/3G -- entanglement ablation analysis. Read-only over
already-saved `predictions.csv`/`metrics.json` files: Q1 (none) and Q2
(ring) from the new `experiments/phase3_entanglement_ablation/` runs
this phase trained; Q3 (amplitude+strongly_entangling), Q4
(angle+strongly_entangling), and C1 (nonlinear3_h1 classical control)
are REUSED, unmodified, from the existing production/Stage-1/Stage-2
run directories (per the Phase 3A audit,
docs/platform-audit/22-phase3-entanglement-ablation-implementation-map.md)
-- this script never trains anything and never writes into any of
those existing directories.

Reuses, unmodified: `run_phase2_fixed_recall_evaluation.select_fixed_recall_threshold`
(the exact validation-only, never-test-leaking fixed-recall threshold
search Phase 2 built and tested), `scm_dataset.modeling.metrics`,
`calibration`, `significance`, `effect_size`,
`qgnn_research_validation.statistics.paired_permutation_test`, and
`qgnn_research_validation.nonlinear_control.CANDIDATE_CONFIGS`.

Writes only to `experiments/phase3_entanglement_ablation/` (CSVs,
`charts/`) and `docs/results/qgnn_research_validation/phase3/` -- never
touches Phase 1, Phase 2, or any production output.
"""

from __future__ import annotations

import glob
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
sys.path.insert(0, SCRIPT_DIR)

from scm_dataset.modeling.calibration import expected_calibration_error  # noqa: E402
from scm_dataset.modeling.effect_size import bootstrap_ci_paired, effect_size_paired  # noqa: E402
from scm_dataset.modeling.metrics import compute_classification_metrics  # noqa: E402
from scm_dataset.modeling.qgnn_research_validation.nonlinear_control import CANDIDATE_CONFIGS  # noqa: E402
from scm_dataset.modeling.qgnn_research_validation.statistics import paired_permutation_test  # noqa: E402
from scm_dataset.modeling.significance import holm_bonferroni_correction, paired_t_test, wilcoxon_signed_rank  # noqa: E402

from run_phase2_fixed_recall_evaluation import select_fixed_recall_threshold  # noqa: E402
from run_stage1_statistical_validation import RUN_PATTERNS as PRODUCTION_RUN_PATTERNS, _latest  # noqa: E402

OUT_DIR = os.path.join(REPO_ROOT, "experiments", "phase3_entanglement_ablation")
CHARTS_DIR = os.path.join(OUT_DIR, "charts")
DOC_DIR = os.path.join(REPO_ROOT, "docs", "results", "qgnn_research_validation", "phase3")
PHASE3_TRAIN_TAG = "phase3"
STAGE2_RUN_DIR = os.path.join(REPO_ROOT, "experiments", "qgnn_research_validation", "stage2_classical_controls")

SEEDS = list(range(42, 72))
ENCODERS = ["hetero_graphsage", "gat", "gcn"]
ENCODER_TAG = {"hetero_graphsage": "", "gat": "_gat", "gcn": "_gcn"}
ENCODER_LABEL = {"hetero_graphsage": "GraphSAGE", "gat": "GAT", "gcn": "GCN"}

CONFIGS = ["Q1_none", "Q2_ring", "Q3_strongly_entangling", "Q4_angle_strongly_entangling", "C1_nonlinear_classical"]
TARGET_RECALL = 0.90

COMPARISONS = [
    ("Q2_ring", "Q1_none"),
    ("Q3_strongly_entangling", "Q1_none"),
    ("Q2_ring", "Q3_strongly_entangling"),
    ("Q4_angle_strongly_entangling", "Q3_strongly_entangling"),
    ("Q3_strongly_entangling", "C1_nonlinear_classical"),
]
COMPARISON_METRICS = ["precision_at_90", "recall_at_90", "pr_auc", "roc_auc", "false_positive_rate_at_90"]

CONFIG_COLOR = {
    "Q1_none": "#8172B2", "Q2_ring": "#C44E52", "Q3_strongly_entangling": "#4C72B0",
    "Q4_angle_strongly_entangling": "#CCB974", "C1_nonlinear_classical": "#55A868",
}


def _phase3_run_dir(encoder: str, entanglement: str, seed: int) -> str | None:
    tag = ENCODER_TAG[encoder]
    pattern = os.path.join(OUT_DIR, f"*{PHASE3_TRAIN_TAG}{tag}_amplitude_{entanglement}_seed{seed}")
    matches = sorted(d for d in glob.glob(pattern) if os.path.isdir(d))
    return matches[-1] if matches else None


def _nonlinear_run_dir(encoder: str, config: str, seed: int) -> str | None:
    tag = ENCODER_TAG[encoder]
    pattern = os.path.join(STAGE2_RUN_DIR, f"*stage2{tag}_{config}_seed{seed}")
    matches = sorted(d for d in glob.glob(pattern) if os.path.isdir(d))
    return matches[-1] if matches else None


def run_dir_for(config: str, encoder: str, seed: int) -> str | None:
    if config == "Q1_none":
        return _phase3_run_dir(encoder, "none", seed)
    if config == "Q2_ring":
        return _phase3_run_dir(encoder, "ring", seed)
    if config == "Q3_strongly_entangling":
        pat5, pat25 = PRODUCTION_RUN_PATTERNS[(encoder, "amplitude_quantum")]
        return _latest((pat5 if seed <= 46 else pat25).format(seed=seed))
    if config == "Q4_angle_strongly_entangling":
        pat5, pat25 = PRODUCTION_RUN_PATTERNS[(encoder, "angle_quantum")]
        return _latest((pat5 if seed <= 46 else pat25).format(seed=seed))
    if config == "C1_nonlinear_classical":
        return _nonlinear_run_dir(encoder, "nonlinear3_h1", seed)
    raise ValueError(config)


def evaluate_run(run_dir: str) -> dict:
    df = pd.read_csv(os.path.join(run_dir, "predictions.csv"))
    val, test = df[df["split"] == "validation"], df[df["split"] == "test"]
    val_y, val_p = val["actual_disruption"].to_numpy(), val["risk_probability"].to_numpy()
    test_y, test_p = test["actual_disruption"].to_numpy(), test["risk_probability"].to_numpy()

    fixed = compute_classification_metrics(test_y, test_p, 0.5)
    sel = select_fixed_recall_threshold(val_y, val_p, TARGET_RECALL)
    row = {
        "pr_auc": fixed["pr_auc"], "roc_auc": fixed["roc_auc"],
        "fixed05_recall": fixed["recall"], "fixed05_precision": fixed["precision"],
        "fixed05_f1": fixed["f1"], "fixed05_accuracy": fixed["accuracy"],
        "brier_score": fixed["brier_score"], "ece": expected_calibration_error(test_y, test_p),
        "feasible_at_90": sel["feasible"], "threshold_at_90": sel["threshold"],
        "achieved_val_recall_at_90": sel["achieved_val_recall"],
    }
    if sel["feasible"]:
        m90 = compute_classification_metrics(test_y, test_p, sel["threshold"])
        cm = m90["confusion_matrix"]
        fpr = cm["fp"] / (cm["fp"] + cm["tn"]) if (cm["fp"] + cm["tn"]) > 0 else None
        row.update({
            "precision_at_90": m90["precision"], "recall_at_90": m90["recall"], "f1_at_90": m90["f1"],
            "accuracy_at_90": m90["accuracy"], "false_positive_rate_at_90": fpr,
        })
    else:
        row.update({"precision_at_90": None, "recall_at_90": None, "f1_at_90": None,
                     "accuracy_at_90": None, "false_positive_rate_at_90": None})
    return row


def build_per_seed() -> pd.DataFrame:
    rows, missing = [], []
    for encoder in ENCODERS:
        for config in CONFIGS:
            for seed in SEEDS:
                run_dir = run_dir_for(config, encoder, seed)
                if run_dir is None:
                    missing.append((encoder, config, seed))
                    continue
                row = {"encoder": encoder, "config": config, "seed": seed, "run_dir": os.path.relpath(run_dir, REPO_ROOT)}
                row.update(evaluate_run(run_dir))
                rows.append(row)
    if missing:
        print(f"WARNING: {len(missing)} missing (encoder, config, seed) combinations:")
        for m in missing[:20]:
            print("  ", m)
        if len(missing) > 20:
            print(f"  ... and {len(missing) - 20} more")
    df = pd.DataFrame(rows)
    return df, missing


def build_circuit_complexity() -> pd.DataFrame:
    rows = []
    for entanglement, config in [("none", "Q1_none"), ("ring", "Q2_ring"), ("strongly_entangling", "Q3_strongly_entangling")]:
        path = os.path.join(OUT_DIR, "circuit_metrics", f"amplitude_{entanglement}_circuit_metrics.json")
        if not os.path.exists(path):
            print(f"WARNING: missing circuit metrics file {path}")
            continue
        m = json.load(open(path))
        rows.append({
            "config": config, "encoding": "amplitude", "entanglement": entanglement,
            "n_qubits": m["measured"]["n_qubits"], "n_layers": m["measured"]["n_layers"],
            "trainable_quantum_parameters": m["trainable_quantum_parameters"],
            "total_gate_count": m["measured"]["total_gate_count"],
            "two_qubit_gate_count": m["measured"]["two_qubit_gate_count"],
            "circuit_depth": m["measured"]["circuit_depth"],
            "measurement_count": m["measurement_count"],
            "circuit_construction_time_seconds": m["measured"]["circuit_construction_time_seconds"],
            "circuit_execution_time_seconds_per_call": m["measured"]["circuit_execution_time_seconds_per_call"],
            "state_prep_decomposition_available": m["measured"]["state_prep_decomposition_available"],
            "device": "default.qubit (classical simulator -- CPU statevector, NOT physical quantum hardware)",
        })
    nl_params = CANDIDATE_CONFIGS["nonlinear3_h1"]
    rows.append({
        "config": "C1_nonlinear_classical", "encoding": "n/a (classical)", "entanglement": "n/a",
        "n_qubits": 0, "n_layers": "n/a",
        "trainable_quantum_parameters": 0,
        "total_gate_count": "n/a", "two_qubit_gate_count": "n/a", "circuit_depth": "n/a",
        "measurement_count": 0, "circuit_construction_time_seconds": None, "circuit_execution_time_seconds_per_call": None,
        "state_prep_decomposition_available": "n/a",
        "device": f"CPU (PyTorch); target_params={nl_params['target_params']}",
    })
    return pd.DataFrame(rows)


def paired_arrays(df: pd.DataFrame, encoder: str, config_b: str, config_a: str, metric: str):
    sub = df[df["encoder"] == encoder]
    a_rows = sub[sub["config"] == config_a].dropna(subset=[metric])
    b_rows = sub[sub["config"] == config_b].dropna(subset=[metric])
    common = sorted(set(a_rows["seed"]) & set(b_rows["seed"]))
    a_vals = a_rows.set_index("seed").loc[common, metric].to_numpy(dtype=float)
    b_vals = b_rows.set_index("seed").loc[common, metric].to_numpy(dtype=float)
    return a_vals, b_vals, common


def run_statistical_tests(df: pd.DataFrame) -> pd.DataFrame:
    rows_by_metric = {}
    for metric in COMPARISON_METRICS:
        family_rows = []
        for encoder in ENCODERS:
            for config_b, config_a in COMPARISONS:
                a_vals, b_vals, seeds = paired_arrays(df, encoder, config_b, config_a, metric)
                n = len(seeds)
                base = {"metric": metric, "encoder": encoder, "comparison": f"{config_b}_minus_{config_a}", "n_valid_pairs": n}
                if n < 3:
                    family_rows.append({**base, "mean_diff": None, "std_diff": None, "permutation_p_raw": None,
                                          "wilcoxon_statistic": None, "wilcoxon_p_raw": None, "t_statistic": None, "t_p_raw": None,
                                          "effect_size_name": None, "effect_size_value": None,
                                          "bootstrap_ci_95_lo": None, "bootstrap_ci_95_hi": None,
                                          "note": "fewer than 3 valid paired seeds -- test skipped"})
                    continue
                perm = paired_permutation_test(a_vals, b_vals, n_permutations=10000, seed=0)
                wstat, wp = wilcoxon_signed_rank(a_vals, b_vals)
                tstat, tp = paired_t_test(a_vals, b_vals)
                ename, eval_ = effect_size_paired(a_vals, b_vals)
                cilo, cihi = bootstrap_ci_paired(a_vals, b_vals, n_boot=10000, seed=0)
                family_rows.append({**base,
                    "mean_diff": float(np.mean(b_vals - a_vals)), "std_diff": float(np.std(b_vals - a_vals, ddof=1)) if n > 1 else 0.0,
                    "permutation_p_raw": perm["p_value"], "wilcoxon_statistic": wstat, "wilcoxon_p_raw": wp,
                    "t_statistic": tstat, "t_p_raw": tp, "effect_size_name": ename, "effect_size_value": eval_,
                    "bootstrap_ci_95_lo": cilo, "bootstrap_ci_95_hi": cihi, "note": ""})
        fam = pd.DataFrame(family_rows)
        valid = fam["permutation_p_raw"].notna()
        fam["permutation_p_holm"] = np.nan
        fam["wilcoxon_p_holm"] = np.nan
        fam["t_p_holm"] = np.nan
        if valid.any():
            fam.loc[valid, "permutation_p_holm"] = holm_bonferroni_correction(fam.loc[valid, "permutation_p_raw"].values)
            fam.loc[valid, "wilcoxon_p_holm"] = holm_bonferroni_correction(fam.loc[valid, "wilcoxon_p_raw"].values)
            fam.loc[valid, "t_p_holm"] = holm_bonferroni_correction(fam.loc[valid, "t_p_raw"].values)
        rows_by_metric[metric] = fam
    return pd.concat(rows_by_metric.values(), ignore_index=True)


def make_charts(per_seed: pd.DataFrame, circuit: pd.DataFrame) -> None:
    os.makedirs(CHARTS_DIR, exist_ok=True)

    def savefig(name):
        path = os.path.join(CHARTS_DIR, name)
        plt.tight_layout()
        plt.savefig(path, dpi=180, bbox_inches="tight")
        plt.close()
        print(f"wrote {path}")

    # 1: PR-AUC by configuration.
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(ENCODERS))
    width = 0.15
    for i, config in enumerate(CONFIGS):
        vals, errs = [], []
        for encoder in ENCODERS:
            sub = per_seed[(per_seed.encoder == encoder) & (per_seed.config == config)]
            vals.append(sub["pr_auc"].mean())
            errs.append(sub["pr_auc"].std())
        ax.bar(x + (i - 2) * width, vals, width, yerr=errs, capsize=3, label=config, color=CONFIG_COLOR[config])
    ax.set_xticks(x)
    ax.set_xticklabels([ENCODER_LABEL[e] for e in ENCODERS])
    ax.set_ylabel("PR-AUC (mean +/- std, n=30 seeds)")
    ax.set_title("PR-AUC by circuit configuration")
    ax.legend(fontsize=7, ncol=2)
    ax.set_ylim(0, 1)
    savefig("01_pr_auc_by_configuration.png")

    # 2: Precision at 90% recall by configuration.
    fig, ax = plt.subplots(figsize=(10, 5))
    for i, config in enumerate(CONFIGS):
        vals, errs = [], []
        for encoder in ENCODERS:
            sub = per_seed[(per_seed.encoder == encoder) & (per_seed.config == config) & (per_seed.feasible_at_90)]
            vals.append(sub["precision_at_90"].mean() if len(sub) else np.nan)
            errs.append(sub["precision_at_90"].std() if len(sub) else 0)
        ax.bar(x + (i - 2) * width, vals, width, yerr=errs, capsize=3, label=config, color=CONFIG_COLOR[config])
    ax.set_xticks(x)
    ax.set_xticklabels([ENCODER_LABEL[e] for e in ENCODERS])
    ax.set_ylabel("Precision at 90% target recall (mean +/- std)")
    ax.set_title("Precision at 90% target recall by circuit configuration")
    ax.legend(fontsize=7, ncol=2)
    savefig("02_precision_at_90pct_recall_by_configuration.png")

    # 3: Paired per-seed improvement distributions (Q3 - Q1, the primary entanglement-contribution test).
    fig, axes = plt.subplots(1, len(ENCODERS), figsize=(13, 5), sharey=True)
    for ax, encoder in zip(axes, ENCODERS):
        data, labels = [], []
        for config_b, config_a, label in [("Q2_ring", "Q1_none", "ring-none"),
                                            ("Q3_strongly_entangling", "Q1_none", "strong-none")]:
            a_vals, b_vals, seeds = paired_arrays(per_seed, encoder, config_b, config_a, "precision_at_90")
            if len(seeds):
                data.append(b_vals - a_vals)
                labels.append(label)
        if data:
            ax.boxplot(data, tick_labels=labels, showmeans=True)
        ax.axhline(0, color="gray", linestyle="--", linewidth=0.8)
        ax.set_title(ENCODER_LABEL[encoder])
    axes[0].set_ylabel("Per-seed precision@90%R diff")
    fig.suptitle("Paired per-seed improvement distributions (entanglement vs. none)")
    savefig("03_paired_per_seed_improvement_distributions.png")

    # 4: Circuit depth vs. predictive performance.
    fig, ax = plt.subplots(figsize=(7, 5))
    for encoder in ENCODERS:
        xs, ys = [], []
        for config, ent_row in [("Q1_none", "none"), ("Q2_ring", "ring"), ("Q3_strongly_entangling", "strongly_entangling")]:
            depth_row = circuit[circuit.entanglement == ent_row]
            if depth_row.empty:
                continue
            depth = depth_row["circuit_depth"].iloc[0]
            pr = per_seed[(per_seed.encoder == encoder) & (per_seed.config == config)]["pr_auc"].mean()
            xs.append(depth)
            ys.append(pr)
        ax.plot(xs, ys, "o-", label=ENCODER_LABEL[encoder])
    ax.set_xlabel("Circuit depth (measured, qml.specs)")
    ax.set_ylabel("Mean PR-AUC")
    ax.set_title("Circuit depth vs. predictive performance (amplitude encoding)")
    ax.legend(fontsize=8)
    savefig("04_depth_vs_performance.png")

    # 5: Qubit count vs. predictive performance -- not run (Phase 3C's qubit-count sweep
    # was deprioritized; see methodology doc's "what was NOT run" section). Chart is a
    # placeholder documenting that, not a fabricated sweep.
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.text(0.5, 0.5, "Qubit-count sweep (4/6/8 qubits) was not run this phase\n"
                       "(amplitude encoding's qubit count is fixed by N_REDUCED_FEATURES=6;\n"
                       "see phase3_methodology.md, Section 'What was not run').",
            ha="center", va="center", fontsize=10, wrap=True)
    ax.axis("off")
    savefig("05_qubit_count_vs_performance_NOT_RUN.png")

    # 6: Entanglement strategy comparison (precision@90, all encoders, Q1/Q2/Q3 only).
    fig, ax = plt.subplots(figsize=(8, 5))
    configs_63 = ["Q1_none", "Q2_ring", "Q3_strongly_entangling"]
    x2 = np.arange(len(configs_63))
    for encoder in ENCODERS:
        vals = []
        for config in configs_63:
            sub = per_seed[(per_seed.encoder == encoder) & (per_seed.config == config) & (per_seed.feasible_at_90)]
            vals.append(sub["precision_at_90"].mean() if len(sub) else np.nan)
        ax.plot(x2, vals, "o-", label=ENCODER_LABEL[encoder])
    ax.set_xticks(x2)
    ax.set_xticklabels(["none", "ring", "strongly_entangling"])
    ax.set_ylabel("Precision at 90% target recall")
    ax.set_title("Entanglement strategy comparison (amplitude encoding)")
    ax.legend(fontsize=8)
    savefig("06_entanglement_strategy_comparison.png")

    # 7: Training cost vs. predictive performance.
    fig, ax = plt.subplots(figsize=(7, 5))
    for ent_row, config in [("none", "Q1_none"), ("ring", "Q2_ring"), ("strongly_entangling", "Q3_strongly_entangling")]:
        row = circuit[circuit.entanglement == ent_row]
        if row.empty:
            continue
        cost = row["circuit_execution_time_seconds_per_call"].iloc[0]
        for encoder in ENCODERS:
            pr = per_seed[(per_seed.encoder == encoder) & (per_seed.config == config)]["pr_auc"].mean()
            ax.scatter(cost, pr, color=CONFIG_COLOR[config], label=f"{config}/{ENCODER_LABEL[encoder]}" if encoder == "hetero_graphsage" else None, s=60)
    ax.set_xlabel("Measured circuit execution time per call (s)")
    ax.set_ylabel("Mean PR-AUC")
    ax.set_title("Training/inference cost vs. predictive performance")
    ax.legend(fontsize=7)
    savefig("07_training_cost_vs_performance.png")

    # 8: Calibration comparison.
    fig, ax = plt.subplots(figsize=(10, 5))
    for i, config in enumerate(CONFIGS):
        vals = []
        for encoder in ENCODERS:
            sub = per_seed[(per_seed.encoder == encoder) & (per_seed.config == config)]
            vals.append(sub["ece"].mean())
        ax.bar(x + (i - 2) * width, vals, width, label=config, color=CONFIG_COLOR[config])
    ax.set_xticks(x)
    ax.set_xticklabels([ENCODER_LABEL[e] for e in ENCODERS])
    ax.set_ylabel("Expected calibration error (raw, 0.5 threshold)")
    ax.set_title("Calibration comparison by configuration")
    ax.legend(fontsize=7, ncol=2)
    savefig("08_calibration_comparison.png")

    # 9: Architecture-by-encoding interaction (heatmap-style: precision@90 by encoder x config).
    fig, ax = plt.subplots(figsize=(8, 5))
    mat = np.zeros((len(ENCODERS), len(CONFIGS)))
    for i, encoder in enumerate(ENCODERS):
        for j, config in enumerate(CONFIGS):
            sub = per_seed[(per_seed.encoder == encoder) & (per_seed.config == config) & (per_seed.feasible_at_90)]
            mat[i, j] = sub["precision_at_90"].mean() if len(sub) else np.nan
    im = ax.imshow(mat, cmap="viridis", aspect="auto")
    ax.set_xticks(range(len(CONFIGS)))
    ax.set_xticklabels(CONFIGS, rotation=30, ha="right", fontsize=8)
    ax.set_yticks(range(len(ENCODERS)))
    ax.set_yticklabels([ENCODER_LABEL[e] for e in ENCODERS])
    for i in range(len(ENCODERS)):
        for j in range(len(CONFIGS)):
            if not np.isnan(mat[i, j]):
                ax.text(j, i, f"{mat[i,j]:.2f}", ha="center", va="center", color="white", fontsize=8)
    fig.colorbar(im, label="Precision at 90% target recall")
    ax.set_title("Architecture x configuration interaction")
    savefig("09_architecture_encoding_interaction.png")


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(DOC_DIR, exist_ok=True)

    print("Building per-seed results (Q1/Q2 new, Q3/Q4/C1 reused)...")
    per_seed, missing = build_per_seed()
    per_seed_path = os.path.join(OUT_DIR, "phase3_per_seed_results.csv")
    per_seed.to_csv(per_seed_path, index=False)
    print(f"wrote {per_seed_path} ({len(per_seed)} rows, {len(missing)} missing combinations)")

    metric_cols = ["pr_auc", "roc_auc", "fixed05_recall", "fixed05_precision", "fixed05_f1", "fixed05_accuracy",
                   "brier_score", "ece", "precision_at_90", "recall_at_90", "f1_at_90", "accuracy_at_90",
                   "false_positive_rate_at_90"]
    summary = per_seed.groupby(["encoder", "config"])[metric_cols].agg(["mean", "std", "count"])
    feasibility = per_seed.groupby(["encoder", "config"])["feasible_at_90"].mean()
    feasibility_df = feasibility.to_frame()
    feasibility_df.columns = pd.MultiIndex.from_tuples([("feasible_at_90_fraction", "", "")])
    summary = pd.concat([summary, feasibility_df], axis=1)
    summary_path = os.path.join(OUT_DIR, "phase3_multiseed_summary.csv")
    summary.to_csv(summary_path)
    print(f"wrote {summary_path}")

    print("Circuit complexity...")
    circuit = build_circuit_complexity()
    circuit_path = os.path.join(OUT_DIR, "phase3_circuit_complexity.csv")
    circuit.to_csv(circuit_path, index=False)
    print(f"wrote {circuit_path}")

    print("Statistical tests...")
    stats_df = run_statistical_tests(per_seed)
    stats_path = os.path.join(OUT_DIR, "phase3_statistical_tests.csv")
    stats_df.to_csv(stats_path, index=False)
    print(f"wrote {stats_path} ({len(stats_df)} rows)")

    print("Charts...")
    make_charts(per_seed, circuit)

    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 30)
    print("\nFeasibility at 90% target recall:")
    print(per_seed.groupby(["encoder", "config"])["feasible_at_90"].mean().unstack("config"))
    print("\nPR-AUC by (encoder, config):")
    print(per_seed.groupby(["encoder", "config"])["pr_auc"].agg(["mean", "std", "count"]))


if __name__ == "__main__":
    main()
