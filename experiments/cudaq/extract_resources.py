#!/usr/bin/env python3
"""CUDA-Q Integration, Phase 3: circuit resource extraction.

Run with the isolated CUDA-Q venv:

    experiments/cudaq/.venv/bin/python experiments/cudaq/extract_resources.py

Uses `cudaq.estimate_resources` (CUDA-Q's own gate-counting API,
analogous in purpose to PennyLane's `qml.specs` and Qiskit's
`transpile`-based costing already used elsewhere in this project --
`quantum_encoding.costing`/`transpilation`). Extracts, per circuit:
total gate count, qubit count, circuit depth, multi-qubit (two-qubit)
gate count, and multi-qubit depth, broken down by gate type.

**Documented methodology limitation, discovered directly while running
this script, not assumed beforehand**: `cudaq.estimate_resources` (and
`cudaq.draw`) cannot see INSIDE the opaque state-preparation operation
`cudaq.qvector(state)` uses when a circuit is initialized directly from
an arbitrary amplitude vector (`amplitude_encoding.py`,
`controlled_amplitude.py`). Calling `cudaq.estimate_resources` on the
FULL amplitude circuit (state-prep + variational layers together)
raises `RuntimeError: Simulation data not available for the resource
counter backend` -- confirmed directly below, not assumed. This means
CUDA-Q itself provides no built-in way to decompose amplitude-encoding
state preparation into primitive gates for cost accounting (unlike
Qiskit's `transpile`, which this project already uses for exactly this
purpose in `quantum_encoding.transpilation` and Stage 4's
`CIRCUIT_COST_BREAKDOWN.csv`). This script therefore reports:
  - the FULL circuit's resources for angle encoding (no opaque
    component -- every gate, including the AngleEmbedding RY layer, is
    ordinary and countable), and
  - the VARIATIONAL-LAYERS-ONLY resources for the two amplitude
    circuits (the state-preparation step's own cost is marked
    "not resolvable by cudaq.estimate_resources", not estimated or
    guessed at).
This is the SAME asymmetry this project already documented for
PennyLane's own `qml.specs` (which also treats `AmplitudeEmbedding` as
opaque) -- CUDA-Q has the identical limitation, independently
confirmed here, not inherited by assumption."""

from __future__ import annotations

import json
import os
import sys

import numpy as np

import cudaq

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
import angle_encoding as ang  # noqa: E402

RESULTS_DIR = os.path.join(SCRIPT_DIR, "results")

# Same ranges=[1, 2] StronglyEntanglingLayers' own default formula gives
# for n_layers=2 at both 3 and 6 qubits (see angle_encoding.py's
# strongly_entangling_ranges) -- defined locally since a CUDA-Q kernel
# can only reference simple global names in its own module, not
# attribute access on an imported module.
RANGES = [1, 2]


@cudaq.kernel
def variational_only_3q(weights: list[float]):
    """Isolated StronglyEntanglingLayers(2 layers), 3 qubits, starting
    from |000> -- used ONLY to measure the variational sub-circuit's
    own resource cost, since the full amplitude circuit's resource
    count cannot be computed (see module docstring)."""
    N = 3
    q = cudaq.qvector(N)
    for l in range(2):
        for i in range(N):
            base = l * N * 3 + i * 3
            rz(weights[base + 0], q[i])
            ry(weights[base + 1], q[i])
            rz(weights[base + 2], q[i])
        r = RANGES[l]
        for i in range(N):
            x.ctrl(q[i], q[(i + r) % N])


@cudaq.kernel
def variational_only_6q(weights: list[float]):
    N = 6
    q = cudaq.qvector(N)
    for l in range(2):
        for i in range(N):
            base = l * N * 3 + i * 3
            rz(weights[base + 0], q[i])
            ry(weights[base + 1], q[i])
            rz(weights[base + 2], q[i])
        r = RANGES[l]
        for i in range(N):
            x.ctrl(q[i], q[(i + r) % N])


def resources_to_dict(res) -> dict:
    s = str(res)
    return {"raw_repr": s}


def main() -> None:
    cudaq.set_target("qpp-cpu")
    rng = np.random.default_rng(7)
    report = {}

    # --- Angle encoding: full circuit, no opaque component ---
    angles = [float(v) for v in rng.uniform(-np.pi, np.pi, size=ang.N_QUBITS)]
    w_angle = [float(v) for v in rng.uniform(-np.pi, np.pi, size=ang.N_LAYERS * ang.N_QUBITS * 3)]
    res_angle = cudaq.estimate_resources(ang.angle_encoding_circuit, angles, w_angle)
    report["angle_full_circuit"] = resources_to_dict(res_angle)
    print("=== Angle encoding: FULL circuit resources ===")
    print(res_angle)
    print()

    # --- Amplitude (native, 3 qubits): full circuit fails; variational-only succeeds ---
    raw = rng.normal(size=6)
    normalized = raw / np.linalg.norm(raw)
    import amplitude_encoding as amp
    padded = amp.pad_to_amplitude_vector(normalized.astype(complex), amp.N_AMPLITUDES)
    corrected = amp.bit_reverse_amplitude_vector(padded, amp.N_QUBITS)
    w_amp = [float(v) for v in rng.uniform(-np.pi, np.pi, size=amp.N_LAYERS * amp.N_QUBITS * 3)]
    try:
        res_full = cudaq.estimate_resources(amp.amplitude_encoding_circuit, corrected, w_amp)
        report["amplitude_native_full_circuit"] = resources_to_dict(res_full)
        print("=== Amplitude (native, 3q): FULL circuit resources ===")
        print(res_full)
    except Exception as e:
        report["amplitude_native_full_circuit"] = {"status": "ERROR", "error": repr(e)}
        print("=== Amplitude (native, 3q): FULL circuit resources ===")
        print(f"FAILED (expected, documented limitation): {e!r}")
    print()

    res_var3 = cudaq.estimate_resources(variational_only_3q, w_amp)
    report["amplitude_native_variational_only"] = resources_to_dict(res_var3)
    report["amplitude_native_state_prep_resources"] = "NOT RESOLVABLE by cudaq.estimate_resources (opaque InitializeStateOp)"
    print("=== Amplitude (native, 3q): VARIATIONAL-LAYERS-ONLY resources ===")
    print(res_var3)
    print()

    # --- Controlled amplitude (6 qubits): same asymmetry ---
    import controlled_amplitude as camp
    padded6 = amp.pad_to_amplitude_vector(normalized.astype(complex), camp.N_AMPLITUDES)
    corrected6 = amp.bit_reverse_amplitude_vector(padded6, camp.N_QUBITS)
    w_camp = [float(v) for v in rng.uniform(-np.pi, np.pi, size=camp.N_LAYERS * camp.N_QUBITS * 3)]
    try:
        res_full6 = cudaq.estimate_resources(camp.controlled_amplitude_circuit, corrected6, w_camp)
        report["controlled_amplitude_full_circuit"] = resources_to_dict(res_full6)
        print("=== Controlled amplitude (6q): FULL circuit resources ===")
        print(res_full6)
    except Exception as e:
        report["controlled_amplitude_full_circuit"] = {"status": "ERROR", "error": repr(e)}
        print("=== Controlled amplitude (6q): FULL circuit resources ===")
        print(f"FAILED (expected, documented limitation): {e!r}")
    print()

    res_var6 = cudaq.estimate_resources(variational_only_6q, w_camp)
    report["controlled_amplitude_variational_only"] = resources_to_dict(res_var6)
    report["controlled_amplitude_state_prep_resources"] = "NOT RESOLVABLE by cudaq.estimate_resources (opaque InitializeStateOp)"
    print("=== Controlled amplitude (6q): VARIATIONAL-LAYERS-ONLY resources ===")
    print(res_var6)

    os.makedirs(RESULTS_DIR, exist_ok=True)
    out_path = os.path.join(RESULTS_DIR, "circuit_resources.json")
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print()
    print(f"Full report written to {out_path}")


if __name__ == "__main__":
    main()
