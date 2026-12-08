"""Quantum-encoding head: a `HybridQuantumHead`-equivalent
(`quantum.heads.HybridQuantumHead`) parametrized by which encoding
(angle/amplitude/basis) feeds the quantum circuit, for the FDE prompt's
Phase 5 primary-split comparison.

Consumes the SAME frozen GraphSAGE-Full supplier embedding as every
other QGNN-v4-family head (raw `hidden_dim`-dim, via
`graph_embedding_reduction.extract_supplier_embeddings`, reused
unchanged -- no PCA), reduced by its OWN trainable
`Linear(in_dim, N_REDUCED_FEATURES)` bottleneck, identical in width to
`HybridQuantumHead`'s own `Linear(in_dim, n_qubits=6)` -- so this
comparison isolates "which encoding" from "how much the embedding is
reduced," exactly as `HybridQuantumHead` vs.
`MatchedCapacityClassicalHead` already isolates "quantum circuit vs.
plain activation" from the same reduction.

Does not modify `quantum/heads.py` or any class it defines."""

from __future__ import annotations

import math

import torch
import torch.nn as nn

from .circuit_builder import ENCODING_TYPES, build_encoding_quantum_layer, n_qubits_for_encoding
from .encodings import (
    N_REDUCED_FEATURES,
    l2_normalize_for_amplitude_encoding,
    quantize_to_bits_for_basis_encoding,
)


class QuantumEncodingHead(nn.Module):
    def __init__(
        self,
        in_dim: int,
        encoding_type: str = "angle",
        n_layers: int = 2,
        ansatz: str = "strongly_entangling",
        diff_method: str = "backprop",
        device_name: str = "default.qubit",
    ):
        super().__init__()
        if encoding_type not in ENCODING_TYPES:
            raise ValueError(f"unknown encoding_type={encoding_type!r}, expected one of {ENCODING_TYPES}")
        self.encoding_type = encoding_type
        self.n_layers = n_layers
        self.ansatz = ansatz
        self.device_name = device_name
        self.reduce = nn.Linear(in_dim, N_REDUCED_FEATURES)
        self.quantum, self.n_qubits = build_encoding_quantum_layer(
            encoding_type, n_layers=n_layers, ansatz=ansatz, diff_method=diff_method, device_name=device_name,
        )
        self.out = nn.Linear(self.n_qubits, 1)

    def encode(self, h: torch.Tensor) -> torch.Tensor:
        """The classical-to-quantum encoding step in isolation (mirrors
        `quantum.heads.HybridQuantumHeadLayerNorm.encode`'s pattern),
        callable independently of `forward()` for inspection/testing."""
        z = self.reduce(h)
        if self.encoding_type == "angle":
            return math.pi * torch.tanh(z)
        if self.encoding_type == "amplitude":
            return l2_normalize_for_amplitude_encoding(z)
        return quantize_to_bits_for_basis_encoding(z).to(z.dtype)  # basis

    def forward(self, h: torch.Tensor) -> torch.Tensor:
        """`h`: [batch, in_dim] frozen supplier embedding. Returns raw
        logits, shape [batch]."""
        encoded = self.encode(h)
        q_out = self.quantum(encoded).to(torch.float32)
        return self.out(q_out).squeeze(-1)

    def quantum_resource_summary(self) -> dict:
        encoding_descriptions = {
            "angle": "AngleEmbedding, rotation=Y, angle = pi * tanh(Linear(h))",
            "amplitude": "AmplitudeEmbedding (normalized, zero-padded to 2**n_qubits), features = L2_normalize(Linear(h))",
            "basis": "RX(pi*bit) per qubit (measurement-equivalent to BasisEmbedding; BasisEmbedding itself does not support batched execution), bit = (Linear(h) > 0)",
        }
        return {
            "encoding_type": self.encoding_type,
            "qubits": self.n_qubits,
            "n_reduced_features": N_REDUCED_FEATURES,
            "variational_layers": self.n_layers,
            "ansatz": self.ansatz,
            "trainable_quantum_parameters": sum(p.numel() for p in self.quantum.parameters()),
            "total_trainable_parameters": sum(p.numel() for p in self.parameters()),
            "observable": "PauliZ (one per qubit)",
            "encoding": encoding_descriptions[self.encoding_type],
            "backend": self.device_name,
        }
