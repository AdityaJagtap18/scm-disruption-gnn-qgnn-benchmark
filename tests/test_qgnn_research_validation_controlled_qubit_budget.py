"""Tests for qgnn_research_validation/controlled_qubit_budget.py
(Stage 4, Section 7.3: controlled qubit-budget comparison)."""

from __future__ import annotations

import torch

from scm_dataset.modeling.qgnn_research_validation.controlled_qubit_budget import AmplitudeEncodingHeadAtNQubits


def test_6_qubit_amplitude_head_uses_64_padded_slots():
    head = AmplitudeEncodingHeadAtNQubits(in_dim=128, n_qubits=6)
    summary = head.quantum_resource_summary()
    assert summary["qubits"] == 6
    assert summary["padded_amplitude_slots"] == 64
    assert summary["n_reduced_features"] == 6  # same 6 real features, just more padding


def test_6_qubit_amplitude_head_forward_and_backward_run_on_cpu():
    torch.manual_seed(0)
    head = AmplitudeEncodingHeadAtNQubits(in_dim=128, n_qubits=6)
    x = torch.randn(4, 128)
    out = head(x)
    assert out.shape == (4,)
    assert torch.isfinite(out).all()
    out.sum().backward()
    assert head.reduce.weight.grad is not None  # unlike basis encoding, amplitude is fully differentiable


def test_3_qubit_and_6_qubit_heads_have_different_output_qubit_count():
    head3 = AmplitudeEncodingHeadAtNQubits(in_dim=128, n_qubits=3)
    head6 = AmplitudeEncodingHeadAtNQubits(in_dim=128, n_qubits=6)
    x = torch.randn(2, 128)
    assert head3(x).shape == head6(x).shape == (2,)  # same output shape...
    assert head3.n_qubits != head6.n_qubits  # ...but different internal qubit budget
    assert head3.quantum_resource_summary()["trainable_quantum_parameters"] != head6.quantum_resource_summary()["trainable_quantum_parameters"]
