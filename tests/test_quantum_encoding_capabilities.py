"""Tests for quantum_encoding/capabilities.py's dynamic capability
schema: every field must be a real constant or a real live-checked
value, never an invented placeholder."""
from __future__ import annotations

from scm_dataset.modeling.quantum_encoding.capabilities import get_capabilities


def test_capabilities_lists_all_three_real_encodings():
    caps = get_capabilities()
    names = {e["name"] for e in caps["encodings"]}
    assert names == {"angle", "amplitude", "basis"}
    for encoding in caps["encodings"]:
        assert encoding["n_qubits"] > 0


def test_capabilities_lists_all_four_real_ansatze_with_honest_reachability():
    caps = get_capabilities()
    names = {a["name"] for a in caps["ansatze"]}
    assert names == {"strongly_entangling", "basic_entangler", "hardware_efficient_ring", "reduced_entanglement"}
    by_name = {a["name"]: a for a in caps["ansatze"]}
    # the two ansatze this workspace's own endpoints can actually build
    assert any("this workspace" in r for r in by_name["strongly_entangling"]["reachable_via"])
    # the two research-only ansatze must say plainly they aren't reachable through this workspace
    assert any("NOT reachable" in r for r in by_name["hardware_efficient_ring"]["reachable_via"])
    assert any("NOT reachable" in r for r in by_name["reduced_entanglement"]["reachable_via"])


def test_capabilities_states_no_live_execution_exists():
    caps = get_capabilities()
    assert caps["live_hardware_execution_exists"] is False
    assert "NotImplementedError" in caps["live_execution_note"]


def test_capabilities_device_checks_are_real_not_hardcoded_true():
    caps = get_capabilities()
    quantum_devices = caps["devices"]["quantum_simulator"]
    # these two keys must come from an actual live check (see execution_matrix.py),
    # not a blanket assumption -- just assert they're booleans, not missing/None
    assert isinstance(quantum_devices["pennylane_lightning_gpu_available"], bool)
    assert isinstance(quantum_devices["qiskit_aer_gpu_available"], bool)
    assert caps["cudaq_installed"] is False
