"""Phase 3 (entanglement ablation, docs/results/qgnn_research_validation/phase3/):
a "no entanglement" variational layer, plus a head/costing pair that uses
it -- the one genuinely new circuit-construction capability Phase 3
needs that nothing in this repository already provides.

Confirmed during the Phase 3A audit (not assumed): `circuit_builder.py`'s
`build_encoding_quantum_layer` only accepts `ansatz` values present in
`quantum.circuit.ANSATZ_BUILDERS` (`strongly_entangling`,
`basic_entangler`) -- BOTH apply an entangling CNOT pattern
unconditionally (`StronglyEntanglingLayers`' own range-parameterized
pattern, respectively `BasicEntanglerLayers`' ring CNOT). Neither
`circuit_builder.py` nor `quantum/circuit.py` (whose own
`hardware_efficient_ring`/`reduced_entanglement` branches also both
apply CNOTs) has an ansatz with ZERO entangling gates. Phase 3's Q1
experiment (amplitude encoding, no entangling gates) is therefore not
reachable through any existing code path -- this module adds it.

This module is purely additive, exactly like `quantum_encoding/` itself
was additive over `quantum/`: it does not import from, modify, or change
the behavior of `circuit_builder.py`, `heads.py`, `costing.py`, or any
existing production script. `NoEntanglementLayers` is written to the
same duck-typed interface PennyLane's own templates expose (callable as
`layer(weights, wires=...)`, plus a `.shape(n_layers, n_qubits)` static
method) so it slots into the same QNode-construction pattern
`circuit_builder.py` and `quantum/circuit.py` already use, without
needing a different circuit-building style.

Q2 (amplitude + ring entanglement) and Q3/Q4 (amplitude or angle +
strongly-entangling) need NO new code: `basic_entangler`
(`qml.BasicEntanglerLayers`) already IS a ring-CNOT entangler (confirmed
in `quantum/circuit.py`'s own docstring), so Q2 reuses
`build_encoding_quantum_layer(..., ansatz="basic_entangler")` unmodified.
Q3 (amplitude + strongly_entangling) and Q4 (angle + strongly_entangling)
are, respectively, EXACTLY this project's existing `amplitude_quantum`
and `angle_quantum` production arms (`configs/quantum_encoding_v1.yaml`'s
default `ansatz: strongly_entangling`) -- already trained for 30 seeds
each, across all three encoders; Phase 3 reuses those run directories
rather than retraining them (see
`docs/platform-audit/22-phase3-entanglement-ablation-implementation-map.md`).
"""

from __future__ import annotations

import time

import pennylane as qml
import torch
import torch.nn as nn

from .circuit_builder import n_qubits_for_encoding
from .encodings import (
    N_REDUCED_FEATURES,
    amplitude_embedding,
    basis_embedding,
    l2_normalize_for_amplitude_encoding,
    quantize_to_bits_for_basis_encoding,
)

ENTANGLEMENT_STRATEGIES = ("none", "ring", "strongly_entangling")


class NoEntanglementLayers:
    """Per-qubit-per-layer `qml.Rot(a, b, c)` (3 trainable params/qubit/
    layer -- the SAME per-qubit parameter count as
    `qml.StronglyEntanglingLayers`, so Q1 vs. Q3 differs ONLY in the
    presence/absence of entangling gates, not in per-qubit expressivity
    or weight-tensor size) and NOTHING else: zero multi-qubit gates, by
    construction. This is the Q1 control's entire point, so it is
    verified structurally (not just by code review) in
    `tests/test_phase3_entanglement_ablation.py` via `qml.specs`.

    Duck-typed to the same interface PennyLane's own layer templates
    expose, so it is a drop-in substitute for
    `qml.StronglyEntanglingLayers`/`qml.BasicEntanglerLayers` at any call
    site that only relies on that interface."""

    @staticmethod
    def shape(n_layers: int, n_qubits: int) -> tuple[int, int, int]:
        return (n_layers, n_qubits, 3)

    def __call__(self, weights, wires) -> None:
        wires = list(wires)
        n_layers = weights.shape[0]
        for layer in range(n_layers):
            for i, w in enumerate(wires):
                qml.Rot(weights[layer, i, 0], weights[layer, i, 1], weights[layer, i, 2], wires=w)


_ENTANGLEMENT_TO_ANSATZ_BUILDER = {
    "none": NoEntanglementLayers(),
    "ring": qml.BasicEntanglerLayers,
    "strongly_entangling": qml.StronglyEntanglingLayers,
}


def build_ablation_quantum_layer(
    encoding_type: str,
    entanglement: str,
    n_layers: int = 2,
    diff_method: str = "backprop",
    device_name: str = "default.qubit",
) -> tuple[nn.Module, int]:
    """Same `(torch_layer, n_qubits)` return convention as
    `circuit_builder.build_encoding_quantum_layer` (angle/amplitude/basis
    encoding feeding whichever variational layer `entanglement` selects),
    parametrized by `entanglement` instead of by PennyLane ansatz name,
    for Phase 3's three-way {none, ring, strongly_entangling} comparison
    at matched qubit count and layer count."""
    if entanglement not in ENTANGLEMENT_STRATEGIES:
        raise ValueError(f"unknown entanglement={entanglement!r}, expected one of {ENTANGLEMENT_STRATEGIES}")
    n_qubits = n_qubits_for_encoding(encoding_type)
    ansatz_layer = _ENTANGLEMENT_TO_ANSATZ_BUILDER[entanglement]
    dev = qml.device(device_name, wires=n_qubits)

    if encoding_type == "angle":
        @qml.qnode(dev, interface="torch", diff_method=diff_method)
        def circuit(inputs, weights):
            qml.AngleEmbedding(inputs, wires=range(n_qubits), rotation="Y")
            ansatz_layer(weights, wires=range(n_qubits))
            return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]
    elif encoding_type == "amplitude":
        @qml.qnode(dev, interface="torch", diff_method=diff_method)
        def circuit(inputs, weights):
            amplitude_embedding(inputs, wires=list(range(n_qubits)))
            ansatz_layer(weights, wires=range(n_qubits))
            return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]
    else:  # basis
        @qml.qnode(dev, interface="torch", diff_method=diff_method)
        def circuit(inputs, weights):
            basis_embedding(inputs, wires=list(range(n_qubits)))
            ansatz_layer(weights, wires=range(n_qubits))
            return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]

    weight_shapes = {"weights": ansatz_layer.shape(n_layers, n_qubits)}
    torch_layer = qml.qnn.TorchLayer(circuit, weight_shapes)
    return torch_layer, n_qubits


class AblationQuantumEncodingHead(nn.Module):
    """`quantum_encoding.heads.QuantumEncodingHead`-equivalent,
    parametrized by `entanglement` ({"none","ring","strongly_entangling"})
    instead of PennyLane `ansatz` name. Mirrors that class's `encode`/
    `forward`/`quantum_resource_summary` interface exactly so Phase 3's
    training script can reuse the same frozen-encoder/`train_v2_head`/
    `evaluate_v2` pipeline every other head in this project already
    uses, substituting only the model class -- same pattern
    `run_stage2_nonlinear_control_experiment.py` already established for
    `NonlinearClassicalControl`."""

    def __init__(
        self,
        in_dim: int,
        encoding_type: str = "amplitude",
        entanglement: str = "strongly_entangling",
        n_layers: int = 2,
        diff_method: str = "backprop",
        device_name: str = "default.qubit",
    ):
        super().__init__()
        if entanglement not in ENTANGLEMENT_STRATEGIES:
            raise ValueError(f"unknown entanglement={entanglement!r}, expected one of {ENTANGLEMENT_STRATEGIES}")
        self.encoding_type = encoding_type
        self.entanglement = entanglement
        self.n_layers = n_layers
        self.device_name = device_name
        self.reduce = nn.Linear(in_dim, N_REDUCED_FEATURES)
        self.quantum, self.n_qubits = build_ablation_quantum_layer(
            encoding_type, entanglement, n_layers=n_layers, diff_method=diff_method, device_name=device_name,
        )
        self.out = nn.Linear(self.n_qubits, 1)

    def encode(self, h: torch.Tensor) -> torch.Tensor:
        z = self.reduce(h)
        if self.encoding_type == "angle":
            import math

            return math.pi * torch.tanh(z)
        if self.encoding_type == "amplitude":
            return l2_normalize_for_amplitude_encoding(z)
        return quantize_to_bits_for_basis_encoding(z).to(z.dtype)

    def forward(self, h: torch.Tensor) -> torch.Tensor:
        encoded = self.encode(h)
        q_out = self.quantum(encoded).to(torch.float32)
        return self.out(q_out).squeeze(-1)

    def quantum_resource_summary(self) -> dict:
        return {
            "encoding_type": self.encoding_type,
            "entanglement": self.entanglement,
            "qubits": self.n_qubits,
            "n_reduced_features": N_REDUCED_FEATURES,
            "variational_layers": self.n_layers,
            "trainable_quantum_parameters": sum(p.numel() for p in self.quantum.parameters()),
            "total_trainable_parameters": sum(p.numel() for p in self.parameters()),
            "observable": "PauliZ (one per qubit)",
            "backend": self.device_name,
        }


def ablation_circuit_metrics(encoding_type: str, entanglement: str, n_layers: int = 2,
                              device_name: str = "default.qubit", in_dim: int = 128) -> dict:
    """`quantum_encoding.costing.circuit_metrics`-equivalent for the
    ablation head: builds an `AblationQuantumEncodingHead` with random
    (seed-0) weights, runs one representative forward pass, and reports
    measured circuit-structure metrics via `qml.specs(level="device")" --
    same measured-vs-theoretical-estimate separation that module
    documents, same caveat (amplitude encoding's state preparation is
    opaque to `default.qubit`'s decomposition, so its gate count/depth
    there is reported as unavailable, not estimated)."""
    torch.manual_seed(0)
    diff_method = "backprop" if device_name == "default.qubit" else "adjoint"
    head = AblationQuantumEncodingHead(in_dim, encoding_type=encoding_type, entanglement=entanglement,
                                        n_layers=n_layers, diff_method=diff_method, device_name=device_name)
    dummy_input = torch.randn(1, in_dim)

    t0 = time.perf_counter()
    encoded = head.encode(dummy_input)[0]
    weights = head.quantum.qnode_weights["weights"]
    construction_time = time.perf_counter() - t0

    specs = qml.specs(head.quantum.qnode, level="device")(encoded, weights)
    n_executions = 5
    t1 = time.perf_counter()
    for _ in range(n_executions):
        head.quantum(dummy_input.new_zeros(1, len(encoded)) + encoded)
    per_call_time = (time.perf_counter() - t1) / n_executions

    gate_types = dict(specs.resources.gate_types)
    total_gates = sum(gate_types.values())
    two_qubit_gate_count = sum(c for name, c in gate_types.items() if name in {"CNOT", "CZ", "CRX", "CRY", "CRZ", "SWAP"})
    state_prep_decomposition_available = encoding_type != "amplitude"

    return {
        "encoding_type": encoding_type,
        "entanglement": entanglement,
        "measured": {
            "n_qubits": head.n_qubits,
            "n_layers": n_layers,
            "total_gate_count": int(total_gates),
            "gate_types": gate_types,
            "two_qubit_gate_count": int(two_qubit_gate_count),
            "circuit_depth": int(specs.resources.depth),
            "state_prep_decomposition_available": state_prep_decomposition_available,
            "circuit_construction_time_seconds": construction_time,
            "circuit_execution_time_seconds_per_call": per_call_time,
        },
        "trainable_quantum_parameters": sum(p.numel() for p in head.quantum.parameters()),
        "total_trainable_parameters": sum(p.numel() for p in head.parameters()),
        "measurement_count": head.n_qubits,
    }


def statevector_entanglement_entropy(encoding_type: str, entanglement: str, inputs: torch.Tensor,
                                       weights: torch.Tensor, subsystem_qubits: list[int],
                                       n_layers: int = 2) -> float:
    """Von Neumann entanglement entropy of the reduced density matrix on
    `subsystem_qubits`, computed from the circuit's actual STATEVECTOR
    (`qml.density_matrix`, exact on `default.qubit`) -- a genuine
    quantum-state-entanglement measure, not inferred from the measured
    PauliZ expectation values this project's heads otherwise report
    (per the task's own caution: a classical correlation between two
    measured outputs is not evidence of quantum entanglement; this
    function instead reads the entanglement directly off the state that
    produced them).

    For `entanglement="none"`, the circuit is a tensor product of
    single-qubit states by construction (no multi-qubit gate ever
    acts), so this is expected to return ~0 for ANY subsystem split --
    verified, not assumed, in
    `tests/test_phase3_entanglement_ablation.py`."""
    n_qubits = n_qubits_for_encoding(encoding_type)
    ansatz_layer = _ENTANGLEMENT_TO_ANSATZ_BUILDER[entanglement]
    dev = qml.device("default.qubit", wires=n_qubits)

    if encoding_type == "angle":
        @qml.qnode(dev, interface="torch")
        def circuit(inputs, weights):
            qml.AngleEmbedding(inputs, wires=range(n_qubits), rotation="Y")
            ansatz_layer(weights, wires=range(n_qubits))
            return qml.density_matrix(wires=subsystem_qubits)
    elif encoding_type == "amplitude":
        @qml.qnode(dev, interface="torch")
        def circuit(inputs, weights):
            amplitude_embedding(inputs, wires=list(range(n_qubits)))
            ansatz_layer(weights, wires=range(n_qubits))
            return qml.density_matrix(wires=subsystem_qubits)
    else:
        @qml.qnode(dev, interface="torch")
        def circuit(inputs, weights):
            basis_embedding(inputs, wires=list(range(n_qubits)))
            ansatz_layer(weights, wires=range(n_qubits))
            return qml.density_matrix(wires=subsystem_qubits)

    rho = circuit(inputs, weights).detach().numpy()
    eigenvalues = __import__("numpy").linalg.eigvalsh(rho)
    eigenvalues = eigenvalues[eigenvalues > 1e-12]
    import numpy as _np

    return float(-_np.sum(eigenvalues * _np.log(eigenvalues)))
