"""Tests for run_stage5_rolling_split_experiment.py's rolling-origin
split construction (Stage 5 of the QGNN Research Validation master
prompt): confirms the "excluded" mechanism correctly partitions time
periods without ever mislabeling a period as train/validation/test."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from run_stage5_rolling_split_experiment import ROLLING_SPLITS, build_rolling_benchmark  # noqa: E402

from scm_dataset.modeling.config import load_config  # noqa: E402


@pytest.mark.parametrize("rolling_split", list(ROLLING_SPLITS))
def test_rolling_split_covers_every_period_with_no_gaps(rolling_split):
    config = load_config("configs/graphsage.yaml")
    benchmark, within_horizon = build_rolling_benchmark(config, rolling_split)
    full_split = benchmark.splits["temporal"]

    # Every period in [0, benchmark.horizon_periods) must have exactly one label.
    assert sorted(full_split["time"].unique()) == list(range(benchmark.horizon_periods))
    assert not full_split["time"].duplicated().any()


@pytest.mark.parametrize("rolling_split", list(ROLLING_SPLITS))
def test_rolling_split_train_precedes_validation_precedes_test(rolling_split):
    config = load_config("configs/graphsage.yaml")
    _, within_horizon = build_rolling_benchmark(config, rolling_split)
    train_max = within_horizon[within_horizon["split"] == "train"]["time"].max()
    val_min = within_horizon[within_horizon["split"] == "validation"]["time"].min()
    val_max = within_horizon[within_horizon["split"] == "validation"]["time"].max()
    test_min = within_horizon[within_horizon["split"] == "test"]["time"].min()
    assert train_max < val_min
    assert val_max < test_min


@pytest.mark.parametrize("rolling_split", list(ROLLING_SPLITS))
def test_rolling_split_excludes_everything_beyond_its_own_horizon(rolling_split):
    config = load_config("configs/graphsage.yaml")
    benchmark, within_horizon = build_rolling_benchmark(config, rolling_split)
    horizon = ROLLING_SPLITS[rolling_split]["horizon_periods"]
    full_split = benchmark.splits["temporal"]

    beyond = full_split[full_split["time"] >= horizon]
    within = full_split[full_split["time"] < horizon]
    assert (beyond["split"] == "excluded").all()
    assert (within["split"] != "excluded").all()
    assert "excluded" not in {"train", "validation", "test"}  # sanity: no collision with a real split name


def test_rolling1_and_rolling2_use_genuinely_different_horizons():
    config = load_config("configs/graphsage.yaml")
    _, within1 = build_rolling_benchmark(config, "rolling1")
    _, within2 = build_rolling_benchmark(config, "rolling2")
    assert within1["time"].max() < within2["time"].max()


def test_primary_split_file_on_disk_is_never_modified():
    """Confirms the in-memory substitution never touches the dataset's
    own saved split file -- the non-negotiable "do not change the
    primary dataset split" rule."""
    import hashlib

    path = "data/benchmark/scm_v1_black_swan_seed43/splits/temporal_split.csv"
    before = hashlib.sha256(open(path, "rb").read()).hexdigest()
    config = load_config("configs/graphsage.yaml")
    build_rolling_benchmark(config, "rolling1")
    after = hashlib.sha256(open(path, "rb").read()).hexdigest()
    assert before == after
