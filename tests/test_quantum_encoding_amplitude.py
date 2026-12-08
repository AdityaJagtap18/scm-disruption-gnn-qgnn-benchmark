"""Tests for quantum_encoding/encodings.py's amplitude-encoding
functions (FDE prompt Phase 8: "amplitude normalization", "state
preparation")."""

from __future__ import annotations

import math

import numpy as np
import pytest
import torch

from scm_dataset.modeling.quantum_encoding.encodings import (
    AMPLITUDE_ENCODING_N_QUBITS,
    N_REDUCED_FEATURES,
    amplitude_encoding_qubits,
    l2_normalize_for_amplitude_encoding,
    validate_amplitude_state,
)


def test_amplitude_encoding_qubits_matches_ceil_log2():
    assert amplitude_encoding_qubits(6) == 3  # ceil(log2(6)) = 3
    assert amplitude_encoding_qubits(4) == 2  # ceil(log2(4)) = 2
    assert amplitude_encoding_qubits(1) == 1  # clamped to at least 1, not 0
    assert amplitude_encoding_qubits(8) == 3  # ceil(log2(8)) = 3 (exact power of two)


def test_amplitude_encoding_qubits_rejects_invalid_input():
    with pytest.raises(ValueError):
        amplitude_encoding_qubits(0)


def test_l2_normalize_produces_unit_norm_for_ordinary_vectors():
    x = torch.tensor([[3.0, 4.0, 0.0, 0.0, 0.0, 0.0]])  # norm = 5
    normalized = l2_normalize_for_amplitude_encoding(x)
    assert abs(normalized.norm(p=2).item() - 1.0) < 1e-9
    assert torch.allclose(normalized, torch.tensor([[0.6, 0.8, 0.0, 0.0, 0.0, 0.0]]), atol=1e-9)


def test_l2_normalize_handles_zero_vector_safely():
    x = torch.zeros(1, N_REDUCED_FEATURES)
    normalized = l2_normalize_for_amplitude_encoding(x)
    assert torch.isfinite(normalized).all(), "zero vector must not produce NaN/Inf"
    assert abs(normalized.norm(p=2).item() - 1.0) < 1e-9
    expected = 1.0 / math.sqrt(N_REDUCED_FEATURES)
    assert torch.allclose(normalized, torch.full((1, N_REDUCED_FEATURES), expected), atol=1e-9)


def test_l2_normalize_handles_negative_valued_features():
    x = torch.tensor([[-3.0, 4.0, 0.0, 0.0, 0.0, 0.0]])  # norm = 5, one negative entry
    normalized = l2_normalize_for_amplitude_encoding(x)
    assert abs(normalized.norm(p=2).item() - 1.0) < 1e-9
    assert normalized[0, 0].item() < 0  # sign preserved


def test_l2_normalize_batched_rows_independent():
    x = torch.tensor([[3.0, 4.0, 0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]])
    normalized = l2_normalize_for_amplitude_encoding(x)
    assert abs(normalized[0].norm(p=2).item() - 1.0) < 1e-9
    assert abs(normalized[1].norm(p=2).item() - 1.0) < 1e-9  # zero row handled independently of the non-zero row


def test_validate_amplitude_state_flags_valid_and_invalid_states():
    valid = np.array([0.6, 0.8, 0.0, 0.0])  # len=4=2**2, unit norm
    result = validate_amplitude_state(valid)
    assert result["is_power_of_two_length"] is True
    assert result["unit_norm"] is True
    assert result["is_real"] is True

    not_unit_norm = np.array([1.0, 1.0, 0.0, 0.0])
    result2 = validate_amplitude_state(not_unit_norm)
    assert result2["unit_norm"] is False

    not_power_of_two = np.array([0.6, 0.8, 0.0])
    result3 = validate_amplitude_state(not_power_of_two)
    assert result3["is_power_of_two_length"] is False


def test_amplitude_encoding_n_qubits_constant_matches_formula():
    assert AMPLITUDE_ENCODING_N_QUBITS == amplitude_encoding_qubits(N_REDUCED_FEATURES)
