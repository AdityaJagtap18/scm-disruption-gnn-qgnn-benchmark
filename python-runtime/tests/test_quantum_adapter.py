import pytest

from app.adapters.quantum_adapter import (
    QuantumAdapterError,
    get_capabilities,
    get_circuit_gates,
    get_circuit_metrics,
    get_transpile_comparison,
)


def test_get_circuit_metrics_returns_real_measured_structure():
    result = get_circuit_metrics("angle", n_layers=2, ansatz="strongly_entangling")
    assert result["encoding_type"] == "angle"
    assert result["measured"]["n_qubits"] > 0
    assert result["measured"]["total_gate_count"] > 0
    assert result["measured"]["circuit_depth"] > 0
    assert "estimated_statevector_memory_bytes" in result["estimated"]


@pytest.mark.parametrize("encoding_type", ["angle", "amplitude", "basis"])
def test_get_circuit_metrics_supports_all_real_encoding_types(encoding_type):
    result = get_circuit_metrics(encoding_type, n_layers=1, ansatz="basic_entangler")
    assert result["encoding_type"] == encoding_type
    assert result["measured"]["n_qubits"] > 0


def test_get_circuit_metrics_rejects_unknown_encoding():
    with pytest.raises(QuantumAdapterError):
        get_circuit_metrics("not-a-real-encoding", n_layers=2, ansatz="strongly_entangling")


def test_get_circuit_metrics_rejects_unknown_ansatz():
    with pytest.raises(QuantumAdapterError):
        get_circuit_metrics("angle", n_layers=2, ansatz="not-a-real-ansatz")


def test_get_circuit_metrics_rejects_out_of_range_layers():
    with pytest.raises(QuantumAdapterError):
        get_circuit_metrics("angle", n_layers=0, ansatz="strongly_entangling")


def test_get_transpile_comparison_returns_real_before_after_metrics():
    result = get_transpile_comparison("angle", optimization_level=1)
    assert result["original"]["gate_count"] > 0
    assert result["transpiled"]["gate_count"] > 0
    assert "gate_count_delta" in result["comparison"]


def test_get_transpile_comparison_rejects_invalid_optimization_level():
    with pytest.raises(QuantumAdapterError):
        get_transpile_comparison("angle", optimization_level=9)


def test_get_capabilities_returns_real_schema():
    caps = get_capabilities()
    assert {e["name"] for e in caps["encodings"]} == {"angle", "amplitude", "basis"}
    assert caps["live_hardware_execution_exists"] is False


def test_get_circuit_gates_returns_real_decomposed_gate_list():
    gates = get_circuit_gates("angle", n_layers=1, ansatz="strongly_entangling")
    assert len(gates) > 0
    assert all("name" in g and "wires" in g for g in gates)


def test_get_circuit_gates_rejects_unknown_encoding():
    with pytest.raises(QuantumAdapterError):
        get_circuit_gates("not-a-real-encoding", n_layers=1, ansatz="strongly_entangling")


def test_get_circuit_metrics_supports_lightning_qubit_device():
    result = get_circuit_metrics("angle", n_layers=1, ansatz="strongly_entangling", device_name="lightning.qubit")
    assert result["device_name"] == "lightning.qubit"
    assert result["measured"]["n_qubits"] > 0


def test_get_circuit_metrics_rejects_unknown_device():
    with pytest.raises(QuantumAdapterError):
        get_circuit_metrics("angle", n_layers=1, ansatz="strongly_entangling", device_name="not-a-real-device")
