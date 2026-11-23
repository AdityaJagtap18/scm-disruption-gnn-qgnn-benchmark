#!/usr/bin/env python3
"""CUDA-Q reimplementation of this project's existing NATIVE
amplitude-encoding quantum circuit (reference implementation:
`quantum_encoding.circuit_builder.build_encoding_quantum_layer
(encoding_type="amplitude")`, using
`quantum_encoding.encodings.amplitude_embedding` ->
`qml.AmplitudeEmbedding(features, wires=[0,1,2], pad_with=0.0,
normalize=False)`).

Reference circuit structure:

    qml.AmplitudeEmbedding(features, wires=range(3), pad_with=0.0, normalize=False)
    qml.StronglyEntanglingLayers(weights, wires=range(3))      # 2 layers
    return [qml.expval(qml.PauliZ(i)) for i in range(3)]

`features` is a 6-dimensional, ALREADY L2-normalized real vector
(`encodings.l2_normalize_for_amplitude_encoding`, computed outside this
circuit, identically for both frameworks, in `validate_equivalence.py`)
-- `AmplitudeEmbedding` pads it with zeros to `2**3 = 8` amplitudes
internally (`pad_with=0.0`), since `normalize=False` here (the caller
already normalized).

**This is a genuine quantum state-preparation circuit, not an
approximation of amplitude encoding by angle encoding or any other
method.** CUDA-Q is given the exact target state vector via
`cudaq.qvector(amplitudes)`, which the CUDA-Q runtime itself compiles
into a bona fide state-preparation circuit (an isometry decomposition
internal to the CUDA-Q/cuQuantum runtime) -- a different DECOMPOSITION
algorithm than PennyLane's own (PennyLane's `AmplitudeEmbedding`
internally uses Mottonen et al.'s state-preparation algorithm), but
targeting the mathematically IDENTICAL quantum state. Numerical
equivalence is therefore validated on the resulting expectation values
(which depend only on the prepared state, not on which gate sequence
produced it), per `validate_equivalence.py` and `NUMERICAL_VALIDATION.md`.

**Critical, directly-verified finding -- bit-endianness differs between
frameworks and MUST be corrected, not ignored:** PennyLane's
`AmplitudeEmbedding` assigns amplitude-vector index `i` to the
computational basis state where wire 0 is the MOST significant bit
(e.g. index 1 -> wire pattern `(0,0,1)` for 3 wires, printed "001").
CUDA-Q's `qvector(state)` assigns index `i` with qubit 0 as the LEAST
significant bit (same index 1 -> qubit pattern "100"). This was
confirmed directly by preparing each computational basis vector `e_i`
in both frameworks and comparing the resulting measured bitstring, not
assumed from documentation. **This module corrects for it by applying
a bit-reversal permutation to the amplitude vector before handing it
to CUDA-Q** (`bit_reverse_amplitude_vector`), so that CUDA-Q's qubit i
plays the IDENTICAL physical role PennyLane's wire i plays -- without
this correction, the two circuits would prepare DIFFERENT (bit-reversed)
quantum states from the same input feature vector, which would then be
silently, incorrectly reported as "amplitude encoding," per the explicit
instruction not to substitute a different state-preparation result.
"""

from __future__ import annotations

import numpy as np

import cudaq

N_QUBITS = 3
N_LAYERS = 2
N_AMPLITUDES = 2 ** N_QUBITS  # 8
N_REDUCED_FEATURES = 6  # this project's existing feature-reduction width


def strongly_entangling_ranges(n_qubits: int, n_layers: int) -> list[int]:
    if n_qubits <= 1:
        return [0] * n_layers
    return [(l % (n_qubits - 1)) + 1 for l in range(n_layers)]


RANGES = strongly_entangling_ranges(N_QUBITS, N_LAYERS)  # [1, 2] for (3, 2)


def bit_reverse_index(i: int, n_qubits: int) -> int:
    return int(format(i, f"0{n_qubits}b")[::-1], 2)


def bit_reverse_amplitude_vector(amplitudes, n_qubits: int) -> list[complex]:
    """Permutes `amplitudes` (length `2**n_qubits`) so that CUDA-Q's
    little-endian `qvector(state)` convention reproduces PennyLane's
    big-endian `AmplitudeEmbedding` convention -- see module docstring.
    Verified empirically in `validate_equivalence.py` by comparing
    measured basis-state bitstrings for every computational basis
    vector, not merely asserted here."""
    n = len(amplitudes)
    assert n == 2 ** n_qubits, (n, n_qubits)
    out = [0j] * n
    for i in range(n):
        out[bit_reverse_index(i, n_qubits)] = complex(amplitudes[i])
    return out


def pad_to_amplitude_vector(features: np.ndarray, n_amplitudes: int = N_AMPLITUDES) -> np.ndarray:
    """`qml.AmplitudeEmbedding(..., pad_with=0.0)`'s own padding
    behavior: append zeros until length `2**n_qubits`. `features` must
    already be L2-normalized (as the padded zeros do not change the
    norm, the padded vector is still unit-norm)."""
    assert features.shape[-1] <= n_amplitudes
    padded = np.zeros(n_amplitudes, dtype=features.dtype)
    padded[: features.shape[-1]] = features
    return padded


@cudaq.kernel
def amplitude_encoding_circuit(amplitudes: list[complex], weights: list[float]):
    """`amplitudes`: length-8, bit-reversal-corrected, unit-norm state
    vector (see `bit_reverse_amplitude_vector`). `weights`: flattened
    `(N_LAYERS, N_QUBITS, 3)` `StronglyEntanglingLayers` weight tensor,
    same flattening convention as `angle_encoding.py`."""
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
    results = cudaq.observe(amplitude_encoding_circuit, observables, amplitudes_corrected, weights_flat)
    return [r.expectation() for r in results]


def flatten_strongly_entangling_weights(weights: np.ndarray) -> list[float]:
    assert weights.shape == (N_LAYERS, N_QUBITS, 3), weights.shape
    return [float(v) for v in weights.reshape(-1)]


def l2_normalize(x: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    """Identical rule to `encodings.l2_normalize_for_amplitude_encoding`'s
    non-zero-vector branch -- the zero-vector special case is not
    reproduced here since this smoke test never produces one; the real
    equivalence test (`validate_equivalence.py`) calls the ACTUAL
    project function directly instead of reimplementing it, so both
    sides are guaranteed identical, not just similarly written."""
    norm = np.linalg.norm(x)
    return x / max(norm, eps)


if __name__ == "__main__":
    cudaq.set_target("qpp-cpu")
    rng = np.random.default_rng(42)
    raw_features = rng.normal(size=N_REDUCED_FEATURES)
    normalized = l2_normalize(raw_features)
    padded = pad_to_amplitude_vector(normalized)
    corrected = bit_reverse_amplitude_vector(padded.astype(complex), N_QUBITS)

    weights = rng.uniform(-np.pi, np.pi, size=(N_LAYERS, N_QUBITS, 3))
    weights_flat = flatten_strongly_entangling_weights(weights)

    expvals = run_expectation_values(corrected, weights_flat)
    print("Amplitude encoding (native, 3 qubits) -- smoke test (qpp-cpu, seed=42)")
    print("ranges used:", RANGES)
    print("normalized features:", normalized)
    print("PauliZ expectation values:", expvals)
