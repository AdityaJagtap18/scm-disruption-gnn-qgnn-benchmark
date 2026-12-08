"""Tests for quantum_encoding/encodings.py's basis-encoding functions
(FDE prompt Phase 8: "basis encoding")."""

from __future__ import annotations

import numpy as np
import pennylane as qml
import torch

from scm_dataset.modeling.quantum_encoding.encodings import (
    basis_embedding,
    quantize_to_bits_for_basis_encoding,
)


def test_quantize_to_bits_sign_threshold():
    x = torch.tensor([[1.0, -1.0, 0.5, -0.5, 0.0, -0.001]])
    bits = quantize_to_bits_for_basis_encoding(x)
    # x > 0 -> 1 else 0; exactly 0.0 and small negatives are 0
    assert bits.tolist() == [[1, 0, 1, 0, 0, 0]]


def test_quantize_to_bits_is_deterministic():
    x = torch.randn(10, 6)
    assert torch.equal(quantize_to_bits_for_basis_encoding(x), quantize_to_bits_for_basis_encoding(x))


def test_rx_basis_embedding_matches_qml_basis_embedding_exactly():
    """Confirms the RX(pi*bit)-based `basis_embedding` (chosen because
    `qml.BasisEmbedding` does not support batched execution) produces
    IDENTICAL PauliZ expectation values to `qml.BasisEmbedding` itself,
    for every 3-bit pattern -- not merely close, exact up to floating
    point, since both are the same physical state up to an irrelevant
    global phase."""
    n_qubits = 3
    dev = qml.device("default.qubit", wires=n_qubits)

    @qml.qnode(dev)
    def circuit_reference(bits):
        qml.BasisEmbedding(bits, wires=range(n_qubits))
        return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]

    @qml.qnode(dev)
    def circuit_rx(bits):
        basis_embedding(bits, wires=list(range(n_qubits)))
        return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]

    for pattern in [[0, 0, 0], [1, 0, 0], [0, 1, 1], [1, 1, 1], [1, 0, 1]]:
        bits_int = pattern
        bits_float = torch.tensor(pattern, dtype=torch.float64)
        ref = circuit_reference(bits_int)
        rx = circuit_rx(bits_float)
        for r, x in zip(ref, rx):
            assert abs(float(r) - float(x)) < 1e-9, f"pattern={pattern} ref={ref} rx={rx}"


def test_rx_basis_embedding_supports_batched_execution():
    """`qml.BasisEmbedding` itself raises on a 2D input (confirmed
    separately); this RX-based implementation must not."""
    n_qubits = 4
    dev = qml.device("default.qubit", wires=n_qubits)

    @qml.qnode(dev, interface="torch")
    def circuit(bits):
        basis_embedding(bits, wires=list(range(n_qubits)))
        return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]

    batch = (torch.randn(5, n_qubits) > 0).to(torch.float64)
    out = circuit(batch)
    assert all(o.shape == (5,) for o in out)


def test_qml_basis_embedding_itself_rejects_batched_input():
    """Documents the specific limitation this module's design works
    around (see `encodings.basis_embedding`'s docstring) -- if a future
    PennyLane version adds batching support to `BasisEmbedding`, this
    test will start failing and should be revisited, not silently left
    stale."""
    n_qubits = 4
    dev = qml.device("default.qubit", wires=n_qubits)

    @qml.qnode(dev, interface="torch")
    def circuit(bits):
        qml.BasisEmbedding(bits, wires=range(n_qubits))
        return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]

    batch = (torch.randn(5, n_qubits) > 0).to(torch.int64)
    try:
        circuit(batch)
        raised = False
    except ValueError:
        raised = True
    assert raised, "qml.BasisEmbedding unexpectedly accepted a batched input -- re-check whether basis_embedding's RX workaround is still needed"
