"""Dynamic capability schema for the Quantum Engineer workspace: what
encodings/ansatze/devices actually exist and are actually usable right
now, so the frontend builds its configuration controls from this instead
of hardcoding a list that can drift from what the backend really
supports. Every field here is either a real, verified constant from this
project's own circuit-construction modules, or a live capability check
(never a name-matched guess) -- see `execution_matrix.py`, whose checks
this reuses rather than re-deriving.
"""
from __future__ import annotations

import importlib.util

from .circuit_builder import ANSATZ_BUILDERS as ENCODING_MODULE_ANSATZE
from .circuit_builder import ENCODING_TYPES, n_qubits_for_encoding
from .execution_matrix import classical_gnn_device_capabilities, quantum_simulator_device_capabilities
from ..quantum.circuit import ANSATZ_BUILDERS as RESEARCH_MODULE_ANSATZE
from ..quantum.circuit import CUSTOM_ANSATZE as RESEARCH_CUSTOM_ANSATZE

ENCODING_DESCRIPTIONS = {
    "angle": "AngleEmbedding (RY) of a reduced feature vector in [-pi, pi]; this workspace's original encoding.",
    "amplitude": "AmplitudeEmbedding of an L2-normalized feature vector; needs ceil(log2(n_features)) qubits.",
    "basis": "BasisEmbedding of a sign-thresholded (>0) bit vector; one qubit per reduced feature, no further reduction.",
}

ANSATZ_DESCRIPTIONS = {
    "strongly_entangling": "PennyLane StronglyEntanglingLayers: 3 rotation params/qubit/layer + a range-parameterized entangling pattern.",
    "basic_entangler": "PennyLane BasicEntanglerLayers: 1 rotation param/qubit/layer, default RX + ring CNOT.",
    "hardware_efficient_ring": "Phase 3 Ansatz 2: RY then RZ per qubit per layer (2 params/qubit/layer) + a CNOT ring (wraparound included).",
    "reduced_entanglement": "Phase 3 Ansatz 3: RY only per qubit per layer (1 param/qubit/layer) + a CNOT chain (linear, no wraparound).",
}


def _cudaq_available() -> bool:
    return importlib.util.find_spec("cudaq") is not None


def get_capabilities() -> dict:
    """Everything the Quantum Engineer workspace's configuration forms
    need, in one call. `reachable_via` on each ansatz says which real
    code path actually offers it today: the `quantum_encoding` module
    (angle/amplitude/basis x strongly_entangling/basic_entangler,
    reachable through this workspace's Circuit Designer/Optimization/
    Encoding Studio pages) and the `quantum` module (angle-only x all 4
    ansatze, used by the QGNN-v4 research pipeline's own training
    scripts, not exposed through any web endpoint today) are genuinely
    different code paths with different ansatz support -- stated
    plainly rather than presenting a misleading full cross-product."""
    encodings = []
    for encoding_type in ENCODING_TYPES:
        encodings.append({
            "name": encoding_type,
            "description": ENCODING_DESCRIPTIONS[encoding_type],
            "n_qubits": n_qubits_for_encoding(encoding_type),
            "reachable_via": "quantum_encoding module (this workspace)",
        })

    ansatze = []
    for name in sorted(ENCODING_MODULE_ANSATZE):
        ansatze.append({
            "name": name,
            "description": ANSATZ_DESCRIPTIONS[name],
            "reachable_via": ["quantum_encoding module (this workspace, all 3 encodings)",
                              "quantum module (QGNN-v4 research pipeline, angle encoding only)"],
        })
    for name in sorted(RESEARCH_CUSTOM_ANSATZE):
        ansatze.append({
            "name": name,
            "description": ANSATZ_DESCRIPTIONS[name],
            "reachable_via": ["quantum module (QGNN-v4 research pipeline, angle encoding only) -- "
                              "NOT reachable through this workspace's circuit-metrics/circuit-gates endpoints today"],
        })

    return {
        "encodings": encodings,
        "ansatze": ansatze,
        "diff_methods": ["backprop"],
        "measurement": "expval(PauliZ) per qubit",
        "devices": {
            "classical_gnn": classical_gnn_device_capabilities(),
            "quantum_simulator": quantum_simulator_device_capabilities(),
        },
        "cudaq_installed": _cudaq_available(),
        "live_hardware_execution_exists": False,
        "live_execution_note": (
            "No live circuit-execution engine exists anywhere in this platform -- "
            "run_quantum_experiment_task is an explicit NotImplementedError stub "
            "(see docs/implementation/IMPLEMENTATION_STATUS.md). Everything this "
            "workspace measures runs on a local classical simulator (PennyLane "
            "default.qubit/lightning.*, or Qiskit-Aer for transpilation), never "
            "real quantum hardware or a cloud simulator."
        ),
    }
