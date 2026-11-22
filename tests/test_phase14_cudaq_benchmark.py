"""Smoke test for scripts/run_phase14_cudaq_benchmark.py (Phase 14,
extended roadmap). `cudaq` is not a dependency of this project's own
environment (see the script's own docstring for why) and is not expected
to be installed here -- this test is skipped, not failed, when it is
unavailable."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

cudaq = pytest.importorskip("cudaq")

from run_phase14_cudaq_benchmark import make_circuit, time_batch  # noqa: E402


def test_make_circuit_and_time_batch_run_without_error():
    cudaq.set_target("qpp-cpu")
    circuit = make_circuit(n_qubits=4, n_layers=2)
    dt = time_batch(circuit, n_params=8, batch_size=2)
    assert dt > 0
