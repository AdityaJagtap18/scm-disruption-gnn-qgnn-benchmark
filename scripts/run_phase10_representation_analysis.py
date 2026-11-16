#!/usr/bin/env python3
"""Phase 10 (representation robustness, extended roadmap). Workstreams A
and C. Workstream B is not run here -- it reuses Phase 02's existing
`experiments/qgnn_v4/phase4_stage1_{gat,gcn}/representation_diagnostics.csv`
directly, unmodified, as the preserved historical baseline.

Workstream A: embedding norms, class separability (normalized centroid
distance -- NOT Cohen's d, see representation_analysis.py), and
distribution shift, for each encoder's OWN-split-trained embeddings
(primary-trained encoder on primary-split examples, severity-trained
encoder on severity-split examples) -- reusing
scripts/run_phase4_stage1_diagnostics.py's existing `load_v4_prepared`/
`to_xy` unmodified.

Workstream C: representation transfer -- extracts embeddings for the
SEVERITY split's examples using each encoder's PRIMARY-trained (not
severity-trained) frozen checkpoint, then fits new linear probes
EXCLUSIVELY on severity-train rows, evaluated on severity-test. No new
training; only a new combination of already-existing, frozen artifacts.

Reads only already-saved checkpoints/preprocessing artifacts. Never
retrains or modifies any model. Writes to `experiments/phase10/` (does
NOT touch `experiments/qgnn_v4/phase4_stage1_*/`, preserving Phase 02's
artifacts exactly as they are).

Usage:
    python scripts/run_phase10_representation_analysis.py
"""

from __future__ import annotations

import os

import numpy as np
import pandas as pd

from run_phase4_stage1_diagnostics import (  # noqa: E402 -- script-to-script import, same directory
    CLASSICAL_DIR,
    SEEDS,
    build_a1_models,
    load_v4_prepared,
    to_xy,
)

from _analysis_common import find_latest_encoder_checkpoint, load_period_severity  # noqa: E402

from scm_dataset.modeling.data import load_benchmark
from scm_dataset.modeling.graph_embedding_reduction import (
    extract_supplier_embeddings,
    load_frozen_encoder,
    prepare_frozen_encoder_input,
)
from scm_dataset.modeling.metrics import compute_classification_metrics
from scm_dataset.modeling.quantum import build_v4_prepared, load_quantum_v4_config
from scm_dataset.modeling.representation_analysis import (
    embedding_distribution_shift,
    embedding_l2_norms,
    normalized_centroid_distance,
    severity_grouped_separability,
)

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(REPO_ROOT, "experiments", "phase10")
PRIMARY_CONFIG = os.path.join(REPO_ROOT, "configs", "qgnn_v4.yaml")
SEVERITY_CONFIG = os.path.join(REPO_ROOT, "configs", "qgnn_v4_severity.yaml")


# ---------------------------------------------------------------------------
# Workstream A -- embedding norms, separability, distribution shift
# (own-split-trained encoder; no cross-split mixing here)
# ---------------------------------------------------------------------------


def workstream_a_one_run(encoder: str, split_name: str, config_path: str, seed: int) -> dict:
    config, benchmark, v4prepared, embedding_frame, checkpoint_dir = load_v4_prepared(
        config_path, seed, encoder_name=encoder,
    )
    X_train, y_train, _ = to_xy(v4prepared, "train")
    X_test, y_test, joined_test = to_xy(v4prepared, "test")

    train_norms = embedding_l2_norms(X_train)
    test_norms = embedding_l2_norms(X_test)
    train_sep = normalized_centroid_distance(X_train[y_train == 0], X_train[y_train == 1])
    test_sep = normalized_centroid_distance(X_test[y_test == 0], X_test[y_test == 1])
    shift = embedding_distribution_shift(X_train, X_test)

    row = {
        "encoder": encoder, "split": split_name, "seed": seed,
        "train_mean_norm": float(train_norms.mean()), "train_median_norm": float(np.median(train_norms)),
        "test_mean_norm": float(test_norms.mean()), "test_median_norm": float(np.median(test_norms)),
        "train_separability": train_sep, "test_separability": test_sep,
        "train_test_distribution_shift": shift,
    }

    severity_grouped = None
    if split_name == "severity":
        horizon = int(joined_test["time"].max()) + 200
        period_severity = load_period_severity(REPO_ROOT, config.dataset.dataset_id, horizon)
        severities = joined_test["time"].map(period_severity).fillna(0).astype(int).values
        severity_grouped = severity_grouped_separability(X_test, y_test, severities)
        severity_grouped["encoder"] = encoder
        severity_grouped["seed"] = seed

    return row, severity_grouped


# ---------------------------------------------------------------------------
# Workstream C -- representation transfer: PRIMARY-trained frozen encoder,
# SEVERITY-split examples, probes fit on severity-train only.
# ---------------------------------------------------------------------------


def load_cross_split_prepared(severity_config_path: str, seed: int, encoder_name: str):
    """Mirrors run_phase4_stage1_diagnostics.load_v4_prepared's body
    exactly, EXCEPT the checkpoint is resolved with split_suffix=None
    (the PRIMARY-trained checkpoint) while `config` still carries the
    SEVERITY split's example/label assignment -- the frozen encoder and
    its fitted preprocessor are never refit, only reused against a
    different set of (supplier, time) examples."""
    cfg = load_quantum_v4_config(severity_config_path)
    config = cfg.base
    config.model.name = encoder_name
    checkpoint_dir = find_latest_encoder_checkpoint(CLASSICAL_DIR, seed, model_tag=encoder_name, split_suffix=None)
    benchmark = load_benchmark(config.dataset.benchmark_path, config.dataset.dataset_id)
    prepared_full = prepare_frozen_encoder_input(config, benchmark, os.path.join(checkpoint_dir, "preprocessing"))
    encoder = load_frozen_encoder(os.path.join(checkpoint_dir, "model.pt"), prepared_full, model_name=encoder_name)
    assert all(not p.requires_grad for p in encoder.parameters()), "frozen encoder must have zero trainable parameters"
    all_times = sorted(prepared_full.examples["time"].unique())
    embedding_frame = extract_supplier_embeddings(encoder, prepared_full, all_times)
    v4prepared = build_v4_prepared(config, benchmark, prepared_full.examples, embedding_frame)
    return v4prepared, checkpoint_dir


# Primary-split (temporal) train covers t=0-72; severity-split test
# covers t=67-103 (confirmed from data/benchmark/.../splits/{temporal,
# severity}_split.csv) -- a 6-period overlap (t=67-72, 1,800 of 11,100
# severity-test rows, 16.2%) where the PRIMARY-trained encoder's weights
# received direct gradient signal from these exact (supplier, time)
# examples' true outcomes during primary training. This does not violate
# the probe-fitting leakage guard (the probe itself never sees severity-
# test rows during .fit()), but it does mean "transfer" is not perfectly
# clean at the encoder level for this subset. Metrics are reported both
# including and excluding this overlap window.
PRIMARY_TRAIN_SEVERITY_TEST_OVERLAP_TIMES = set(range(67, 73))


def workstream_c_one_run(encoder: str, seed: int) -> tuple[list[dict], dict]:
    v4prepared, primary_checkpoint_dir = load_cross_split_prepared(SEVERITY_CONFIG, seed, encoder)
    X_train, y_train, _ = to_xy(v4prepared, "train")
    X_test, y_test, joined_test = to_xy(v4prepared, "test")
    overlap_mask = joined_test["time"].isin(PRIMARY_TRAIN_SEVERITY_TEST_OVERLAP_TIMES).values
    clean_mask = ~overlap_mask

    # Leakage check evidence: record exact row counts used in .fit() calls
    # below, to be cross-checked against the severity split's known
    # train-count (13,200) independently in the test-evidence step.
    leakage_evidence = {
        "encoder": encoder, "seed": seed, "n_fit_rows": len(X_train), "n_eval_rows": len(X_test),
        "n_eval_rows_overlapping_primary_train_window": int(overlap_mask.sum()),
        "n_eval_rows_clean": int(clean_mask.sum()),
    }

    rows = []
    for model_name, model in build_a1_models().items():
        if model_name == "mlp":
            continue  # Workstream B's named methods are logistic regression, linear SVM, random forest only
        if len(np.unique(y_train)) < 2:
            continue
        model.fit(X_train, y_train)  # severity-TRAIN only -- X_test/y_test not in scope at this line
        prob_test = model.predict_proba(X_test)[:, 1]
        m_all = compute_classification_metrics(y_test, prob_test, threshold=0.5)
        m_clean = compute_classification_metrics(y_test[clean_mask], prob_test[clean_mask], threshold=0.5)
        rows.append({
            "encoder": encoder, "seed": seed, "model": model_name,
            "pr_auc": m_all["pr_auc"], "roc_auc": m_all["roc_auc"], "f1": m_all["f1"],
            "precision": m_all["precision"], "recall": m_all["recall"],
            "pr_auc_excluding_overlap": m_clean["pr_auc"], "roc_auc_excluding_overlap": m_clean["roc_auc"],
            "primary_checkpoint_dir": primary_checkpoint_dir,
        })
    return rows, leakage_evidence


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)

    a_rows, severity_grouped_frames = [], []
    for encoder in ["gat", "gcn"]:
        for split_name, config_path in [("primary", PRIMARY_CONFIG), ("severity", SEVERITY_CONFIG)]:
            for seed in SEEDS:
                print(f"[Workstream A] encoder={encoder} split={split_name} seed={seed}")
                row, severity_grouped = workstream_a_one_run(encoder, split_name, config_path, seed)
                a_rows.append(row)
                if severity_grouped is not None:
                    severity_grouped_frames.append(severity_grouped)

    a_df = pd.DataFrame(a_rows)
    a_df.to_csv(os.path.join(OUT_DIR, "phase10_workstream_a_embedding_analysis.csv"), index=False)
    sev_df = pd.concat(severity_grouped_frames, ignore_index=True)
    sev_df.to_csv(os.path.join(OUT_DIR, "phase10_workstream_a_severity_grouped_separability.csv"), index=False)
    print(f"\nWorkstream A: {len(a_df)} rows, {len(sev_df)} severity-grouped rows")

    c_rows, leakage_rows = [], []
    for encoder in ["gat", "gcn"]:
        for seed in SEEDS:
            print(f"[Workstream C] encoder={encoder} seed={seed}")
            rows, leakage_evidence = workstream_c_one_run(encoder, seed)
            c_rows.extend(rows)
            leakage_rows.append(leakage_evidence)

    c_df = pd.DataFrame(c_rows)
    c_df.to_csv(os.path.join(OUT_DIR, "phase10_workstream_c_transfer_probes.csv"), index=False)
    leakage_df = pd.DataFrame(leakage_rows)
    leakage_df.to_csv(os.path.join(OUT_DIR, "phase10_workstream_c_leakage_evidence.csv"), index=False)
    print(f"\nWorkstream C: {len(c_df)} rows")
    print(leakage_df)


if __name__ == "__main__":
    main()
