#!/usr/bin/env python3
"""CUDA-Q reimplementation of this project's existing ANGLE-encoding
quantum circuit (reference implementation:
`src/scm_dataset/modeling/quantum_encoding/circuit_builder.py::
build_encoding_quantum_layer(encoding_type="angle")`, which itself
reuses `src/scm_dataset/modeling/quantum/circuit.py`'s
`ANSATZ_BUILDERS["strongly_entangling"] = qml.StronglyEntanglingLayers`).

Reference circuit structure (read directly from the PennyLane source,
not assumed):

    qml.AngleEmbedding(inputs, wires=range(6), rotation="Y")   # RY(angle_i) per qubit
    qml.StronglyEntanglingLayers(weights, wires=range(6))       # 2 layers (this project's default n_layers)
    return [qml.expval(qml.PauliZ(i)) for i in range(6)]

`StronglyEntanglingLayers`' own decomposition (`compute_decomposition`,
read from `pennylane/ops/qubit/parametric_ops_multi_qubit.py` via
`qml.StronglyEntanglingLayers.compute_decomposition`), per layer l:
  1. `Rot(weights[l,i,0], weights[l,i,1], weights[l,i,2])` on every
     qubit i -- verified by direct matrix comparison that
     `Rot(phi,theta,omega) == RZ(omega) @ RY(theta) @ RZ(phi)` (matrix
     product order), i.e. applied in TIME order RZ(phi), then
     RY(theta), then RZ(omega).
  2. For every qubit i: `CNOT(control=i, target=(i + ranges[l]) % n_qubits)`
     (a periodic/ring connection), where `ranges` defaults (for
     `ranges=None`, this project's own default -- never overridden) to
     `ranges[l] = (l % (n_qubits - 1)) + 1`. For n_qubits=6, n_layers=2:
     `ranges = (1, 2)` -- confirmed by evaluating the exact formula from
     `StronglyEntanglingLayers.__init__`, not assumed.

No permutation/reordering is needed for angle encoding: AngleEmbedding
applies one independent single-qubit rotation per wire with no
amplitude-vector-index semantics, so CUDA-Q's qubit 0..5 play exactly
the same role as PennyLane's wire 0..5 directly.

The angle values this circuit is fed are `angle_i = pi * tanh(z_i)`,
where `z = Linear(h)` is the frozen-embedding reduction -- computed
OUTSIDE this circuit (identically, in `validate_equivalence.py`, for
both PennyLane and CUDA-Q), per `quantum_encoding.heads.
QuantumEncodingHead.encode`'s own `encoding_type == "angle"` branch.
This file implements the quantum circuit only, taking already-computed
angles as input, exactly mirroring what the PennyLane QNode itself
receives as `inputs`.
"""

from __future__ import annotations

import numpy as np

import cudaq

N_QUBITS = 6
N_LAYERS = 2


def strongly_entangling_ranges(n_qubits: int, n_layers: int) -> list[int]:
    """`StronglyEntanglingLayers`' own default `ranges` formula
    (`ranges=None` case, read directly from its `__init__`): never
    overridden anywhere in this project's existing circuits, so this is
    the one and only ranges sequence ever actually used here."""
    if n_qubits <= 1:
        return [0] * n_layers
    return [(l % (n_qubits - 1)) + 1 for l in range(n_layers)]


RANGES = strongly_entangling_ranges(N_QUBITS, N_LAYERS)  # [1, 2] for (6, 2)


@cudaq.kernel
def angle_encoding_circuit(angles: list[float], weights: list[float]):
    """`weights` is a FLATTENED `(N_LAYERS, N_QUBITS, 3)` tensor, flat
    index `l * N_QUBITS * 3 + i * 3 + c` for layer l, qubit i, Rot
    component c in {0=phi, 1=theta, 2=omega} -- the identical element
    order `weights[..., l, i, c]` is read in the PennyLane reference's
    own `compute_decomposition` (see module docstring)."""
    q = cudaq.qvector(N_QUBITS)

    # Step 1: AngleEmbedding(rotation="Y") -- RY(angle_i) per qubit.
    for i in range(N_QUBITS):
        ry(angles[i], q[i])

    # Step 2: StronglyEntanglingLayers, N_LAYERS layers.
    for l in range(N_LAYERS):
        for i in range(N_QUBITS):
            base = l * N_QUBITS * 3 + i * 3
            phi = weights[base + 0]
            theta = weights[base + 1]
            omega = weights[base + 2]
            # Rot(phi, theta, omega) == RZ(omega) @ RY(theta) @ RZ(phi)
            # (matrix order) => time order: RZ(phi), RY(theta), RZ(omega).
            rz(phi, q[i])
            ry(theta, q[i])
            rz(omega, q[i])
        r = RANGES[l]
        for i in range(N_QUBITS):
            target = (i + r) % N_QUBITS
            x.ctrl(q[i], q[target])


def run_expectation_values(angles: list[float], weights_flat: list[float]) -> list[float]:
    """Exact (shot-free) PauliZ expectation value on every qubit --
    the same `[qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]`
    convention the PennyLane reference returns. Uses whatever target
    `cudaq.set_target(...)` has already been set to by the caller
    (never set here, so validate_equivalence.py controls CPU vs. GPU
    explicitly)."""
    observables = [cudaq.spin.z(i) for i in range(N_QUBITS)]
    results = cudaq.observe(angle_encoding_circuit, observables, angles, weights_flat)
    return [r.expectation() for r in results]


def flatten_strongly_entangling_weights(weights: np.ndarray) -> list[float]:
    """`weights`: numpy array shape `(N_LAYERS, N_QUBITS, 3)` -- the
    exact shape `StronglyEntanglingLayers.shape(N_LAYERS, N_QUBITS)`
    returns and the shape `qml.qnn.TorchLayer` stores this circuit's
    trainable parameter as. Flattens in the same row-major order the
    kernel above indexes with `base = l*N_QUBITS*3 + i*3 + c`."""
    assert weights.shape == (N_LAYERS, N_QUBITS, 3), weights.shape
    return [float(v) for v in weights.reshape(-1)]


if __name__ == "__main__":
    cudaq.set_target("qpp-cpu")
    rng = np.random.default_rng(42)
    angles = [float(v) for v in rng.uniform(-np.pi, np.pi, size=N_QUBITS)]
    weights = rng.uniform(-np.pi, np.pi, size=(N_LAYERS, N_QUBITS, 3))
    weights_flat = flatten_strongly_entangling_weights(weights)
    expvals = run_expectation_values(angles, weights_flat)
    print("Angle encoding -- smoke test (qpp-cpu, random params, seed=42)")
    print("ranges used:", RANGES)
    print("PauliZ expectation values:", expvals)
