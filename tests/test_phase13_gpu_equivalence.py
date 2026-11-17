"""Tests for scripts/run_phase13_gpu_equivalence.py (Phase 13, extended
roadmap): confirms `lightning.gpu`+`adjoint` reproduces `default.qubit`+
`backprop` (the config every prior phase actually trained with) on this
project's exact quantum circuit, for every ansatz the frozen-embedding
pipeline supports. Requires a working CUDA GPU and
`pennylane-lightning-gpu`; skipped where unavailable (e.g. CI without a
GPU) rather than failing."""

from __future__ import annotations

import sys
from pathlib import Path

import pennylane as qml
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from run_phase13_gpu_equivalence import ALL_ANSATZE, compare_one_ansatz  # noqa: E402


def _lightning_gpu_available() -> bool:
    try:
        qml.device("lightning.gpu", wires=2)
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _lightning_gpu_available(), reason="lightning.gpu device not available")


@pytest.mark.parametrize("ansatz", ALL_ANSATZE)
def test_lightning_gpu_matches_default_qubit_within_float64_precision(ansatz):
    """float64, identical starting weights, identical inputs -- both the
    forward output and both input/weight gradients must agree to near
    machine precision (not merely "close"), since `adjoint` and
    `backprop` compute the same analytic gradient via different
    algorithms and any larger discrepancy would indicate a real
    numerical or implementation bug, not expected floating-point noise."""
    result = compare_one_ansatz(ansatz)
    assert result["max_output_diff"] < 1e-6
    assert result["max_input_grad_diff"] < 1e-6
    assert result["max_weight_grad_diff"] < 1e-6
