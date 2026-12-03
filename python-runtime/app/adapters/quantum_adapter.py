"""Isolated integration adapter wrapping real, already-implemented,
already-tested quantum circuit code for the Quantum Engineer workspace.

No research methodology is touched: this module only calls existing,
unmodified functions from `scm_dataset.modeling.quantum_encoding`
(`costing.circuit_metrics`, `transpilation.transpile_and_compare`) --
real PennyLane/Qiskit circuit construction and introspection, not a
simulation of a simulation. `circuit_metrics` genuinely builds a
`QuantumEncodingHead` and measures its real circuit structure via
`qml.specs`; `transpile_and_compare` genuinely runs Qiskit's transpiler.

Both CUDA-Q and qBraid were evaluated in an earlier phase and rejected
(not installed; see docs/qbraid/FINAL_QBRAID_EVALUATION.md and
docs/results/PHASE_14_CUDAQ_TECHNOLOGY_ASSESSMENT.md) -- there is no
live quantum-hardware or cloud-simulator execution path anywhere in this
project, confirmed by direct import checks, not assumed. Everything this
adapter exposes runs on PennyLane's `default.qubit` / Qiskit-Aer local
classical simulators only.
"""

from __future__ import annotations

from scm_dataset.modeling.quantum_encoding.circuit_builder import ENCODING_TYPES
from scm_dataset.modeling.quantum_encoding.costing import circuit_metrics
from scm_dataset.modeling.quantum_encoding.transpilation import transpile_and_compare

ALLOWED_ANSATZE = ("strongly_entangling", "basic_entangler")


class QuantumAdapterError(ValueError):
    pass


def get_circuit_metrics(encoding_type: str, n_layers: int, ansatz: str) -> dict:
    if encoding_type not in ENCODING_TYPES:
        raise QuantumAdapterError(f"Unknown encoding_type '{encoding_type}'. Allowed: {ENCODING_TYPES}")
    if ansatz not in ALLOWED_ANSATZE:
        raise QuantumAdapterError(f"Unknown ansatz '{ansatz}'. Allowed: {ALLOWED_ANSATZE}")
    if n_layers < 1 or n_layers > 10:
        raise QuantumAdapterError("n_layers must be between 1 and 10")
    return circuit_metrics(encoding_type, n_layers=n_layers, ansatz=ansatz)


def get_transpile_comparison(encoding_type: str, optimization_level: int) -> dict:
    if encoding_type not in ENCODING_TYPES:
        raise QuantumAdapterError(f"Unknown encoding_type '{encoding_type}'. Allowed: {ENCODING_TYPES}")
    if optimization_level not in (0, 1, 2, 3):
        raise QuantumAdapterError("optimization_level must be 0-3")
    return transpile_and_compare(encoding_type, optimization_level=optimization_level)
