import threading

import pytest

from app.adapters.quantum_adapter import (
    QuantumAdapterError,
    get_capabilities,
    get_circuit_gates,
    get_circuit_metrics,
    get_transpile_comparison,
    get_transpile_gate_lists,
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


def test_get_transpile_gate_lists_returns_real_literal_gate_sequences():
    result = get_transpile_gate_lists("angle", optimization_level=2)
    assert result["n_qubits"] > 0
    assert len(result["original_gates"]) > 0
    assert len(result["transpiled_gates"]) > 0
    assert all("name" in g and "wires" in g for g in result["original_gates"])
    assert all("name" in g and "wires" in g for g in result["transpiled_gates"])


def test_get_transpile_gate_lists_rejects_invalid_optimization_level():
    with pytest.raises(QuantumAdapterError):
        get_transpile_gate_lists("angle", optimization_level=9)


def test_get_capabilities_returns_real_schema():
    caps = get_capabilities()
    assert {e["name"] for e in caps["encodings"]} == {"angle", "amplitude", "basis"}
    assert caps["live_hardware_execution_exists"] is False


def test_get_capabilities_includes_execution_backend_targets():
    caps = get_capabilities()
    keys = {t["key"] for t in caps["execution_backend_targets"]}
    assert keys == {"pennylane_default", "qiskit_aer", "cudaq", "qbraid"}
    assert isinstance(caps["qbraid_installed"], bool)
    pennylane_target = next(t for t in caps["execution_backend_targets"] if t["key"] == "pennylane_default")
    assert pennylane_target["installed"] is True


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


def test_concurrent_circuit_metrics_and_gates_calls_do_not_hang_or_crash():
    """Regression test for a real, reproduced bug: PennyLane's queuing
    machinery is process-global, not thread-local, and two circuit
    constructions running concurrently on separate threads (exactly
    what two simultaneous FastAPI requests do) reliably hung or raised
    `IndexError: pop from an empty list` before `_pennylane_lock` was
    added. Uses amplitude encoding + lightning.qubit, the combination
    that reproduced it."""
    errors: list[tuple[str, Exception]] = []

    def run_metrics() -> None:
        try:
            get_circuit_metrics("amplitude", 1, "strongly_entangling", "lightning.qubit")
        except Exception as e:  # noqa: BLE001 -- recording for the assertion below
            errors.append(("metrics", e))

    def run_gates() -> None:
        try:
            get_circuit_gates("amplitude", 1, "strongly_entangling", "lightning.qubit")
        except Exception as e:  # noqa: BLE001
            errors.append(("gates", e))

    t1 = threading.Thread(target=run_metrics)
    t2 = threading.Thread(target=run_gates)
    t1.start()
    t2.start()
    t1.join(timeout=20)
    t2.join(timeout=20)

    assert not t1.is_alive(), "circuit_metrics call hung under concurrency"
    assert not t2.is_alive(), "circuit_gates call hung under concurrency"
    assert errors == []
