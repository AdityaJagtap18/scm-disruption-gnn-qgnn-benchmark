#!/usr/bin/env python3
"""Stage 0 (QGNN Research Validation master prompt): builds
`BASELINE_MANIFEST.json`, a SHA-256-checksummed inventory of every
historical run directory this research-validation program's reported
numbers trace to, so that any later stage's results can be checked
against an unambiguous, tamper-evident baseline.

Read-only: computes checksums of already-saved files, writes nothing
into any existing run directory. Covers: classical-full heads (GraphSAGE/
GAT/GCN own classifiers), matched-classical-control and angle-encoding
("quantum") qgnn_v4 heads for all three encoders, and this project's new
amplitude/basis quantum_encoding heads for all three encoders -- the
exact set of runs behind the Section 6 (GAT_GCN_FINAL_RESULTS.md) /
Quantum Encoding report's reported PR-AUC numbers.

Usage:
    python scripts/build_baseline_manifest.py
"""

from __future__ import annotations

import glob
import hashlib
import json
import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEDS = [42, 43, 44, 45, 46]
CHECKSUM_FILES = ["config.yaml", "metrics.json", "model.pt", "predictions.csv"]

# (group, encoder, arm) -> glob pattern (latest match wins, same
# "most-recent-wins" convention used throughout this project).
RUN_PATTERNS = {
    ("classical_full", "gat"): "experiments/classical_gnn/*_gat_seed{seed}",
    ("classical_full", "gcn"): "experiments/classical_gnn/*_gcn_seed{seed}",
    ("classical_full", "hetero_graphsage"): "experiments/classical_gnn/202611*_hetero_graphsage_seed{seed}",
    ("matched_classical", "gat"): "experiments/qgnn_v4/20261030T04*_gat_primary_gat_matched_classical_seed{seed}",
    ("matched_classical", "gcn"): "experiments/qgnn_v4/20261030T04*_gcn_primary_gcn_matched_classical_seed{seed}",
    ("matched_classical", "hetero_graphsage"): "experiments/qgnn_v4/20261116T*_primary_phase08_rerun_matched_classical_seed{seed}",
    ("angle_quantum", "gat"): "experiments/qgnn_v4/20261030T04*_gat_primary_gat_quantum_seed{seed}",
    ("angle_quantum", "gcn"): "experiments/qgnn_v4/20261030T04*_gcn_primary_gcn_quantum_seed{seed}",
    ("angle_quantum", "hetero_graphsage"): "experiments/qgnn_v4/20261116T*_primary_phase08_rerun_quantum_seed{seed}",
    ("amplitude_quantum", "gat"): "experiments/quantum_encoding/results/*_primary_gat_amplitude_seed{seed}",
    ("amplitude_quantum", "gcn"): "experiments/quantum_encoding/results/*_primary_gcn_amplitude_seed{seed}",
    ("amplitude_quantum", "hetero_graphsage"): "experiments/quantum_encoding/results/*_primary_amplitude_seed{seed}",
    ("basis_quantum", "gat"): "experiments/quantum_encoding/results/*_primary_gat_basis_seed{seed}",
    ("basis_quantum", "gcn"): "experiments/quantum_encoding/results/*_primary_gcn_basis_seed{seed}",
    ("basis_quantum", "hetero_graphsage"): "experiments/quantum_encoding/results/*_primary_basis_seed{seed}",
}

# GraphSAGE's own-classifier pattern must not also match the seed44-dataset
# variant or the amplitude/basis quantum_encoding run dirs (which also end
# in "_seed{N}"); excluded explicitly below rather than relying on glob
# alone, since "_hetero_graphsage_seed42" is a substring of several
# unrelated directory names.
EXCLUDE_SUBSTRINGS = ["seed44_seed", "_gat_", "_gcn_"]


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _latest(pattern: str) -> str | None:
    matches = sorted(glob.glob(os.path.join(REPO_ROOT, pattern)))
    if "hetero_graphsage" in pattern and "classical_full" not in pattern:
        pass  # qgnn_v4/quantum_encoding patterns are already specific enough
    return matches[-1] if matches else None


def checksum_run_dir(run_dir: str) -> dict:
    files = {}
    for fname in CHECKSUM_FILES:
        path = os.path.join(run_dir, fname)
        if os.path.exists(path):
            files[fname] = {"sha256": _sha256(path), "size_bytes": os.path.getsize(path)}
        else:
            files[fname] = None
    return files


def main() -> None:
    manifest = {"generated_from_repo_root": REPO_ROOT, "seeds": SEEDS, "groups": {}}
    missing = []

    for (group, encoder), pattern in RUN_PATTERNS.items():
        manifest["groups"].setdefault(group, {}).setdefault(encoder, {})
        for seed in SEEDS:
            run_dir = _latest(pattern.format(seed=seed))
            if group == "classical_full" and run_dir is not None:
                # GraphSAGE's "*_hetero_graphsage_seed{seed}" pattern can
                # also match unrelated dirs sharing the suffix; filter here.
                candidates = sorted(glob.glob(os.path.join(REPO_ROOT, pattern.format(seed=seed))))
                candidates = [c for c in candidates if not any(x in c for x in ["seed44_seed"])]
                run_dir = candidates[-1] if candidates else None

            if run_dir is None:
                missing.append(f"{group}/{encoder}/seed{seed}: no run directory found for pattern {pattern}")
                manifest["groups"][group][encoder][str(seed)] = None
                continue

            rel_dir = os.path.relpath(run_dir, REPO_ROOT)
            manifest["groups"][group][encoder][str(seed)] = {
                "run_dir": rel_dir,
                "files": checksum_run_dir(run_dir),
            }
            print(f"[checksummed] {group}/{encoder}/seed{seed} -> {rel_dir}")

    manifest["missing"] = missing
    out_dir = os.path.join(REPO_ROOT, "docs", "results", "qgnn_research_validation")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "BASELINE_MANIFEST.json")
    with open(out_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"\nWrote manifest -> {out_path}")
    print(f"{len(missing)} missing run(s):")
    for m in missing:
        print(f"  - {m}")


if __name__ == "__main__":
    main()
