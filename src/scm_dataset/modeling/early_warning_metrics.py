"""Early-warning operational metrics (Phase 09, Workstream D:
prompts/phases/... extended roadmap). New metrics only -- does not modify
or wrap any existing evaluation function. `evaluate.py::compute_warning_times`
(average warning lead time) already existed and is reused directly, not
reimplemented here.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve


def precision_at_recall(y_true, y_prob, target_recall: float) -> float | None:
    """Best precision achievable among all operating points whose recall
    is >= `target_recall`. Returns `None` if no such point exists (which
    cannot happen for `target_recall <= 1.0` with at least one positive,
    since recall=1.0 is always achievable at the lowest threshold)."""
    y_true = np.asarray(y_true)
    y_prob = np.asarray(y_prob, dtype=float)
    if y_true.sum() == 0:
        return None
    precision, recall, _ = precision_recall_curve(y_true, y_prob)
    mask = recall >= target_recall
    if not mask.any():
        return None
    return float(precision[mask].max())


def recall_at_precision(y_true, y_prob, target_precision: float) -> float | None:
    """Best recall achievable among all operating points whose precision
    is >= `target_precision`. Returns `None` only for `target_precision > 1.0`
    (an invalid target) or zero positives in `y_true` -- for any valid
    `target_precision <= 1.0`, `sklearn.metrics.precision_recall_curve`
    always includes a trivial terminal point (precision=1.0, recall=0.0,
    the "predict nothing positive" operating point), so some point
    satisfying `precision >= target_precision` always exists; a high
    target simply drives the returned recall toward 0.0 rather than
    returning `None`."""
    y_true = np.asarray(y_true)
    y_prob = np.asarray(y_prob, dtype=float)
    if y_true.sum() == 0:
        return None
    precision, recall, _ = precision_recall_curve(y_true, y_prob)
    mask = precision >= target_precision
    if not mask.any():
        return None
    return float(recall[mask].max())


def false_alarms_per_window(predictions: pd.DataFrame, split: str = "test") -> dict:
    """Mean/median/max count of false positives (`actual_disruption==0`
    and `predicted_disruption==1`) per unique prediction time ("window")
    within `split`. A "window" here is one prediction timestamp across all
    suppliers -- the natural operational unit (one scoring pass)."""
    sub = predictions[predictions["split"] == split]
    false_positives = sub[(sub["actual_disruption"] == 0) & (sub["predicted_disruption"] == 1)]
    per_window = false_positives.groupby("time").size()
    all_windows = sub["time"].unique()
    # windows with zero false positives must count as 0, not be absent
    per_window = per_window.reindex(all_windows, fill_value=0)
    if len(per_window) == 0:
        return {"mean": None, "median": None, "max": None, "n_windows": 0}
    return {
        "mean": float(per_window.mean()),
        "median": float(per_window.median()),
        "max": int(per_window.max()),
        "n_windows": int(len(per_window)),
    }
