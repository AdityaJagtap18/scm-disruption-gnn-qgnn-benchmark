"""Tests for quantum_encoding/execution_matrix.py (FDE prompt Phase 8:
"CPU execution", "GPU availability detection")."""

from __future__ import annotations

from scm_dataset.modeling.quantum_encoding.execution_matrix import (
    classical_gnn_device_capabilities,
    execution_matrix,
    quantum_simulator_device_capabilities,
)


def test_classical_gnn_capabilities_reports_actual_torch_state():
    import torch

    caps = classical_gnn_device_capabilities()
    assert caps["cpu"] is True
    assert caps["cuda_available"] == torch.cuda.is_available()


def test_quantum_simulator_capabilities_reports_qiskit_aer_gpu_as_unavailable():
    """Confirmed directly in this environment (standard `qiskit-aer`
    package is CPU-only) -- must not be reported as available just
    because `AerSimulator(device='GPU')` constructs without raising."""
    caps = quantum_simulator_device_capabilities()
    assert caps["qiskit_aer_cpu_available"] is True
    assert caps["qiskit_aer_gpu_available"] is False


def test_execution_matrix_has_four_cells_with_consistent_flags():
    matrix = execution_matrix()
    cells = matrix["matrix"]
    assert len(cells) == 4
    for cell in cells:
        if cell["quantum_simulator_device"] == "GPU":
            # Not marking GPU-quantum cells as enabled even when the
            # device is technically available, per Phases 13-15's
            # settled recommendation against it.
            assert cell["enabled"] is False
        else:
            assert cell["enabled"] == cell["classical_device_available"]


def test_execution_matrix_never_marks_unsupported_device_as_enabled():
    """'Do not mark unsupported GPU execution as a passing benchmark.'"""
    matrix = execution_matrix()
    for cell in matrix["matrix"]:
        if not cell["classical_device_available"] or not cell["quantum_device_available"]:
            assert cell["enabled"] is False
