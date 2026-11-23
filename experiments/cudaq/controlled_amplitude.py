#!/usr/bin/env python3
"""CUDA-Q reimplementation of this project's CONTROLLED qubit-budget
amplitude-encoding circuit (reference implementation:
`qgnn_research_validation.controlled_qubit_budget.
build_amplitude_encoding_quantum_layer_at_n_qubits(n_qubits=6)` --
Stage 4 of the QGNN Research Validation master prompt: the same 6
real, L2-normalized features used by native amplitude encoding, but
padded out to `2**6 = 64` amplitudes instead of 8, to give amplitude
encoding the SAME qubit budget (6) as angle encoding -- isolating
"different qubit count" from "different encoding strategy" as
explanations for the resource differences found in that stage.

Reference circuit structure:

    qml.AmplitudeEmbedding(features, wires=range(6), pad_with=0.0, normalize=False)
    qml.StronglyEntanglingLayers(weights, wires=range(6))      # 2 layers
    return [qml.expval(qml.PauliZ(i)) for i in range(6)]

Identical to `amplitude_encoding.py` in every respect except
`N_QUBITS` (6, not 3) and therefore `N_AMPLITUDES` (64, not 8) and
`RANGES` (StronglyEntanglingLayers' ranges formula depends on
`n_qubits`, giving `[1, 2]` here too, coincidentally the same values as
both other circuits at `n_layers=2` -- computed from the formula, not
hardcoded to match). The SAME bit-reversal correction
(`amplitude_encoding.bit_reverse_amplitude_vector`) is reused unchanged
-- this module does not reimplement it, so a fix to that function
automatically applies here too, and the two circuits are guaranteed to
agree on the correction's definition.

This is the single circuit whose circuit-resource cost (Stage 4's
headline finding: 217 two-qubit gates / depth 392 / 501 total gates
after Qiskit transpilation, vs. native amplitude's 20/38/63) this
master prompt's later benchmarking phases will re-measure under
CUDA-Q, to see whether the same qubit-budget-driven cost explosion
appears under a different simulation framework too."""

from __future__ import annotations

import numpy as np

import cudaq

from amplitude_encoding import bit_reverse_amplitude_vector, l2_normalize, pad_to_amplitude_vector

N_QUBITS = 6
N_LAYERS = 2
N_AMPLITUDES = 2 ** N_QUBITS  # 64
N_REDUCED_FEATURES = 6


def strongly_entangling_ranges(n_qubits: int, n_layers: int) -> list[int]:
    if n_qubits <= 1:
        return [0] * n_layers
    return [(l % (n_qubits - 1)) + 1 for l in range(n_layers)]


RANGES = strongly_entangling_ranges(N_QUBITS, N_LAYERS)  # [1, 2] for (6, 2)


@cudaq.kernel
def controlled_amplitude_circuit(amplitudes: list[complex], weights: list[float]):
    q = cudaq.qvector(amplitudes)

    for l in range(N_LAYERS):
        for i in range(N_QUBITS):
            base = l * N_QUBITS * 3 + i * 3
            phi = weights[base + 0]
            theta = weights[base + 1]
            omega = weights[base + 2]
            rz(phi, q[i])
            ry(theta, q[i])
            rz(omega, q[i])
        r = RANGES[l]
        for i in range(N_QUBITS):
            target = (i + r) % N_QUBITS
            x.ctrl(q[i], q[target])


def run_expectation_values(amplitudes_corrected: list[complex], weights_flat: list[float]) -> list[float]:
    observables = [cudaq.spin.z(i) for i in range(N_QUBITS)]
    results = cudaq.observe(controlled_amplitude_circuit, observables, amplitudes_corrected, weights_flat)
    return [r.expectation() for r in results]


def flatten_strongly_entangling_weights(weights: np.ndarray) -> list[float]:
    assert weights.shape == (N_LAYERS, N_QUBITS, 3), weights.shape
    return [float(v) for v in weights.reshape(-1)]


if __name__ == "__main__":
    cudaq.set_target("qpp-cpu")
    rng = np.random.default_rng(42)
    raw_features = rng.normal(size=N_REDUCED_FEATURES)
    normalized = l2_normalize(raw_features)
    padded = pad_to_amplitude_vector(normalized, N_AMPLITUDES)
    corrected = bit_reverse_amplitude_vector(padded.astype(complex), N_QUBITS)

    weights = rng.uniform(-np.pi, np.pi, size=(N_LAYERS, N_QUBITS, 3))
    weights_flat = flatten_strongly_entangling_weights(weights)

    expvals = run_expectation_values(corrected, weights_flat)
    print("Controlled amplitude encoding (6-qubit budget) -- smoke test (qpp-cpu, seed=42)")
    print("ranges used:", RANGES)
    print("normalized features (same 6, padded to 64 slots):", normalized)
    print("PauliZ expectation values:", expvals)
