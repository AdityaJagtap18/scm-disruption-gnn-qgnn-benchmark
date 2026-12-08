"""Tests for quantum_encoding/circuit_builder.py and heads.py (FDE
prompt Phase 8: "circuit composition", "angle encoding compatibility",
"measurement extraction", "CPU execution")."""

from __future__ import annotations

import pytest
import torch

from scm_dataset.modeling.quantum_encoding.circuit_builder import (
    ENCODING_TYPES,
    build_encoding_quantum_layer,
    n_qubits_for_encoding,
)
from scm_dataset.modeling.quantum_encoding.heads import QuantumEncodingHead


def test_n_qubits_for_encoding_differs_for_amplitude():
    assert n_qubits_for_encoding("angle") == 6
    assert n_qubits_for_encoding("basis") == 6
    assert n_qubits_for_encoding("amplitude") == 3  # ceil(log2(6))


def test_build_encoding_quantum_layer_rejects_unknown_encoding():
    with pytest.raises(ValueError):
        build_encoding_quantum_layer("not_a_real_encoding")


def test_build_encoding_quantum_layer_rejects_unsupported_ansatz():
    with pytest.raises(ValueError):
        build_encoding_quantum_layer("angle", ansatz="hardware_efficient_ring")


@pytest.mark.parametrize("encoding_type", ENCODING_TYPES)
def test_quantum_encoding_head_forward_and_backward_run_on_cpu(encoding_type):
    """CPU execution check (Phase 8 item 11) -- every encoding must
    produce finite logits and a backward pass must not raise."""
    torch.manual_seed(0)
    head = QuantumEncodingHead(in_dim=128, encoding_type=encoding_type)
    x = torch.randn(4, 128)
    out = head(x)
    assert out.shape == (4,)
    assert torch.isfinite(out).all()
    out.sum().backward()


def test_angle_encoding_head_matches_existing_hybrid_quantum_head_structure():
    """'Angle encoding compatibility' (Phase 8 item 4): the new angle
    encoding path must produce the SAME measurement-level behavior as
    the project's existing, unmodified `HybridQuantumHead` -- not a
    parallel, silently-different reimplementation of angle encoding."""
    from scm_dataset.modeling.quantum.heads import HybridQuantumHead

    torch.manual_seed(0)
    existing = HybridQuantumHead(in_dim=128, n_qubits=6, n_layers=2, ansatz="strongly_entangling")
    torch.manual_seed(0)
    new = QuantumEncodingHead(in_dim=128, encoding_type="angle", n_layers=2, ansatz="strongly_entangling")

    # Same random seed -> same reduce/quantum weight initialization shapes
    assert existing.reduce.weight.shape == new.reduce.weight.shape
    assert list(existing.quantum.parameters())[0].shape == list(new.quantum.parameters())[0].shape

    with torch.no_grad():
        new.reduce.weight.copy_(existing.reduce.weight)
        new.reduce.bias.copy_(existing.reduce.bias)
        new.quantum.weights.copy_(existing.quantum.weights)
        new.out.weight.copy_(existing.out.weight)
        new.out.bias.copy_(existing.out.bias)

    x = torch.randn(5, 128)
    existing_out = existing(x)
    new_out = new(x)
    assert torch.allclose(existing_out, new_out, atol=1e-6), "angle encoding path diverges from the existing HybridQuantumHead"


def test_quantum_resource_summary_reports_expected_fields():
    head = QuantumEncodingHead(in_dim=128, encoding_type="amplitude")
    summary = head.quantum_resource_summary()
    assert summary["encoding_type"] == "amplitude"
    assert summary["qubits"] == 3
    assert "trainable_quantum_parameters" in summary
    assert "backend" in summary


def test_basis_encoding_reduce_layer_receives_no_gradient():
    """Documents, as an executable test (not just a docstring claim),
    that basis encoding's hard-threshold quantization gives the
    `reduce` layer zero gradient -- see `encodings.
    quantize_to_bits_for_basis_encoding`'s docstring."""
    torch.manual_seed(0)
    head = QuantumEncodingHead(in_dim=128, encoding_type="basis")
    x = torch.randn(4, 128)
    out = head(x)
    out.sum().backward()
    assert head.reduce.weight.grad is None or torch.all(head.reduce.weight.grad == 0)
    assert list(head.quantum.parameters())[0].grad is not None
    assert head.out.weight.grad is not None
