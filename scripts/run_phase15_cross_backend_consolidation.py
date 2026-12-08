#!/usr/bin/env python3
"""Phase 15 (cross-backend comparative evaluation, extended roadmap):
consolidates Phase 13's PennyLane benchmark
(`experiments/recalibration/phase13_scaling_benchmark.csv`, measured
forward+backward time for `default.qubit`+`backprop`,
`lightning.qubit`+`adjoint`, `lightning.gpu`+`adjoint`) and Phase 14's
CUDA-Q benchmark
(`experiments/recalibration/phase14_cudaq_benchmark.csv`, measured
FORWARD-ONLY time for the `nvidia`/`qpp-cpu` targets, since no working
CUDA-Q gradient bridge was built) into one cross-backend table.

Reads only already-saved CSVs from Phases 13-14; runs no new training
or heavy benchmark. The two source files measure genuinely different
things (a full training step vs. a forward pass alone) -- this script
keeps that distinction in its own column (`measurement_type`) throughout
rather than ever presenting them as directly comparable numbers, per
this project's standard of not blending measured and estimated/
incomparable figures.

Writes `experiments/recalibration/phase15_cross_backend_table.csv`.

Usage:
    python scripts/run_phase15_cross_backend_consolidation.py
"""

from __future__ import annotations

import os

import pandas as pd

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECAL_DIR = os.path.join(REPO_ROOT, "experiments", "recalibration")

# This project's actual quantum head: 6 qubits, 2-layer strongly_entangling
# ansatz -> 36 weight params + 6 input angles = 42 differentiable
# parameters. Used only to restate Phase 14's own parameter-shift
# estimate alongside the measured rows -- not recomputed here.
PROJECT_N_QUBITS = 6
N_DIFFERENTIABLE_PARAMS = 6 * 3 * 2 + 6
PARAM_SHIFT_EVALS_PER_SAMPLE = 2 * N_DIFFERENTIABLE_PARAMS + 1


def load_phase13() -> pd.DataFrame:
    df = pd.read_csv(os.path.join(RECAL_DIR, "phase13_scaling_benchmark.csv"))
    df = df.rename(columns={"mean_fwd_bwd_seconds": "seconds"})
    df["backend"] = df["device"]
    df["measurement_type"] = "measured_forward_and_backward"
    df["source_phase"] = 13
    return df[["backend", "diff_method", "n_qubits", "batch_size", "seconds", "measurement_type", "source_phase"]]


def load_phase14() -> pd.DataFrame:
    df = pd.read_csv(os.path.join(RECAL_DIR, "phase14_cudaq_benchmark.csv"))
    df = df.rename(columns={"forward_only_seconds": "seconds"})
    df["backend"] = "cudaq." + df["target"]
    df["diff_method"] = "n/a (forward-only measurement)"
    df["measurement_type"] = "measured_forward_only"
    df["source_phase"] = 14
    return df[["backend", "diff_method", "n_qubits", "batch_size", "seconds", "measurement_type", "source_phase"]]


def cudaq_parameter_shift_estimate_rows(phase14: pd.DataFrame) -> pd.DataFrame:
    """Restates Phase 14's own estimate (never re-derives it from
    scratch): for each measured CUDA-Q forward-only row, projects a full
    forward+backward cost as `seconds_per_sample * PARAM_SHIFT_EVALS_PER_SAMPLE
    * batch_size` -- the same arithmetic Phase 14's report used, applied
    here across the full qubit/batch grid for completeness. Labeled
    `estimated_forward_and_backward` throughout; never merged into the
    `measured_*` rows."""
    rows = []
    for _, row in phase14.iterrows():
        per_sample_seconds = row["seconds"] / row["batch_size"]
        estimated_total = per_sample_seconds * PARAM_SHIFT_EVALS_PER_SAMPLE * row["batch_size"]
        rows.append({
            "backend": row["backend"] + " (+parameter-shift, estimated)",
            "diff_method": "parameter_shift (estimated, not implemented)",
            "n_qubits": row["n_qubits"], "batch_size": row["batch_size"],
            "seconds": estimated_total, "measurement_type": "estimated_forward_and_backward",
            "source_phase": 14,
        })
    return pd.DataFrame(rows)


def main() -> None:
    phase13 = load_phase13()
    phase14 = load_phase14()
    phase14_estimated = cudaq_parameter_shift_estimate_rows(phase14)

    combined = pd.concat([phase13, phase14, phase14_estimated], ignore_index=True)
    out_path = os.path.join(RECAL_DIR, "phase15_cross_backend_table.csv")
    combined.to_csv(out_path, index=False)
    print(f"Wrote {len(combined)} rows -> {out_path}")

    print(f"\n=== Measured forward+backward (seconds), n_qubits={PROJECT_N_QUBITS} (this project's circuit size) ===")
    measured_fwd_bwd = combined[(combined["measurement_type"] == "measured_forward_and_backward")
                                 & (combined["n_qubits"] == PROJECT_N_QUBITS)]
    print(measured_fwd_bwd.pivot_table(index="batch_size", columns="backend", values="seconds"))

    print(f"\n=== Measured forward-only (seconds), n_qubits={PROJECT_N_QUBITS} ===")
    measured_fwd_only = combined[(combined["measurement_type"] == "measured_forward_only")
                                  & (combined["n_qubits"] == PROJECT_N_QUBITS)]
    print(measured_fwd_only.pivot_table(index="batch_size", columns="backend", values="seconds"))

    print(f"\n=== Estimated forward+backward via parameter-shift (seconds), n_qubits={PROJECT_N_QUBITS} ===")
    estimated = combined[(combined["measurement_type"] == "estimated_forward_and_backward")
                          & (combined["n_qubits"] == PROJECT_N_QUBITS)]
    print(estimated.pivot_table(index="batch_size", columns="backend", values="seconds"))


if __name__ == "__main__":
    main()
