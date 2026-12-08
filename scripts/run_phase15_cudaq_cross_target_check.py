#!/usr/bin/env python3
"""Phase 15 (cross-backend comparative evaluation, extended roadmap):
a lightweight numerical sanity check that CUDA-Q's `nvidia` (GPU,
cuStateVec) and `qpp-cpu` (CPU) targets agree on the same circuit and
parameters. Not a full gate-for-gate cross-SDK equivalence check against
PennyLane (that would require hand-building a matching ansatz in
CUDA-Q's kernel DSL for no decision-relevant benefit, since both
PennyLane-Lightning-GPU and CUDA-Q are already rejected on performance
grounds per Phases 13-14) -- this checks the narrower, still meaningful
question of whether CUDA-Q's own two targets are internally consistent
with each other.

`cudaq` is NOT a dependency of this project's own environment (see
`scripts/run_phase14_cudaq_benchmark.py`'s docstring for why); install
it separately in its own venv to run this script.

Usage (in a separate venv with `cudaq` installed):
    python scripts/run_phase15_cudaq_cross_target_check.py
"""

from __future__ import annotations

import sys

try:
    import cudaq
    from cudaq import spin
except ImportError:
    print("cudaq is not installed in this environment -- install it separately "
          "(`pip install cudaq`) in its own venv to run this check. Exiting.")
    sys.exit(0)

import numpy as np

N_QUBITS = 6
N_LAYERS = 2


@cudaq.kernel
def circuit(thetas: list[float]):
    q = cudaq.qvector(N_QUBITS)
    idx = 0
    for layer in range(N_LAYERS):
        for i in range(N_QUBITS):
            ry(thetas[idx], q[i])
            idx += 1
        for i in range(N_QUBITS - 1):
            x.ctrl(q[i], q[i + 1])


def main() -> None:
    rng = np.random.default_rng(0)
    n_params = N_QUBITS * N_LAYERS
    test_param_sets = [list(rng.uniform(0, 3.14, size=n_params)) for _ in range(10)]
    observable = spin.z(0) + spin.z(2) + spin.z(5)

    cudaq.set_target("nvidia")
    gpu_results = [cudaq.observe(circuit, observable, params).expectation() for params in test_param_sets]

    cudaq.set_target("qpp-cpu")
    cpu_results = [cudaq.observe(circuit, observable, params).expectation() for params in test_param_sets]

    diffs = [abs(g - c) for g, c in zip(gpu_results, cpu_results)]
    max_diff = max(diffs)
    print(f"n={len(test_param_sets)} parameter sets, observable=Z0+Z2+Z5")
    print(f"max |nvidia - qpp-cpu| expectation-value difference: {max_diff:.2e}")
    print(f"all differences: {[f'{d:.2e}' for d in diffs]}")
    print(f"\nAgreement within 1e-5 (fp32 cuStateVec vs fp64-default qpp-cpu precision): {max_diff < 1e-5}")


if __name__ == "__main__":
    main()
