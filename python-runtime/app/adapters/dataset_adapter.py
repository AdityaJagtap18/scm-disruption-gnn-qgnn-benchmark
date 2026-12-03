"""Thin adapter around the existing `scm_dataset` generator/simulation/labels/
export pipeline (src/scm_dataset/...). This module does not reimplement any
generation logic — it only orchestrates the real functions already defined
there and reports progress, so it can be called from a Celery task with a
progress callback.

Real pipeline wired here (confirmed by reading the source, not assumed):
    load_config -> generate_graph -> run_simulation -> compute_*_labels
    -> build_event_validation_report -> export_graph / export_operations
       / export_events / export_labels
"""
from __future__ import annotations

import dataclasses
import os
from typing import Callable, Optional

import numpy as np

from scm_dataset.generator import load_config, generate_graph
from scm_dataset.simulation.engine import run_simulation
from scm_dataset.labels.risk_labels import (
    compute_supplier_labels,
    compute_material_labels,
    compute_plant_labels,
    compute_product_labels,
)
from scm_dataset.validation.report import build_event_validation_report
from scm_dataset.export.csv import export_graph, export_operations, export_events, export_labels

ProgressFn = Callable[[int, str], None]

# Only repo-provided generator configs may be used — never an arbitrary
# filesystem path from a request body.
ALLOWED_CONFIG_NAMES = {
    "base.yaml", "normal.yaml", "black_swan.yaml",
}
CONFIGS_DIR = os.environ.get("SCM_CONFIGS_DIR", os.path.join(os.path.dirname(__file__), "..", "..", "..", "configs"))


def resolve_config_path(config_name: str) -> str:
    if config_name not in ALLOWED_CONFIG_NAMES:
        raise ValueError(f"Unknown generator config '{config_name}'. Allowed: {sorted(ALLOWED_CONFIG_NAMES)}")
    path = os.path.join(CONFIGS_DIR, config_name)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Generator config not found on disk: {path}")
    return path


def generate_dataset(
    config_name: str,
    seed: Optional[int],
    output_dir: str,
    on_progress: Optional[ProgressFn] = None,
) -> dict:
    """Runs the real generation pipeline end to end and writes artifacts to
    `output_dir`. Returns summary metadata (node/edge counts, validation
    report, paths) for the caller (the Celery task) to persist as the
    job's result and the dataset_versions row's metadata.
    """
    def report(pct: int, message: str) -> None:
        if on_progress:
            on_progress(pct, message)

    report(5, "Loading generator config")
    config_path = resolve_config_path(config_name)
    config = load_config(config_path)
    if seed is not None:
        config = dataclasses.replace(config, seed=seed)
    rng = np.random.default_rng(config.seed)

    report(15, "Generating supply-chain graph")
    graph = generate_graph(config)

    report(35, "Running operational simulation (demand/inventory/procurement/events)")
    operations_result = run_simulation(graph, config, rng=rng)

    report(60, "Computing risk labels")
    supplier_labels = compute_supplier_labels(graph, operations_result)
    material_labels = compute_material_labels(graph, operations_result, config)
    plant_labels = compute_plant_labels(graph, operations_result)
    product_labels = compute_product_labels(graph, operations_result)

    report(75, "Validating generated dataset")
    validation_report = build_event_validation_report(graph, seed=config.seed)

    report(85, "Writing dataset artifacts to disk")
    os.makedirs(output_dir, exist_ok=True)
    export_graph(graph, output_dir)
    export_operations(operations_result, output_dir)
    export_events(operations_result.events, output_dir)
    export_labels(output_dir, supplier_labels, material_labels, plant_labels, product_labels)

    report(100, "Dataset generation complete")

    return {
        "seed": config.seed,
        "config_name": config_name,
        "output_dir": output_dir,
        "node_count": len(graph.nodes),
        "edge_count": len(graph.edges),
        "event_count": len(operations_result.events),
        "supplier_label_count": len(supplier_labels),
        "validation_report": validation_report,
    }
