"""Smoke/numerical test for scripts/run_phase15_cudaq_cross_target_check.py
(Phase 15, extended roadmap): confirms CUDA-Q's `nvidia` (GPU) and
`qpp-cpu` (CPU) targets agree on the same circuit and parameters.
`cudaq` is not a dependency of this project's own environment and is
expected to be absent here -- skipped, not failed, when unavailable."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

cudaq = pytest.importorskip("cudaq")
from cudaq import spin  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from run_phase15_cudaq_cross_target_check import N_LAYERS, N_QUBITS, circuit  # noqa: E402


def test_nvidia_and_qpp_cpu_targets_agree_within_fp32_precision():
    rng = np.random.default_rng(1)
    n_params = N_QUBITS * N_LAYERS
    params = list(rng.uniform(0, 3.14, size=n_params))
    observable = spin.z(0) + spin.z(2) + spin.z(5)

    cudaq.set_target("nvidia")
    gpu_result = cudaq.observe(circuit, observable, params).expectation()

    cudaq.set_target("qpp-cpu")
    cpu_result = cudaq.observe(circuit, observable, params).expectation()

    assert abs(gpu_result - cpu_result) < 1e-5
