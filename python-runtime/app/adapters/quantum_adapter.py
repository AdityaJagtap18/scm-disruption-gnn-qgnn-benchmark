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

`_pennylane_lock` serializes every call into PennyLane circuit
construction/decomposition made through this adapter. Found necessary
by reproducing a real failure, not assumed: PennyLane's queuing
machinery (`QueuingManager`'s active-context stack, used while
decomposing `AmplitudeEmbedding`/`Rot` for a device-level `qml.specs`/
`construct_batch` call) is process-global, not thread-local, and two
circuit constructions running concurrently on FastAPI's worker threads
(e.g. the Quantum Engineer UI's simultaneous circuit-metrics +
circuit-gates calls) reliably hang or raise `IndexError: pop from an
empty list` depending on interleaving -- confirmed directly by running
both calls in separate threads. This is a PennyLane thread-safety
limitation, not something this adapter's own code can fix at its
source; serializing access here is the correct mitigation available
without patching the library. No real throughput cost: every
measurement through this adapter is already sub-second.
"""

from __future__ import annotations

import threading

from scm_dataset.modeling.quantum_encoding.capabilities import get_capabilities as _get_capabilities
from scm_dataset.modeling.quantum_encoding.circuit_builder import ENCODING_TYPES
from scm_dataset.modeling.quantum_encoding.costing import circuit_gate_list, circuit_metrics
from scm_dataset.modeling.quantum_encoding.execution_matrix import quantum_simulator_device_capabilities
try:
    # Qiskit (and qiskit-aer) are intentionally not installed in this
    # deployment's server image — heavy, GPU-oriented packages not needed
    # for any of this platform's trained models (PennyLane is the only
    # library that trains anything here; see this module's docstring).
    # Transpilation-costing metrics remain available when running the
    # python-runtime locally with the project's full `[quantum_encoding]`
    # extra installed.
    from scm_dataset.modeling.quantum_encoding.transpilation import transpile_and_compare, transpile_gate_lists
    _TRANSPILATION_AVAILABLE = True
except ImportError:
    _TRANSPILATION_AVAILABLE = False

    def _transpilation_unavailable(*_args, **_kwargs):
        raise QuantumAdapterError(
            "Qiskit-based transpilation metrics are only available running "
            "this service locally (offline mode) with the `quantum_encoding` "
            "extra installed; this deployment omits qiskit/qiskit-aer to "
            "keep the server image lightweight."
        )

    transpile_and_compare = _transpilation_unavailable
    transpile_gate_lists = _transpilation_unavailable

ALLOWED_ANSATZE = ("strongly_entangling", "basic_entangler")
ALLOWED_DEVICES = ("default.qubit", "lightning.qubit", "lightning.gpu")

_pennylane_lock = threading.Lock()


class QuantumAdapterError(ValueError):
    pass


def _validate_common(encoding_type: str, ansatz: str, n_layers: int, device_name: str) -> None:
    if encoding_type not in ENCODING_TYPES:
        raise QuantumAdapterError(f"Unknown encoding_type '{encoding_type}'. Allowed: {ENCODING_TYPES}")
    if ansatz not in ALLOWED_ANSATZE:
        raise QuantumAdapterError(f"Unknown ansatz '{ansatz}'. Allowed: {ALLOWED_ANSATZE}")
    if n_layers < 1 or n_layers > 10:
        raise QuantumAdapterError("n_layers must be between 1 and 10")
    if device_name not in ALLOWED_DEVICES:
        raise QuantumAdapterError(f"Unknown device_name '{device_name}'. Allowed: {ALLOWED_DEVICES}")
    if device_name == "lightning.gpu" and not quantum_simulator_device_capabilities()["pennylane_lightning_gpu_available"]:
        raise QuantumAdapterError("lightning.gpu was requested but is not available on this machine right now "
                                   "(see GET /quantum/capabilities) -- refusing to silently fall back to CPU.")


def get_capabilities() -> dict:
    return _get_capabilities()


def get_circuit_metrics(encoding_type: str, n_layers: int, ansatz: str, device_name: str = "default.qubit") -> dict:
    _validate_common(encoding_type, ansatz, n_layers, device_name)
    with _pennylane_lock:
        return circuit_metrics(encoding_type, n_layers=n_layers, ansatz=ansatz, device_name=device_name)


def get_circuit_gates(encoding_type: str, n_layers: int, ansatz: str, device_name: str = "default.qubit") -> list[dict]:
    _validate_common(encoding_type, ansatz, n_layers, device_name)
    with _pennylane_lock:
        return circuit_gate_list(encoding_type, n_layers=n_layers, ansatz=ansatz, device_name=device_name)


def get_transpile_comparison(encoding_type: str, optimization_level: int) -> dict:
    if encoding_type not in ENCODING_TYPES:
        raise QuantumAdapterError(f"Unknown encoding_type '{encoding_type}'. Allowed: {ENCODING_TYPES}")
    if optimization_level not in (0, 1, 2, 3):
        raise QuantumAdapterError("optimization_level must be 0-3")
    with _pennylane_lock:
        return transpile_and_compare(encoding_type, optimization_level=optimization_level)


def get_transpile_gate_lists(encoding_type: str, optimization_level: int) -> dict:
    if encoding_type not in ENCODING_TYPES:
        raise QuantumAdapterError(f"Unknown encoding_type '{encoding_type}'. Allowed: {ENCODING_TYPES}")
    if optimization_level not in (0, 1, 2, 3):
        raise QuantumAdapterError("optimization_level must be 0-3")
    with _pennylane_lock:
        return transpile_gate_lists(encoding_type, optimization_level=optimization_level)
