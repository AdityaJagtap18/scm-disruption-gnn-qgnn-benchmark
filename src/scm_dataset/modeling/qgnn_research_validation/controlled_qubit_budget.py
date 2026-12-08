"""Stage 4 (QGNN Research Validation master prompt, Section 7.3):
controlled qubit-budget comparison. The NATIVE amplitude-encoding
configuration (`quantum_encoding.encodings.AMPLITUDE_ENCODING_N_QUBITS
=3`) uses fewer qubits than angle encoding's native 6 -- so any
PR-AUC/separability difference found in Stages 1-3 is confounded with
"different qubit budget," not isolated to "different encoding
strategy" alone. This module adds a SEPARATE, explicitly-labeled
configuration: amplitude encoding padded out to 6 qubits (64 amplitude
slots, the same 6 real features zero-padded into a much larger,
mostly-empty state space) -- same qubit budget as angle encoding,
letting the two encodings be compared at matched qubit count as well as
at their respective native configurations.

Per the master prompt's own instruction, this does NOT replace or
modify the native 3-qubit amplitude configuration
(`quantum_encoding.heads.QuantumEncodingHead`, untouched) -- it is a
separate, additional experimental configuration, trained and reported
alongside it, never silently substituted for it."""

from __future__ import annotations

import pennylane as qml
import torch
import torch.nn as nn

from ..quantum.circuit import ANSATZ_BUILDERS
from ..quantum_encoding.encodings import N_REDUCED_FEATURES, l2_normalize_for_amplitude_encoding


def build_amplitude_encoding_quantum_layer_at_n_qubits(
    n_qubits: int, n_layers: int = 2, ansatz: str = "strongly_entangling",
    diff_method: str = "backprop", device_name: str = "default.qubit",
) -> nn.Module:
    """Generalizes `quantum_encoding.circuit_builder.build_encoding_
    quantum_layer`'s amplitude-encoding branch to an ARBITRARY qubit
    count (that module hardcodes `AMPLITUDE_ENCODING_N_QUBITS=3`) --
    purely for this stage's controlled qubit-budget experiment. Does not
    modify that existing module; this is a separate function reusing
    the same `ANSATZ_BUILDERS`/`amplitude_embedding` building blocks."""
    if ansatz not in ANSATZ_BUILDERS:
        raise ValueError(f"unknown ansatz={ansatz!r}, expected one of {sorted(ANSATZ_BUILDERS)}")
    ansatz_layer = ANSATZ_BUILDERS[ansatz]
    dev = qml.device(device_name, wires=n_qubits)

    @qml.qnode(dev, interface="torch", diff_method=diff_method)
    def circuit(inputs, weights):
        qml.AmplitudeEmbedding(inputs, wires=range(n_qubits), pad_with=0.0, normalize=False)
        ansatz_layer(weights, wires=range(n_qubits))
        return [qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]

    weight_shapes = {"weights": ansatz_layer.shape(n_layers, n_qubits)}
    return qml.qnn.TorchLayer(circuit, weight_shapes)


class AmplitudeEncodingHeadAtNQubits(nn.Module):
    """Mirrors `quantum_encoding.heads.QuantumEncodingHead`'s amplitude
    branch exactly (same `Linear(in_dim, N_REDUCED_FEATURES)` reduce,
    same L2-normalization step), with `n_qubits` as a free parameter
    instead of being fixed at `ceil(log2(N_REDUCED_FEATURES))`."""

    def __init__(self, in_dim: int, n_qubits: int, n_layers: int = 2, ansatz: str = "strongly_entangling",
                 diff_method: str = "backprop", device_name: str = "default.qubit"):
        super().__init__()
        self.n_qubits = n_qubits
        self.n_layers = n_layers
        self.ansatz = ansatz
        self.device_name = device_name
        self.reduce = nn.Linear(in_dim, N_REDUCED_FEATURES)
        self.quantum = build_amplitude_encoding_quantum_layer_at_n_qubits(
            n_qubits, n_layers=n_layers, ansatz=ansatz, diff_method=diff_method, device_name=device_name,
        )
        self.out = nn.Linear(n_qubits, 1)

    def encode(self, h: torch.Tensor) -> torch.Tensor:
        return l2_normalize_for_amplitude_encoding(self.reduce(h))

    def forward(self, h: torch.Tensor) -> torch.Tensor:
        encoded = self.encode(h)
        q_out = self.quantum(encoded).to(torch.float32)
        return self.out(q_out).squeeze(-1)

    def quantum_resource_summary(self) -> dict:
        return {
            "encoding_type": "amplitude_controlled_qubit_budget",
            "qubits": self.n_qubits,
            "n_reduced_features": N_REDUCED_FEATURES,
            "padded_amplitude_slots": 2 ** self.n_qubits,
            "variational_layers": self.n_layers,
            "ansatz": self.ansatz,
            "trainable_quantum_parameters": sum(p.numel() for p in self.quantum.parameters()),
            "total_trainable_parameters": sum(p.numel() for p in self.parameters()),
            "backend": self.device_name,
        }
