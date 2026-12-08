"""Isolated quantum circuit construction (FDE prompt Phase 2): composes
an ENCODING step (angle / amplitude / basis, `encodings.py`) with a
VARIATIONAL ansatz and measurement, as a plain `nn.Module`
(`qml.qnn.TorchLayer`) -- the same architecture this project's existing
`quantum.circuit.build_quantum_layer` already uses:

    Input embeddings -> Encoding circuit -> Variational circuit -> Measurement

The encoding and variational steps are kept separately identifiable
throughout (never fused into one undifferentiated block): `qml.specs`
run on the encoding-only sub-circuit vs. the full circuit (see
`costing.py`) is how `encoding_circuit_depth`/`variational_circuit_depth`
are computed as genuinely separate numbers, not estimated by splitting a
combined depth in half.

Reuses `quantum.circuit`'s own ansatz-building blocks
(`ANSATZ_BUILDERS`, `_ring_pairs`) for the variational step rather than
reimplementing them -- this module only supports `strongly_entangling`
and `basic_entangler` (the two ansatze `ANSATZ_BUILDERS` covers), which
is sufficient for the approved Phase 5 scope (angle/amplitude/basis
encoding, all on this project's existing `strongly_entangling` default).
`circuit.py`'s two CUSTOM_ANSATZE (`hardware_efficient_ring`,
`reduced_entanglement`) are one-off inline branches there, not isolated
into reusable functions, and are out of scope here -- a future extension
wiring them in would need its own small addition, not a change to this
module's existing encodings.

Entanglement pattern (Phase 2's "linear/circular/all-to-all" requirement)
is controlled by which `ansatz` is selected, exactly as it already is in
`quantum.circuit.build_quantum_layer` -- `strongly_entangling` uses
PennyLane's own range-parameterized entangling pattern (effectively
circular for its default `range` parameter), `basic_entangler` uses a
ring (circular) CNOT pattern. Neither this module nor the existing one
exposes a literal "all-to-all" option; this is stated explicitly as a
limitation (Section 7 of the Phase 5 report) rather than silently
claimed to exist.
"""

from __future__ import annotations

import math

import pennylane as qml
import torch
import torch.nn as nn

from ..quantum.circuit import ANSATZ_BUILDERS
from .encodings import (
    AMPLITUDE_ENCODING_N_QUBITS,
    BASIS_ENCODING_N_QUBITS,
    N_REDUCED_FEATURES,
    amplitude_embedding,
    basis_embedding,
)

ENCODING_TYPES = ("angle", "amplitude", "basis")


def n_qubits_for_encoding(encoding_type: str) -> int:
    """The qubit count each encoding actually uses -- NOT assumed equal
    across encodings. Angle and basis encoding both use
    `N_REDUCED_FEATURES` qubits (one rotation/bit per reduced feature);
    amplitude encoding uses `AMPLITUDE_ENCODING_N_QUBITS` (`ceil(log2(
    N_REDUCED_FEATURES))`), fewer qubits than the other two -- a real,
    reported structural difference between encodings, not normalized
    away."""
    if encoding_type == "angle":
        return N_REDUCED_FEATURES
    if encoding_type == "amplitude":
        return AMPLITUDE_ENCODING_N_QUBITS
    if encoding_type == "basis":
        return BASIS_ENCODING_N_QUBITS
    raise ValueError(f"unknown encoding_type={encoding_type!r}, expected one of {ENCODING_TYPES}")


def build_encoding_quantum_layer(
    encoding_type: str,
    n_layers: int = 2,
    ansatz: str = "strongly_entangling",
    diff_method: str = "backprop",
    device_name: str = "default.qubit",
) -> tuple[nn.Module, int]:
    """Returns `(torch_layer, n_qubits)`. `torch_layer` maps
    `[batch, N_REDUCED_FEATURES]` reduced-embedding features to
    `[batch, n_qubits]` PauliZ expectation values -- the SAME output
    shape convention `quantum.circuit.build_quantum_layer` uses, so
    `heads.py`'s `Linear(n_qubits, 1)` output stage is unchanged across
    encodings other than its input width.

    For amplitude encoding, the raw `N_REDUCED_FEATURES`-dim input is
    L2-normalized by the CALLER (`heads.py`, via
    `encodings.l2_normalize_for_amplitude_encoding`) before reaching this
    function -- kept as a separate, independently-testable step rather
    than folded into the circuit itself. For basis encoding, the caller
    similarly quantizes to 0/1 bits first
    (`encodings.quantize_to_bits_for_basis_encoding`)."""
    if ansatz not in ANSATZ_BUILDERS:
        raise ValueError(f"unknown ansatz={ansatz!r} for quantum_encoding module, expected one of {sorted(ANSATZ_BUILDERS)}")
    n_qubits = n_qubits_for_encoding(encoding_type)
    ansatz_layer = ANSATZ_BUILDERS[ansatz]
    dev = qml.device(device_name, wires=n_qubits)

    if encoding_type == "angle":
        @qml.qnode(dev, interface="torch", diff_method=diff_method)
        def circuit(inputs, weights):
            qml.AngleEmbedding(inputs, wires=range(n_qubits), rotation="Y")
            ansatz_layer(weights, wires=range(n_qubits))
            return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]
    elif encoding_type == "amplitude":
        @qml.qnode(dev, interface="torch", diff_method=diff_method)
        def circuit(inputs, weights):
            amplitude_embedding(inputs, wires=list(range(n_qubits)))
            ansatz_layer(weights, wires=range(n_qubits))
            return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]
    else:  # basis
        @qml.qnode(dev, interface="torch", diff_method=diff_method)
        def circuit(inputs, weights):
            basis_embedding(inputs, wires=list(range(n_qubits)))
            ansatz_layer(weights, wires=range(n_qubits))
            return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]

    weight_shapes = {"weights": ansatz_layer.shape(n_layers, n_qubits)}
    torch_layer = qml.qnn.TorchLayer(circuit, weight_shapes)
    return torch_layer, n_qubits
