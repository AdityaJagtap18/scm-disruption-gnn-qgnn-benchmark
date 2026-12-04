"""Top-level orchestration: given an already-built model and a `PreparedData`
(from `modeling.pipeline.prepare`), run both the oversmoothing and
oversquashing analyses at one prediction time `t` and produce one
JSON-serializable report dict. Also handles saving that report to disk and
(optionally) rendering the plots in `visualization.py`.

This module does not build or train models itself -- callers (tests, the
ablation-sweep script, the training adapter's optional diagnostics step)
are responsible for that, using the existing, unmodified
`modeling.model_registry.build_model` / `modeling.train.train_graphsage`.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

import numpy as np
import torch

from . import oversmoothing as osm
from . import oversquashing as osq


def _json_default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(f"not JSON serializable: {type(o)}")


def run_diagnostics(
    model: torch.nn.Module,
    prepared,
    t: int,
    architecture_name: str,
    num_layers: int,
    labels_at_t: np.ndarray | None = None,
    receiver_local_id: int = 0,
    structural_pair_sample: list[tuple[str, str]] | None = None,
) -> dict:
    """`prepared`: a `pipeline.PreparedData` (already built from a real or
    tiny benchmark). `t`: the prediction time snapshot to analyze.
    `labels_at_t`: optional array of 0/1 supplier labels aligned with
    `prepared.snapshot_builder.supplier_id_order()`, for class-
    distinguishability.
    """
    data = prepared.snapshot_builder.build(int(t))
    topology = prepared.snapshot_builder.topology

    oversmoothing_report = osm.analyze_oversmoothing(
        model, data.x_dict, data.edge_index_dict, node_type="supplier", labels=labels_at_t,
    )
    oversmoothing_trend = osm.oversmoothing_trend_summary(oversmoothing_report)

    oversquashing_report = osq.run_oversquashing_analysis(
        model, data.x_dict, data.edge_index_dict, topology, num_layers=num_layers,
        receiver_type="supplier", receiver_local_id=receiver_local_id,
        structural_pair_sample=structural_pair_sample,
    )

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "architecture_name": architecture_name,
        "num_layers": num_layers,
        "prediction_time": int(t),
        "oversmoothing": {
            "per_layer": oversmoothing_report,
            "trend_summary": oversmoothing_trend,
        },
        "oversquashing": oversquashing_report,
    }


def save_report(report: dict, output_dir: str, filename: str = "diagnostics_report.json") -> str:
    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, filename)
    with open(path, "w") as f:
        json.dump(report, f, indent=2, default=_json_default)
    return path
