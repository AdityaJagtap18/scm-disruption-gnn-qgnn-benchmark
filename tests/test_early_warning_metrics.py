"""Tests for modeling/early_warning_metrics.py (Phase 09 Workstream D):
precision-at-fixed-recall, recall-at-fixed-precision, and false-alarms-
per-window, independently validated against hand-derived (and
sklearn-cross-checked) reference points. Does not test or modify any
existing evaluation function -- `evaluate.py` is untouched by this phase."""

from __future__ import annotations

import pandas as pd

from scm_dataset.modeling.early_warning_metrics import (
    false_alarms_per_window,
    precision_at_recall,
    recall_at_precision,
)

# Deliberately worst-case interleaved ranking (not perfectly separable) so
# precision/recall trade off non-trivially across thresholds. The exact
# achievable (precision, recall) points were hand-derived from a manual
# threshold sweep and independently cross-checked against
# sklearn.metrics.precision_recall_curve's own output before being used
# here as the test's expected values:
#   (0.5, 1.0), (0.5714, 1.0), (0.5, 0.75), (0.6, 0.75),
#   (0.5, 0.5), (0.6667, 0.5), (0.5, 0.25), (1.0, 0.25), (1.0, 0.0)
_Y_TRUE = [1, 0, 1, 0, 1, 0, 1, 0]
_Y_PROB = [0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2]


def test_precision_at_recall_matches_hand_derived_point():
    # points with recall >= 0.5: precisions {1.0(@1.0), 0.5714(@1.0), 0.5(@0.75),
    # 0.6(@0.75), 0.5(@0.5), 0.6667(@0.5)} -> max = 0.6667
    assert abs(precision_at_recall(_Y_TRUE, _Y_PROB, target_recall=0.5) - 0.6667) < 1e-3


def test_precision_at_recall_at_full_recall():
    # points with recall >= 1.0: precisions {0.5, 0.5714} -> max = 0.5714
    assert abs(precision_at_recall(_Y_TRUE, _Y_PROB, target_recall=1.0) - 0.5714) < 1e-3


def test_recall_at_precision_matches_hand_derived_point():
    # points with precision >= 0.6: recalls {0.75, 0.5, 0.25, 0.0} -> max = 0.75
    assert abs(recall_at_precision(_Y_TRUE, _Y_PROB, target_precision=0.6) - 0.75) < 1e-3


def test_recall_at_precision_at_full_precision():
    # points with precision >= 1.0: recalls {0.25, 0.0} -> max = 0.25
    assert abs(recall_at_precision(_Y_TRUE, _Y_PROB, target_precision=1.0) - 0.25) < 1e-3


def test_precision_at_recall_returns_none_for_no_positives():
    assert precision_at_recall([0, 0, 0], [0.1, 0.2, 0.3], target_recall=0.5) is None


def test_recall_at_precision_drives_to_zero_at_high_target_not_crash():
    # sklearn's curve always includes the trivial (precision=1.0,
    # recall=0.0) terminal point, so a high target_precision is always
    # technically "reachable" there -- recall is driven to 0.0, not None.
    y_true = [0, 0, 0, 0, 1]
    y_prob = [0.9, 0.8, 0.7, 0.6, 0.1]
    assert recall_at_precision(y_true, y_prob, target_precision=0.99) == 0.0


def test_recall_at_precision_returns_none_for_invalid_target_above_one():
    y_true = [0, 0, 0, 0, 1]
    y_prob = [0.9, 0.8, 0.7, 0.6, 0.1]
    assert recall_at_precision(y_true, y_prob, target_precision=1.01) is None


def test_false_alarms_per_window_hand_computed():
    predictions = pd.DataFrame({
        "supplier_id": ["s0", "s1", "s2", "s0", "s1", "s2"],
        "time": [10, 10, 10, 11, 11, 11],
        "split": ["test"] * 6,
        "actual_disruption": [0, 0, 1, 0, 0, 0],
        "predicted_disruption": [1, 0, 1, 1, 1, 0],
        # time 10: s0 FP, s1 correct negative, s2 TP -> 1 false alarm
        # time 11: s0 FP, s1 FP, s2 correct negative -> 2 false alarms
    })
    result = false_alarms_per_window(predictions)
    assert result["n_windows"] == 2
    assert result["mean"] == 1.5
    assert result["median"] == 1.5
    assert result["max"] == 2


def test_false_alarms_per_window_counts_zero_false_alarm_windows():
    predictions = pd.DataFrame({
        "supplier_id": ["s0", "s1", "s0", "s1"],
        "time": [10, 10, 11, 11],
        "split": ["test"] * 4,
        "actual_disruption": [0, 1, 0, 0],
        "predicted_disruption": [0, 1, 0, 0],  # perfect predictions, 0 false alarms anywhere
    })
    result = false_alarms_per_window(predictions)
    assert result["n_windows"] == 2
    assert result["mean"] == 0.0
    assert result["max"] == 0


def test_false_alarms_per_window_respects_split_filter():
    predictions = pd.DataFrame({
        "supplier_id": ["s0", "s0"],
        "time": [10, 10],
        "split": ["train", "test"],
        "actual_disruption": [0, 0],
        "predicted_disruption": [1, 1],
    })
    result = false_alarms_per_window(predictions, split="test")
    assert result["n_windows"] == 1
    assert result["mean"] == 1.0
