"""Quantum Encoding, Circuit Costing & Transpilation (FDE prompt, new
extension): amplitude and basis encoding as alternatives to this
project's existing angle encoding, a circuit-costing utility (PennyLane),
and a Qiskit-based transpilation utility -- all purely additive and
isolated from the existing `quantum/` package (angle encoding's own
`quantum.circuit.build_quantum_layer`/`quantum.heads.HybridQuantumHead`
are never modified).
"""

from __future__ import annotations

from .circuit_builder import ENCODING_TYPES, build_encoding_quantum_layer, n_qubits_for_encoding
from .heads import QuantumEncodingHead

__all__ = [
    "ENCODING_TYPES",
    "build_encoding_quantum_layer",
    "n_qubits_for_encoding",
    "QuantumEncodingHead",
]
