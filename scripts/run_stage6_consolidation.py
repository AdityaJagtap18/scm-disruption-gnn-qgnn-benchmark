#!/usr/bin/env python3
"""QGNN Research Validation master prompt, Stage 6: pure consolidation of
already-computed results from Stages 1-5 into one tidy long-format CSV
(`docs/results/qgnn_research_validation/QGNN_RESEARCH_RESULTS.csv`).

No new training, no new statistical computation -- every value here is
read directly from a CSV already written and reported by an earlier
stage. Kept "long" (one row per (table, encoder, comparison, metric))
rather than wide, so no two non-comparable numbers (e.g. a 3-qubit gate
count and a 6-qubit PR-AUC) are ever compressed into the same cell --
the six separate, human-readable tables (A-F) belong in
`QGNN_PAPER_RESULTS_TABLES.md`, built from this same CSV.

Usage:
    python scripts/run_stage6_consolidation.py
"""

from __future__ import annotations

import os

import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC_DIR = os.path.join(REPO_ROOT, "docs", "results", "qgnn_research_validation")

rows = []


def add(table, encoder, comparison, metric, value, n, notes=""):
    rows.append({
        "table": table, "encoder": encoder, "comparison": comparison,
        "metric": metric, "value": value, "n": n, "notes": notes,
    })


# ---------------------------------------------------------------------------
# Table A: classical vs hybrid-quantum predictive performance (Stage 1 means)
# ---------------------------------------------------------------------------
stage1 = pd.read_csv(os.path.join(REPO_ROOT, "experiments", "qgnn_research_validation",
                                   "stage1_statistical_validation", "per_seed_metrics.csv"))
for (encoder, arm), g in stage1.groupby(["encoder", "arm"]):
    add("A_predictive_performance", encoder, arm, "pr_auc_mean", float(g["pr_auc"].mean()), len(g))
    add("A_predictive_performance", encoder, arm, "pr_auc_std", float(g["pr_auc"].std()), len(g))

# ---------------------------------------------------------------------------
# Table B: statistical significance and effect sizes (Stage 1 + Stage 2)
# ---------------------------------------------------------------------------
stat1 = pd.read_csv(os.path.join(DOC_DIR, "STATISTICAL_RESULTS.csv"))
for _, r in stat1.iterrows():
    add("B_significance_effect_size", r["encoder"], r["comparison"], "mean_diff", float(r["mean_diff"]), int(r["n_pairs"]))
    add("B_significance_effect_size", r["encoder"], r["comparison"], "cohens_d", float(r["effect_size_value"]), int(r["n_pairs"]))
    add("B_significance_effect_size", r["encoder"], r["comparison"], "permutation_p_holm", float(r["permutation_p_holm"]), int(r["n_pairs"]))
    add("B_significance_effect_size", r["encoder"], r["comparison"], "wilcoxon_p_holm", float(r["wilcoxon_p_holm"]), int(r["n_pairs"]))

stat2 = pd.read_csv(os.path.join(DOC_DIR, "CLASSICAL_VS_QUANTUM_REPORT.csv"))
for _, r in stat2.iterrows():
    add("B_significance_effect_size", r["encoder"], r["comparison"], "mean_diff", float(r["mean_diff"]), int(r["n_pairs"]),
        notes=f"nonlinear_config={r['nonlinear_config']}")
    add("B_significance_effect_size", r["encoder"], r["comparison"], "cohens_d", float(r["effect_size_value"]), int(r["n_pairs"]),
        notes=f"nonlinear_config={r['nonlinear_config']}")
    add("B_significance_effect_size", r["encoder"], r["comparison"], "permutation_p_holm", float(r["permutation_p_holm"]), int(r["n_pairs"]),
        notes=f"nonlinear_config={r['nonlinear_config']}")

# ---------------------------------------------------------------------------
# Table C: quantum representation quality (Stage 3)
# ---------------------------------------------------------------------------
repr_df = pd.read_csv(os.path.join(DOC_DIR, "QUANTUM_REPRESENTATION_STATISTICS.csv"))
for (encoder, arm), g in repr_df.groupby(["encoder", "arm"]):
    add("C_representation_quality", encoder, arm, "silhouette_score_mean", float(g["silhouette_score"].mean()), len(g))
    add("C_representation_quality", encoder, arm, "silhouette_score_std", float(g["silhouette_score"].std()), len(g))

probe_df = pd.read_csv(os.path.join(DOC_DIR, "REPRESENTATION_PROBE_RESULTS.csv"))
for (encoder, arm), g in probe_df.groupby(["encoder", "arm"]):
    add("C_representation_quality", encoder, arm, "linear_probe_test_roc_auc_mean", float(g["linear_probe_test_roc_auc"].mean()), len(g))
    add("C_representation_quality", encoder, arm, "final_head_test_roc_auc_mean", float(g["final_head_test_roc_auc"].mean()), len(g))
    add("C_representation_quality", encoder, arm, "probe_vs_final_head_gap",
        float((g["final_head_test_roc_auc"] - g["linear_probe_test_roc_auc"]).mean()), len(g))

pert_df = pd.read_csv(os.path.join(DOC_DIR, "REPRESENTATION_PERTURBATION_SENSITIVITY.csv"))
for (encoder, arm), g in pert_df.groupby(["encoder", "arm"]):
    add("C_representation_quality", encoder, arm, "perturbation_sensitivity_mean_expval_change",
        float(g["mean_expval_change"].mean()), len(g), notes="epsilon=0.01")

# ---------------------------------------------------------------------------
# Table D: circuit resources and transpilation (Stage 4, encoder-agnostic circuit cost
# + per-encoder PR-AUC at each qubit-budget configuration)
# ---------------------------------------------------------------------------
cost_df = pd.read_csv(os.path.join(DOC_DIR, "CIRCUIT_COST_BREAKDOWN.csv"))
for _, r in cost_df.iterrows():
    cfg = r["config"]
    for metric in ["n_qubits", "pennylane_total_gates", "pennylane_depth",
                   "qiskit_transpiled_two_qubit_gates", "qiskit_transpiled_depth", "qiskit_transpiled_total_gates"]:
        add("D_circuit_resources", "all_encoders", cfg, metric, float(r[metric]), 1)
    for encoder_col, encoder_name in [("pr_auc_graphsage", "hetero_graphsage"), ("pr_auc_gat", "gat"), ("pr_auc_gcn", "gcn")]:
        add("D_circuit_resources", encoder_name, cfg, "pr_auc_mean_n30", float(r[encoder_col]), 30)

# ---------------------------------------------------------------------------
# Table E: execution cost (qualitative/benchmarked backend findings, Phases 13-15;
# no new numeric CSV exists for this stage of the roadmap -- summarized directly
# from docs/results/PHASE_13/14/15 reports, which remain the source of record)
# ---------------------------------------------------------------------------
add("E_execution_cost", "all_encoders", "default_qubit_backprop_vs_lightning_gpu", "relative_slowdown_of_gpu_backend", None, None,
    notes="lightning.gpu measured 1.6x-340x SLOWER than default.qubit+backprop across circuit sizes tested (Phase 13); "
          "see docs/results/PHASE_13_PENNYLANE_GPU_REPORT.md")
add("E_execution_cost", "all_encoders", "cudaq_vs_lightning_gpu_estimated_full_training_step", "relative_slowdown_estimate", 4.4, None,
    notes="CUDA-Q has lower per-call overhead but lacks an adjoint gradient method usable in this training loop; "
          "estimated ~4.4x worse than lightning.gpu for a full training step (Phase 14)")
add("E_execution_cost", "all_encoders", "cross_backend_recommendation", "recommended_backend", None, None,
    notes="default.qubit+backprop (CPU, PennyLane) remains fastest/most practical across all backends benchmarked "
          "(Phase 15 cross-backend comparative evaluation)")
add("E_execution_cost", "all_encoders", "lightning_gpu_amplitude_encoding_device_matrix_spotcheck", "execution_outcome", None, None,
    notes="lightning.gpu FAILED outright for amplitude encoding (ValueError: state_vector has to be of norm 1.0, got norm(s) nan); "
          "angle/basis encoding timed out at 300s (Quantum Encoding extension device-matrix spot check)")

# ---------------------------------------------------------------------------
# Table F: temporal generalization (Stage 5)
# ---------------------------------------------------------------------------
temp_df = pd.read_csv(os.path.join(DOC_DIR, "TEMPORAL_GENERALIZATION_RESULTS.csv"))
for _, r in temp_df.iterrows():
    for col in ["primary_5seed_mean", "rolling1_mean", "rolling2_mean"]:
        add("F_temporal_generalization", r["encoder"], r["arm"], col, float(r[col]), 5)

temp_stat_df = pd.read_csv(os.path.join(DOC_DIR, "TEMPORAL_GENERALIZATION_STATISTICAL_TESTS.csv"))
for _, r in temp_stat_df.iterrows():
    add("F_temporal_generalization", r["encoder"], f"{r['rolling_split']}_{r['comparison']}",
        "permutation_p_holm", float(r["permutation_p_holm"]), int(r["n_pairs"]))
    add("F_temporal_generalization", r["encoder"], f"{r['rolling_split']}_{r['comparison']}",
        "mean_diff", float(r["mean_diff"]), int(r["n_pairs"]))

# ---------------------------------------------------------------------------
out = pd.DataFrame(rows)
out_path = os.path.join(DOC_DIR, "QGNN_RESEARCH_RESULTS.csv")
out.to_csv(out_path, index=False)
print(f"Wrote {len(out)} rows -> {out_path}")
print(out["table"].value_counts().to_string())
