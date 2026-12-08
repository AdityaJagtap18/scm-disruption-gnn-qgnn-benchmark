"""Qiskit transpilation utility (FDE prompt Phase 4). Builds an
EQUIVALENT Qiskit `QuantumCircuit` for each encoding type (angle/
amplitude/basis), using REPRESENTATIVE, fixed (seeded, not trained)
parameter values -- Qiskit is used here ONLY for circuit costing and
transpilation metrics, never to train or execute this project's actual
model; PennyLane (`circuit_builder.py`, `heads.py`) remains the only
library that trains anything, per the approved Phase 0 plan.

The entangling pattern mirrors exactly what
`costing.circuit_metrics`/PennyLane's own `qml.specs(level="device")`
measured for `strongly_entangling` at 2 layers (6 CNOTs/layer, a ring:
(0,1),(1,2),...,(n-1,0)) -- not reimplemented independently, so the
Qiskit circuit this module costs is structurally the same circuit the
PennyLane costing module already measured, not a different proxy
circuit that happens to use the same encoding name.

One real, useful difference from the PennyLane costing module (Phase 3):
Qiskit's `StatePreparation` gate (used for amplitude encoding) DOES
decompose into elementary single-/two-qubit gates once transpiled --
unlike PennyLane's `default.qubit`, which implements `AmplitudeEmbedding`
as an opaque, non-decomposed state initialization (confirmed directly,
see `costing.py`'s docstring). This module therefore reports the first
MEASURED (not estimated) decomposed gate count for amplitude encoding's
state-preparation step anywhere in this phase's work.

Per the prompt's explicit warning: `AerSimulator`'s basis-gate set and
the linear `CouplingMap` used below are a representative, DOCUMENTED
simulator configuration, not a specific real quantum hardware target --
never reported as "hardware-specific transpilation."
"""

from __future__ import annotations

import time

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import StatePreparation
from qiskit.transpiler import CouplingMap

from .circuit_builder import n_qubits_for_encoding
from .encodings import AMPLITUDE_ENCODING_N_QUBITS, l2_normalize_for_amplitude_encoding

# A representative superconducting-style basis gate set and a LINEAR
# (nearest-neighbor) coupling map -- documented explicitly (see module
# docstring) as a representative simulator configuration, not a named
# real backend.
DEFAULT_BASIS_GATES = ["rz", "sx", "x", "cx"]
TRANSPILER_SEED = 0
N_VARIATIONAL_LAYERS = 2


def _ring_pairs(n_qubits: int) -> list[tuple[int, int]]:
    """Identical pairing to `quantum.circuit._ring_pairs` (reused by
    name/structure, not imported, since that function is private to the
    existing `quantum` package and this module intentionally stays
    isolated from it, per the approved Phase 0 plan's "create an
    isolated experimental module" requirement)."""
    pairs = [(q, q + 1) for q in range(n_qubits - 1)]
    pairs.append((n_qubits - 1, 0))
    return pairs


def _variational_block(qc: QuantumCircuit, n_qubits: int, n_layers: int, rng: np.random.Generator) -> None:
    """Mirrors `strongly_entangling`'s measured structure (6 CNOTs/layer
    in a ring, one 3-parameter single-qubit rotation per qubit per
    layer): Qiskit's `u(theta, phi, lambda)` is used as the 3-parameter
    single-qubit gate, matching `Rot`'s 3-parameter nature for
    gate-counting purposes -- a representative, documented choice (this
    module costs circuit STRUCTURE, not PennyLane's literal `Rot`
    decomposition, which is not itself a Qiskit-native gate)."""
    pairs = _ring_pairs(n_qubits)
    for _layer in range(n_layers):
        for q in range(n_qubits):
            theta, phi, lam = rng.uniform(0, 2 * np.pi, size=3)
            qc.u(theta, phi, lam, q)
        for c, t in pairs:
            qc.cx(c, t)


def build_qiskit_circuit(encoding_type: str, seed: int = 0) -> QuantumCircuit:
    """Builds the costing-only Qiskit circuit for `encoding_type`, with
    representative (seeded) parameter values. Returns the ORIGINAL
    (un-transpiled) circuit; call `transpile_and_compare` to get
    before/after metrics."""
    rng = np.random.default_rng(seed)
    n_qubits = n_qubits_for_encoding(encoding_type)
    qc = QuantumCircuit(n_qubits, name=f"quantum_encoding_{encoding_type}")

    if encoding_type == "angle":
        angles = rng.uniform(-np.pi, np.pi, size=n_qubits)
        for q, a in enumerate(angles):
            qc.ry(a, q)
    elif encoding_type == "amplitude":
        raw = rng.normal(size=6)  # N_REDUCED_FEATURES, matching encodings.py
        normalized = l2_normalize_for_amplitude_encoding_numpy(raw)
        padded = np.zeros(2 ** AMPLITUDE_ENCODING_N_QUBITS)
        padded[: len(normalized)] = normalized
        qc.append(StatePreparation(padded), range(n_qubits))
    elif encoding_type == "basis":
        bits = (rng.uniform(-1, 1, size=n_qubits) > 0).astype(float)
        for q, b in enumerate(bits):
            qc.rx(np.pi * b, q)
    else:
        raise ValueError(f"unknown encoding_type={encoding_type!r}")

    _variational_block(qc, n_qubits, N_VARIATIONAL_LAYERS, rng)
    qc.measure_all()
    return qc


def l2_normalize_for_amplitude_encoding_numpy(x: np.ndarray) -> np.ndarray:
    """Numpy-only re-implementation of
    `encodings.l2_normalize_for_amplitude_encoding`'s zero-vector-safe
    logic, kept separate because this module never imports `torch` (it
    builds Qiskit circuits from plain numpy arrays) -- the normalization
    RULE is identical (uniform-amplitude fallback below
    `ZERO_VECTOR_EPSILON`), just expressed without a torch dependency."""
    from .encodings import ZERO_VECTOR_EPSILON
    norm = np.linalg.norm(x)
    if norm < ZERO_VECTOR_EPSILON:
        return np.full_like(x, 1.0 / np.sqrt(len(x)))
    return x / norm


def build_encoding_only_qiskit_circuit(encoding_type: str, seed: int = 0) -> QuantumCircuit:
    """Same encoding step as `build_qiskit_circuit`, WITHOUT the
    variational block -- isolates the state-preparation step's own
    transpiled gate count/depth (most useful for amplitude encoding,
    whose `StatePreparation` gate stays opaque in the full circuit's
    top-level `count_ops()` until transpiled, mixed in with the
    variational block's own decomposition -- see module docstring)."""
    rng = np.random.default_rng(seed)
    n_qubits = n_qubits_for_encoding(encoding_type)
    qc = QuantumCircuit(n_qubits, name=f"quantum_encoding_{encoding_type}_encoding_only")
    if encoding_type == "angle":
        for q, a in enumerate(rng.uniform(-np.pi, np.pi, size=n_qubits)):
            qc.ry(a, q)
    elif encoding_type == "amplitude":
        raw = rng.normal(size=6)
        normalized = l2_normalize_for_amplitude_encoding_numpy(raw)
        padded = np.zeros(2 ** AMPLITUDE_ENCODING_N_QUBITS)
        padded[: len(normalized)] = normalized
        qc.append(StatePreparation(padded), range(n_qubits))
    else:
        for q, b in enumerate((rng.uniform(-1, 1, size=n_qubits) > 0).astype(float)):
            qc.rx(np.pi * b, q)
    return qc


def transpile_encoding_only(encoding_type: str, optimization_level: int = 1, seed: int = 0) -> dict:
    """Transpiles ONLY the encoding step (no variational block, no
    measurement) -- the state-preparation-specific analogue of
    `costing.circuit_metrics`'s `encoding_circuit_depth`/
    `state_preparation_gate_count`, but using Qiskit's decomposition,
    which (unlike PennyLane's `default.qubit`) actually breaks
    `AmplitudeEmbedding`/`StatePreparation` down into elementary gates."""
    original = build_encoding_only_qiskit_circuit(encoding_type, seed=seed)
    n_qubits = original.num_qubits
    coupling = CouplingMap.from_line(n_qubits) if n_qubits > 1 else None
    original_ops = original.count_ops()

    t0 = time.perf_counter()
    transpiled = transpile(original, basis_gates=DEFAULT_BASIS_GATES, coupling_map=coupling,
                            optimization_level=optimization_level, seed_transpiler=seed)
    transpilation_time = time.perf_counter() - t0
    transpiled_ops = transpiled.count_ops()
    transpiled_two_qubit = sum(c for g, c in transpiled_ops.items() if g in ("cx", "cz", "swap", "ecr"))

    return {
        "encoding_type": encoding_type, "optimization_level": optimization_level,
        "original": {"gate_count": sum(original_ops.values()), "depth": original.depth(), "op_counts": dict(original_ops)},
        "transpiled": {"gate_count": sum(transpiled_ops.values()), "depth": transpiled.depth(),
                        "two_qubit_gate_count": transpiled_two_qubit, "op_counts": dict(transpiled_ops)},
        "transpilation_time_seconds": transpilation_time,
    }


def transpile_and_compare(encoding_type: str, optimization_level: int = 1, seed: int = 0) -> dict:
    """Transpiles `build_qiskit_circuit(encoding_type, seed)` against
    `DEFAULT_BASIS_GATES` + a linear `CouplingMap`, at the requested
    `optimization_level` (0-3), and reports original vs. transpiled
    circuit metrics, SWAP/routing overhead, and transpilation time."""
    if optimization_level not in (0, 1, 2, 3):
        raise ValueError(f"optimization_level must be 0-3, got {optimization_level}")

    original = build_qiskit_circuit(encoding_type, seed=seed)
    n_qubits = original.num_qubits
    coupling = CouplingMap.from_line(n_qubits) if n_qubits > 1 else None

    original_no_measure = original.remove_final_measurements(inplace=False)
    original_ops = original_no_measure.count_ops()
    original_two_qubit = sum(c for g, c in original_ops.items() if g in ("cx", "cz", "swap", "ecr"))

    t0 = time.perf_counter()
    transpiled = transpile(
        original, basis_gates=DEFAULT_BASIS_GATES, coupling_map=coupling,
        optimization_level=optimization_level, seed_transpiler=seed,
    )
    transpilation_time = time.perf_counter() - t0

    transpiled_no_measure = transpiled.remove_final_measurements(inplace=False)
    transpiled_ops = transpiled_no_measure.count_ops()
    transpiled_two_qubit = sum(c for g, c in transpiled_ops.items() if g in ("cx", "cz", "swap", "ecr"))

    layout = transpiled.layout
    initial_layout = list(layout.initial_layout.get_physical_bits().keys()) if layout is not None else None
    final_layout = list(layout.final_layout.get_physical_bits().keys()) if (layout is not None and layout.final_layout is not None) else None

    return {
        "encoding_type": encoding_type,
        "optimization_level": optimization_level,
        "transpiler_seed": seed,
        "backend_config": {"basis_gates": DEFAULT_BASIS_GATES, "coupling_map": "linear (CouplingMap.from_line)",
                            "note": "representative simulator configuration, NOT a specific real hardware backend"},
        "original": {
            "gate_count": sum(original_ops.values()), "depth": original_no_measure.depth(),
            "two_qubit_gate_count": original_two_qubit, "op_counts": dict(original_ops),
        },
        "transpiled": {
            "gate_count": sum(transpiled_ops.values()), "depth": transpiled_no_measure.depth(),
            "two_qubit_gate_count": transpiled_two_qubit, "op_counts": dict(transpiled_ops),
        },
        "comparison": {
            "gate_count_delta": sum(transpiled_ops.values()) - sum(original_ops.values()),
            "depth_delta": transpiled_no_measure.depth() - original_no_measure.depth(),
            "two_qubit_gate_count_delta": transpiled_two_qubit - original_two_qubit,
            "swap_gates_in_transpiled": transpiled_ops.get("swap", 0),
            "routing_overhead_two_qubit_gates": max(0, transpiled_two_qubit - original_two_qubit),
        },
        "initial_layout": initial_layout,
        "final_layout": final_layout,
        "transpilation_time_seconds": transpilation_time,
    }


def transpile_gate_lists(encoding_type: str, optimization_level: int = 1, seed: int = 0) -> dict:
    """The literal, ordered gate sequences (name + qubit indices) for the
    SAME original/transpiled circuit pair `transpile_and_compare`
    measures the aggregate stats of -- for Circuit Optimization's
    before/after diagram, the Qiskit-side analogue of
    `costing.circuit_gate_list`'s PennyLane gate list. `measure`
    instructions are included as ordinary real gate entries (Qiskit's
    `measure_all()` adds one per qubit at the end), not synthesized."""
    original = build_qiskit_circuit(encoding_type, seed=seed)
    n_qubits = original.num_qubits
    coupling = CouplingMap.from_line(n_qubits) if n_qubits > 1 else None
    transpiled = transpile(original, basis_gates=DEFAULT_BASIS_GATES, coupling_map=coupling,
                            optimization_level=optimization_level, seed_transpiler=seed)

    def _gate_list(qc: QuantumCircuit) -> list[dict]:
        gates = []
        for instruction in qc.data:
            if instruction.operation.name == "barrier":
                continue
            wires = [qc.find_bit(q).index for q in instruction.qubits]
            gates.append({"name": instruction.operation.name, "wires": wires,
                          "n_params": len(instruction.operation.params)})
        return gates

    return {
        "encoding_type": encoding_type,
        "optimization_level": optimization_level,
        "n_qubits": n_qubits,
        "original_gates": _gate_list(original),
        "transpiled_gates": _gate_list(transpiled),
    }
