#!/usr/bin/env python3
"""Reference-side helper for `validate_equivalence.py`. Run with the
MAIN project `.venv` (never the isolated CUDA-Q venv -- this script
needs `torch`/`pennylane`/this repo's `src/`, none of which are
installed in `experiments/cudaq/.venv`), e.g.:

    .venv/bin/python experiments/cudaq/pennylane_reference.py \\
        --circuit angle --cases-file /tmp/cases.json --out-file /tmp/out.json

Computes PauliZ expectation values using the ACTUAL, existing project
functions (`quantum_encoding.circuit_builder.build_encoding_quantum_layer`,
`qgnn_research_validation.controlled_qubit_budget.
build_amplitude_encoding_quantum_layer_at_n_qubits`) -- never a
reimplementation -- for a batch of test cases read from `cases-file`
(a JSON list of `{"input": [...], "weights_flat": [...]}` objects,
`weights_flat` in the SAME `(n_layers, n_qubits, 3)` row-major flat
order `angle_encoding.py`/`amplitude_encoding.py`/`controlled_amplitude.py`
use). Writes a JSON list of `{"expvals": [...]}` to `out-file`, one per
input case, in the same order.

This script modifies nothing in the existing research implementation
-- it only calls already-existing public functions with externally
supplied weights and inputs, for validation purposes."""

from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import torch

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from scm_dataset.modeling.quantum_encoding.circuit_builder import build_encoding_quantum_layer  # noqa: E402
from scm_dataset.modeling.qgnn_research_validation.controlled_qubit_budget import (  # noqa: E402
    build_amplitude_encoding_quantum_layer_at_n_qubits,
)

N_LAYERS = 2


def build_layer(circuit: str):
    if circuit == "angle":
        layer, n_qubits = build_encoding_quantum_layer(
            "angle", n_layers=N_LAYERS, ansatz="strongly_entangling", device_name="default.qubit"
        )
        return layer, n_qubits
    if circuit == "amplitude":
        layer, n_qubits = build_encoding_quantum_layer(
            "amplitude", n_layers=N_LAYERS, ansatz="strongly_entangling", device_name="default.qubit"
        )
        return layer, n_qubits
    if circuit == "controlled_amplitude":
        n_qubits = 6
        layer = build_amplitude_encoding_quantum_layer_at_n_qubits(
            n_qubits, n_layers=N_LAYERS, ansatz="strongly_entangling", device_name="default.qubit"
        )
        return layer, n_qubits
    raise ValueError(f"unknown circuit {circuit!r}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--circuit", required=True, choices=["angle", "amplitude", "controlled_amplitude"])
    parser.add_argument("--cases-file", required=True)
    parser.add_argument("--out-file", required=True)
    args = parser.parse_args()

    with open(args.cases_file) as f:
        cases = json.load(f)

    layer, n_qubits = build_layer(args.circuit)

    results = []
    for case in cases:
        weights_flat = np.asarray(case["weights_flat"], dtype=np.float64)
        weights = weights_flat.reshape(N_LAYERS, n_qubits, 3)
        with torch.no_grad():
            layer.weights.copy_(torch.tensor(weights, dtype=layer.weights.dtype))

        input_vec = np.asarray(case["input"], dtype=np.float64)
        inp = torch.tensor(input_vec, dtype=torch.float64).unsqueeze(0)
        out = layer(inp)
        expvals = out.detach().squeeze(0).to(torch.float64).tolist()
        results.append({"expvals": expvals})

    with open(args.out_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Wrote {len(results)} PennyLane reference results -> {args.out_file}")


if __name__ == "__main__":
    main()
