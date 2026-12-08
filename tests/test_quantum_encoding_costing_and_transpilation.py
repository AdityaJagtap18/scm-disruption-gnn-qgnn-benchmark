"""Tests for quantum_encoding/costing.py and transpilation.py (FDE
prompt Phase 8: "circuit depth calculation", "gate counting",
"transpilation", "backend compatibility")."""

from __future__ import annotations

import pytest

from scm_dataset.modeling.quantum_encoding.circuit_builder import ENCODING_TYPES
from scm_dataset.modeling.quantum_encoding.costing import circuit_gate_list, circuit_metrics
from scm_dataset.modeling.quantum_encoding.transpilation import (
    build_qiskit_circuit,
    transpile_and_compare,
    transpile_encoding_only,
)


@pytest.mark.parametrize("encoding_type", ENCODING_TYPES)
def test_circuit_metrics_reports_measured_and_estimated_separately(encoding_type):
    metrics = circuit_metrics(encoding_type)
    assert "measured" in metrics and "estimated" in metrics
    assert metrics["measured"]["n_qubits"] > 0
    assert metrics["measured"]["circuit_depth"] > 0
    assert metrics["measured"]["total_gate_count"] > 0
    # single + two-qubit + unclassified must account for every gate
    m = metrics["measured"]
    assert m["single_qubit_gate_count"] + m["two_qubit_gate_count"] + m["unclassified_gate_count"] == m["total_gate_count"]


def test_amplitude_encoding_state_prep_not_decomposed_by_pennylane_device():
    """Confirms the documented gap this module reports explicitly (not
    silently): PennyLane's `default.qubit` leaves `AmplitudeEmbedding`
    opaque at `qml.specs(level="device")`."""
    metrics = circuit_metrics("amplitude")
    assert metrics["measured"]["state_prep_decomposition_available"] is False


@pytest.mark.parametrize("encoding_type", ["angle", "basis"])
def test_angle_and_basis_encoding_state_prep_is_decomposed(encoding_type):
    metrics = circuit_metrics(encoding_type)
    assert metrics["measured"]["state_prep_decomposition_available"] is True
    assert metrics["measured"]["state_preparation_gate_count"] > 0


def test_variational_circuit_depth_is_nonnegative_for_every_encoding():
    for encoding_type in ENCODING_TYPES:
        metrics = circuit_metrics(encoding_type)
        assert metrics["variational_circuit_depth"] >= 0


@pytest.mark.parametrize("encoding_type", ENCODING_TYPES)
def test_build_qiskit_circuit_has_expected_qubit_count(encoding_type):
    from scm_dataset.modeling.quantum_encoding.circuit_builder import n_qubits_for_encoding
    qc = build_qiskit_circuit(encoding_type)
    assert qc.num_qubits == n_qubits_for_encoding(encoding_type)


@pytest.mark.parametrize("encoding_type", ENCODING_TYPES)
@pytest.mark.parametrize("optimization_level", [0, 1, 2, 3])
def test_transpile_and_compare_runs_at_every_optimization_level(encoding_type, optimization_level):
    result = transpile_and_compare(encoding_type, optimization_level=optimization_level)
    assert result["transpiled"]["gate_count"] > 0
    assert result["transpiled"]["depth"] > 0
    assert set(result["backend_config"]["basis_gates"]) >= set(result["transpiled"]["op_counts"]) - {"measure", "barrier"}


def test_transpile_and_compare_is_deterministic_given_seed():
    r1 = transpile_and_compare("angle", optimization_level=1, seed=42)
    r2 = transpile_and_compare("angle", optimization_level=1, seed=42)
    assert r1["transpiled"]["gate_count"] == r2["transpiled"]["gate_count"]
    assert r1["transpiled"]["depth"] == r2["transpiled"]["depth"]


def test_transpile_encoding_only_amplitude_state_prep_decomposes_to_real_gates():
    """The one thing PennyLane's own costing module cannot measure for
    amplitude encoding (see test above) -- Qiskit's transpiler DOES
    decompose `StatePreparation` into elementary gates."""
    result = transpile_encoding_only("amplitude")
    assert result["original"]["op_counts"] == {"state_preparation": 1}
    assert "state_preparation" not in result["transpiled"]["op_counts"]
    assert result["transpiled"]["gate_count"] > 1


def test_backend_config_is_documented_as_representative_not_hardware():
    result = transpile_and_compare("angle")
    assert "NOT a specific real hardware backend" in result["backend_config"]["note"]


@pytest.mark.parametrize("encoding_type", ENCODING_TYPES)
def test_circuit_gate_list_returns_real_decomposed_gates(encoding_type):
    gates = circuit_gate_list(encoding_type, n_layers=1, ansatz="strongly_entangling")
    assert len(gates) > 0
    for gate in gates:
        assert gate["name"]
        assert isinstance(gate["wires"], list) and len(gate["wires"]) > 0
        assert gate["n_params"] >= 0


@pytest.mark.parametrize("encoding_type", ENCODING_TYPES)
def test_circuit_metrics_reports_real_per_qubit_expectation_values(encoding_type):
    metrics = circuit_metrics(encoding_type, n_layers=1, ansatz="strongly_entangling")
    z = metrics["measured"]["per_qubit_expectation_z"]
    assert len(z) == metrics["measured"]["n_qubits"]
    assert all(-1.0 <= v <= 1.0 for v in z)


def test_circuit_metrics_device_name_is_echoed_and_changes_which_device_runs():
    default_result = circuit_metrics("angle", device_name="default.qubit")
    lightning_result = circuit_metrics("angle", device_name="lightning.qubit")
    assert default_result["device_name"] == "default.qubit"
    assert lightning_result["device_name"] == "lightning.qubit"
    # same circuit structure regardless of device -- only the simulator backing it differs
    assert default_result["measured"]["n_qubits"] == lightning_result["measured"]["n_qubits"]
