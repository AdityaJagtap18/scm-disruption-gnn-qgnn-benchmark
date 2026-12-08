"""Independent verification that the real benchmark's severity/OOD split is
not a disguised temporal split, and that its on-disk labels match a
from-scratch reconstruction from raw events.csv.

Phase 01 of prompts/phases/01_SEVERITY_OOD_EVALUATION.md requires this to be
re-verified as a test, not taken on the strength of
docs/results/QGNN_V4_PHASE2B_EXTENDED_METRICS.md's prior ad hoc claim of a
"zero mismatch" check -- that check was never committed as a reusable test.
Skips if the real benchmark dataset isn't present on disk (e.g. a fresh
checkout without `data/benchmark/` materialized), since this is a
real-dataset validation test, not a synthetic-fixture unit test."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from _analysis_common import load_period_severity  # noqa: E402

DATASET_ID = "scm_v1_black_swan_seed43"
SPLITS_DIR = REPO_ROOT / "data" / "benchmark" / DATASET_ID / "splits"

requires_dataset = pytest.mark.skipif(
    not SPLITS_DIR.exists(),
    reason=f"data/benchmark/{DATASET_ID} not present on disk",
)


@requires_dataset
def test_severity_split_matches_reconstruction_from_raw_events():
    severity_csv = pd.read_csv(SPLITS_DIR / "severity_split.csv")
    horizon_periods = int(severity_csv["time"].max()) + 1

    reconstructed_max_severity = load_period_severity(str(REPO_ROOT), DATASET_ID, horizon_periods)
    assert reconstructed_max_severity, "load_period_severity returned no data -- events.csv missing or empty"

    mismatches = []
    for _, row in severity_csv.iterrows():
        t = int(row["time"])
        expected_split = "train" if reconstructed_max_severity.get(t, 0) <= 3 else "test"
        if expected_split != row["split"]:
            mismatches.append((t, reconstructed_max_severity.get(t), row["split"]))

    assert mismatches == [], (
        f"{len(mismatches)}/{len(severity_csv)} periods disagree between the "
        f"on-disk severity_split.csv and a from-scratch reconstruction from "
        f"events.csv: {mismatches[:10]}"
    )


@requires_dataset
def test_severity_split_is_not_equivalent_to_temporal_split():
    severity = pd.read_csv(SPLITS_DIR / "severity_split.csv").set_index("time")["split"]
    temporal = pd.read_csv(SPLITS_DIR / "temporal_split.csv").set_index("time")["split"]
    assert set(severity.index) == set(temporal.index)

    agreement = (severity == temporal).mean()
    assert agreement < 0.95, (
        f"severity_split and temporal_split agree on {agreement:.1%} of periods -- "
        "too close to being the same partition to call this a distinct OOD split"
    )

    severity_test_periods = set(severity[severity == "test"].index)
    temporal_test_periods = set(temporal[temporal == "test"].index)
    assert severity_test_periods != temporal_test_periods, (
        "severity_split's test periods are identical to temporal_split's test "
        "periods -- the severity split is not providing independent OOD coverage"
    )


@requires_dataset
def test_severity_test_periods_have_strictly_higher_severity_than_train():
    severity_csv = pd.read_csv(SPLITS_DIR / "severity_split.csv")
    horizon_periods = int(severity_csv["time"].max()) + 1
    reconstructed_max_severity = load_period_severity(str(REPO_ROOT), DATASET_ID, horizon_periods)

    train_times = severity_csv.loc[severity_csv["split"] == "train", "time"]
    test_times = severity_csv.loc[severity_csv["split"] == "test", "time"]
    assert len(test_times) > 0, "severity split produced zero test periods -- nothing to evaluate OOD generalization on"

    max_train_severity = max((reconstructed_max_severity.get(int(t), 0) for t in train_times), default=0)
    min_test_severity = min((reconstructed_max_severity.get(int(t), 0) for t in test_times), default=0)
    assert max_train_severity <= 3
    assert min_test_severity > 3
    assert min_test_severity > max_train_severity
