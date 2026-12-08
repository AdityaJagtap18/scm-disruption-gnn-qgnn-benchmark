"""Isolated read-only adapter exposing REAL, already-completed quantum
research results on disk -- genuine historical data from actual
PennyLane circuit training/evaluation runs, not live execution and not
fabricated. Used by the Quantum Engineer workspace's Overview,
Execution Manager (as read-only history, since no live execution engine
exists) and Experiment Comparison pages.

Two real, pre-existing artifact sets:
  1. `experiments/qgnn_v2/*/quantum_resource_summary.json` -- one real
     file per actual training run, recording the real circuit this run
     used (qubits, layers, encoding, backend, parameter counts).
  2. `docs/results/qgnn_research_validation/CLASSICAL_VS_QUANTUM_REPORT.csv`
     -- a real statistical comparison (paired tests, Cohen's d,
     bootstrap CIs, Holm-corrected p-values) already computed by the
     research package's own `modeling/significance.py`/`effect_size.py`.

Nothing here computes a NEW statistic or runs a NEW circuit -- it only
reads and aggregates files that already existed before this adapter.
"""

from __future__ import annotations

import csv
import glob
import json
import os
import statistics
from collections import defaultdict

# SCM_REPO_ROOT override: the local source tree has this file at
# python-runtime/app/adapters/..., three levels below the repo root, but
# the Docker image's Dockerfile flattens `python-runtime/app` straight to
# /app/app, dropping that intermediate directory -- so the same "../../.."
# math that correctly finds the repo root locally lands on "/" in the
# container (same class of bug as the old missing-configs/ dir issue;
# see SCM_CONFIGS_DIR/SCM_BENCHMARK_ROOT for the established fix pattern).
REPO_ROOT = os.environ.get(
    "SCM_REPO_ROOT", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
)
RESOURCE_SUMMARY_GLOB = os.path.join(REPO_ROOT, "experiments", "qgnn_v2", "*", "quantum_resource_summary.json")
COMPARISON_REPORT_PATH = os.path.join(
    REPO_ROOT, "docs", "results", "qgnn_research_validation", "CLASSICAL_VS_QUANTUM_REPORT.csv"
)
PER_SEED_METRICS_PATH = os.path.join(
    REPO_ROOT, "experiments", "qgnn_research_validation", "stage1_statistical_validation", "per_seed_metrics.csv"
)


def _load_resource_summaries() -> list[dict]:
    summaries = []
    for path in sorted(glob.glob(RESOURCE_SUMMARY_GLOB)):
        try:
            with open(path) as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError):
            continue
        data["run_id"] = os.path.basename(os.path.dirname(path))
        summaries.append(data)
    return summaries


def get_research_summary() -> dict:
    """Real aggregate stats across every historical quantum training run
    actually found on disk right now -- counts and real min/mean/max,
    grouped by the real encoding each run used."""
    summaries = _load_resource_summaries()
    by_encoding: dict[str, list[dict]] = defaultdict(list)
    for s in summaries:
        by_encoding[s.get("encoding", "unknown")].append(s)

    groups = []
    for encoding, runs in sorted(by_encoding.items()):
        qubits = [r["qubits"] for r in runs if "qubits" in r]
        params = [r["total_trainable_parameters"] for r in runs if "total_trainable_parameters" in r]
        groups.append({
            "encoding": encoding,
            "run_count": len(runs),
            "qubits_min": min(qubits) if qubits else None,
            "qubits_max": max(qubits) if qubits else None,
            "mean_total_trainable_parameters": round(sum(params) / len(params), 1) if params else None,
            "backends": sorted({r.get("backend", "unknown") for r in runs}),
        })

    return {
        "total_runs_found": len(summaries),
        "groups": groups,
    }


def list_historical_runs(limit: int = 200) -> list[dict]:
    """Real individual run records -- used as read-only "execution
    history" since no live job-execution engine exists for quantum
    circuits anywhere in this platform."""
    summaries = _load_resource_summaries()
    return summaries[:limit]


def get_classical_vs_quantum_report() -> dict:
    """The real, already-computed statistical comparison report. Every
    row is a real (architecture, encoding) pairing already evaluated by
    the research package; nothing here is recomputed or estimated."""
    if not os.path.isfile(COMPARISON_REPORT_PATH):
        return {"rows": [], "note": "report file not found on disk"}
    with open(COMPARISON_REPORT_PATH, newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    return {"rows": rows, "source_path": COMPARISON_REPORT_PATH}


def get_seed_level_comparison() -> dict:
    """Real per-seed test PR-AUC underlying the n=30-seed (seeds 42-71)
    classical-vs-quantum study, read directly from the research
    package's own `per_seed_metrics.csv` -- the exact same file
    `scripts/run_stage2_statistical_analysis.py` reads to build
    `CLASSICAL_VS_QUANTUM_REPORT.csv`. Grouped by (encoder, arm) and
    reshaped for display; no value is recomputed, estimated or
    aggregated beyond a real mean/stdev of the real per-seed values."""
    if not os.path.isfile(PER_SEED_METRICS_PATH):
        return {"groups": [], "note": "per-seed metrics file not found on disk"}
    with open(PER_SEED_METRICS_PATH, newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    by_key: dict[tuple[str, str], list[tuple[int, float]]] = defaultdict(list)
    for r in rows:
        try:
            seed = int(r["seed"])
            pr_auc = float(r["pr_auc"])
        except (KeyError, ValueError):
            continue
        by_key[(r["encoder"], r["arm"])].append((seed, pr_auc))

    groups = []
    for (encoder, arm), pairs in sorted(by_key.items()):
        pairs.sort(key=lambda p: p[0])
        seeds = [p[0] for p in pairs]
        values = [p[1] for p in pairs]
        groups.append({
            "encoder": encoder,
            "arm": arm,
            "n_seeds": len(values),
            "seeds": seeds,
            "pr_auc_values": values,
            "mean_pr_auc": round(statistics.mean(values), 6) if values else None,
            "std_pr_auc": round(statistics.stdev(values), 6) if len(values) > 1 else None,
        })
    return {"groups": groups, "source_path": PER_SEED_METRICS_PATH}
