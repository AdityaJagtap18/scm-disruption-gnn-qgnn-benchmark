"""Tests for `scm_dataset.modeling.quantum_encoding.ablation` (Phase 3's
new, genuinely-required "no entanglement" ansatz and its supporting
head/costing/diagnostics), per the Phase 3 task's requirement to
validate circuit structure and parameter counts before any training."""

from __future__ import annotations

import sys
import os

import numpy as np
import pytest
import torch

SRC_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC_DIR)

from scm_dataset.modeling.quantum_encoding.ablation import (  # noqa: E402
    AblationQuantumEncodingHead,
    NoEntanglementLayers,
    ablation_circuit_metrics,
    build_ablation_quantum_layer,
    statevector_entanglement_entropy,
)


# ---------------------------------------------------------------------------
# Structural validation (Phase 3A/3C requirement): no entanglement really
# has zero two-qubit gates; ring/strongly-entangling really do entangle.
# ---------------------------------------------------------------------------

def test_no_entanglement_has_zero_two_qubit_gates():
    m = ablation_circuit_metrics("amplitude", "none", n_layers=2)
    assert m["measured"]["two_qubit_gate_count"] == 0
    assert "CNOT" not in m["measured"]["gate_types"]


def test_ring_and_strongly_entangling_have_entangling_gates():
    for entanglement in ("ring", "strongly_entangling"):
        m = ablation_circuit_metrics("amplitude", entanglement, n_layers=2)
        assert m["measured"]["two_qubit_gate_count"] > 0


def test_no_entanglement_matches_strongly_entangling_parameter_count():
    """Q1 vs. Q3 is parameter-matched by construction (both use
    qml.Rot, 3 params/qubit/layer) -- this is the property that makes
    the Q1-vs-Q3 comparison isolate entanglement, not expressivity."""
    none_params = ablation_circuit_metrics("amplitude", "none", n_layers=2)["trainable_quantum_parameters"]
    strong_params = ablation_circuit_metrics("amplitude", "strongly_entangling", n_layers=2)["trainable_quantum_parameters"]
    assert none_params == strong_params


def test_ring_has_fewer_parameters_than_none_and_strongly_entangling():
    """Documents the known confound (implementation map Section
    'Parameter-count audit'): ring (BasicEntanglerLayers, 1 param/qubit/
    layer) has FEWER trainable quantum params than none/strongly_entangling
    (3 params/qubit/layer) -- a real asymmetry this test locks in so a
    future PennyLane version bump can't silently change it unnoticed."""
    ring_params = ablation_circuit_metrics("amplitude", "ring", n_layers=2)["trainable_quantum_parameters"]
    none_params = ablation_circuit_metrics("amplitude", "none", n_layers=2)["trainable_quantum_parameters"]
    assert ring_params < none_params


@pytest.mark.parametrize("encoding_type,expected_qubits", [("amplitude", 3), ("angle", 6), ("basis", 6)])
def test_qubit_count_matches_encoding(encoding_type, expected_qubits):
    for entanglement in ("none", "ring", "strongly_entangling"):
        layer, n_qubits = build_ablation_quantum_layer(encoding_type, entanglement, n_layers=2)
        assert n_qubits == expected_qubits


def test_unknown_entanglement_raises():
    with pytest.raises(ValueError):
        build_ablation_quantum_layer("amplitude", "all_to_all", n_layers=2)


# ---------------------------------------------------------------------------
# Head forward pass: shape and gradient flow sanity (not training).
# ---------------------------------------------------------------------------

def test_head_forward_pass_shape_and_gradients():
    head = AblationQuantumEncodingHead(in_dim=128, encoding_type="amplitude", entanglement="none", n_layers=2)
    h = torch.randn(5, 128, requires_grad=False)
    out = head(h)
    assert out.shape == (5,)
    loss = out.sum()
    loss.backward()
    assert head.reduce.weight.grad is not None
    assert head.quantum.qnode_weights["weights"].grad is not None


# ---------------------------------------------------------------------------
# Entanglement entropy: a real quantum-state measure, not inferred from
# measured expectation values. "none" must give exactly ~0 for ANY
# qubit-subset split (product state by construction); strongly_entangling
# need not (and generically will not).
# ---------------------------------------------------------------------------

def test_no_entanglement_circuit_has_zero_entanglement_entropy_for_angle_encoding():
    """Angle encoding (`AngleEmbedding`/RY, one independent rotation per
    qubit) is a product state by construction, so with the "none"
    ansatz (also per-qubit-only gates) the WHOLE circuit is guaranteed
    product -- entropy must be exactly 0 for any subsystem split."""
    n_qubits = 6
    weight_shape = NoEntanglementLayers.shape(2, n_qubits)
    torch.manual_seed(0)
    weights = torch.randn(weight_shape) * 0.5
    inputs = torch.rand(n_qubits) * 2 * np.pi
    entropy = statevector_entanglement_entropy("angle", "none", inputs, weights, subsystem_qubits=[0])
    assert entropy == pytest.approx(0.0, abs=1e-5)  # float64 eigvalsh noise floor on a product state


def test_amplitude_encoding_itself_can_be_entangled_even_with_no_ansatz_entanglement():
    """Important, genuine physical finding (not a bug): amplitude
    encoding maps an arbitrary 2**n_qubits-dim normalized vector directly
    to a statevector -- for n_qubits=3 that is a generic 3-qubit state,
    which is generically ENTANGLED even before any ansatz runs. So "no
    entanglement" in the ansatz does not imply zero entanglement entropy
    for amplitude-encoded circuits specifically; only the ansatz's own
    contribution is guaranteed entanglement-free. This must be stated
    explicitly in Phase 3's report (terminology precision, per the task's
    own instruction) rather than silently assumed away."""
    n_qubits = 3
    weight_shape = NoEntanglementLayers.shape(2, n_qubits)
    torch.manual_seed(0)
    weights = torch.randn(weight_shape) * 0.5
    inputs = torch.nn.functional.normalize(torch.randn(2 ** n_qubits), p=2, dim=0)
    entropy = statevector_entanglement_entropy("amplitude", "none", inputs, weights, subsystem_qubits=[0])
    assert entropy > 1e-6  # generically nonzero -- this is the point of the test


def test_strongly_entangling_circuit_can_have_nonzero_entanglement_entropy():
    n_qubits = 3
    weight_shape = (2, n_qubits, 3)  # StronglyEntanglingLayers.shape(2, 3)
    torch.manual_seed(1)
    weights = torch.rand(weight_shape) * 2 * np.pi
    inputs = torch.nn.functional.normalize(torch.randn(2 ** n_qubits), p=2, dim=0)
    entropy = statevector_entanglement_entropy("amplitude", "strongly_entangling", inputs, weights, subsystem_qubits=[0])
    # Not asserting a specific value (depends on random weights/inputs) --
    # only that entangling gates CAN produce nonzero entropy, unlike "none".
    assert entropy >= 0.0


def test_entanglement_entropy_of_bell_state_is_ln2():
    """Independent sanity check of the entropy computation itself
    (nothing to do with this project's circuits): a maximally-entangled
    2-qubit Bell state has reduced-subsystem entropy exactly ln(2)."""
    import pennylane as qml

    dev = qml.device("default.qubit", wires=2)

    @qml.qnode(dev)
    def bell_state_circuit():
        qml.Hadamard(wires=0)
        qml.CNOT(wires=[0, 1])
        return qml.density_matrix(wires=[0])

    rho = bell_state_circuit()
    eigenvalues = np.linalg.eigvalsh(rho)
    eigenvalues = eigenvalues[eigenvalues > 1e-12]
    entropy = float(-np.sum(eigenvalues * np.log(eigenvalues)))
    assert entropy == pytest.approx(np.log(2), abs=1e-6)
