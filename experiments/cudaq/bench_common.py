#!/usr/bin/env python3
"""Shared benchmarking helpers for Phase 4 (CPU/GPU performance
benchmarking). Not itself one of the master prompt's named required
files -- a small, honestly-factored support module used by
`benchmark_cpu.py`, `benchmark_gpu.py`, and `benchmark_batch.py`, the
same way `pennylane_reference.py` supported `validate_equivalence.py`
in Phase 3 without being independently required.

Provides:
  - `time_trials`: runs a callable `n_trials` times (after `n_warmup`
    untimed warm-up calls) and returns the raw per-call wall-clock
    times -- never a single averaged number, so mean/std/median can
    all be computed from the same real data, per the master prompt's
    explicit requirement.
  - `GpuSampler`: a background thread that polls `nvidia-smi` at a
    fixed interval during a timed block, recording peak VRAM usage and
    average/peak GPU utilization -- the SAME technique (not a
    framework-specific memory API) used for both CUDA-Q's `nvidia`
    target and PennyLane's `lightning.gpu`, so the two are measured
    identically, not with two different, non-comparable methods.
  - `peak_rss_kb`: current process peak resident set size (system RAM),
    via `resource.getrusage` (Python stdlib, no extra dependency,
    available identically in both the main project venv and the
    isolated CUDA-Q venv).
"""

from __future__ import annotations

import os
import resource
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field

import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import angle_encoding as ang  # noqa: E402
import amplitude_encoding as amp  # noqa: E402
import controlled_amplitude as camp  # noqa: E402

N_LAYERS = 2
BATCH_SIZES = [1, 16, 64, 256]
CIRCUITS = ["angle", "amplitude", "controlled_amplitude"]

CIRCUIT_KERNELS = {
    "angle": ang.angle_encoding_circuit,
    "amplitude": amp.amplitude_encoding_circuit,
    "controlled_amplitude": camp.controlled_amplitude_circuit,
}
CIRCUIT_N_QUBITS = {"angle": ang.N_QUBITS, "amplitude": amp.N_QUBITS, "controlled_amplitude": camp.N_QUBITS}


def generate_cudaq_batch_inputs(circuit: str, batch_size: int, rng: np.random.Generator):
    """Returns `(input_list, weights_flat)` where `input_list` is a
    list of `batch_size` already-prepared per-sample circuit inputs
    (angle lists, or bit-reversal-corrected amplitude vectors), and
    `weights_flat` is a single shared flattened weight tensor (the
    SAME weights applied to every sample in the batch -- matching how
    a real forward pass applies one set of trained weights across a
    batch of different inputs)."""
    n_qubits = CIRCUIT_N_QUBITS[circuit]
    weights_flat = [float(v) for v in rng.uniform(-np.pi, np.pi, size=N_LAYERS * n_qubits * 3)]

    inputs = []
    for _ in range(batch_size):
        if circuit == "angle":
            inputs.append([float(v) for v in rng.uniform(-np.pi, np.pi, size=n_qubits)])
        else:
            raw = rng.normal(size=6)
            normalized = (raw / np.linalg.norm(raw)).astype(complex)
            if circuit == "amplitude":
                padded = amp.pad_to_amplitude_vector(normalized, amp.N_AMPLITUDES)
            else:
                padded = amp.pad_to_amplitude_vector(normalized, camp.N_AMPLITUDES)
            corrected = amp.bit_reverse_amplitude_vector(padded, n_qubits)
            inputs.append(corrected)
    return inputs, weights_flat


def cudaq_batch_forward(circuit: str, inputs: list, weights_flat: list[float]) -> list[list[float]]:
    """Runs the full batch SERIALLY, one `cudaq.observe` call per
    sample -- CUDA-Q's `list[float]`/`list[complex]` kernel arguments
    do NOT support native batch broadcasting in this version (0.17.0),
    confirmed directly: passing a `list[list[float]]` raises
    `RuntimeError: Invalid runtime argument type ... list[float] was
    expected`. This per-sample loop is therefore CUDA-Q's actual,
    necessary batch-execution strategy for this project's circuits,
    not an arbitrary implementation choice -- documented explicitly in
    `PERFORMANCE_BENCHMARK.md`, not hidden."""
    import cudaq

    kernel = CIRCUIT_KERNELS[circuit]
    n_qubits = CIRCUIT_N_QUBITS[circuit]
    observables = [cudaq.spin.z(i) for i in range(n_qubits)]
    results = []
    for sample_input in inputs:
        res = cudaq.observe(kernel, observables, sample_input, weights_flat)
        results.append([r.expectation() for r in res])
    return results


def time_trials(fn, n_warmup: int = 3, n_trials: int = 10) -> list[float]:
    """Calls `fn()` `n_warmup` times (discarded), then `n_trials` times,
    returning the wall-clock seconds of each of the `n_trials` timed
    calls as a plain list -- the caller decides how to summarize it."""
    for _ in range(n_warmup):
        fn()
    times = []
    for _ in range(n_trials):
        t0 = time.perf_counter()
        fn()
        t1 = time.perf_counter()
        times.append(t1 - t0)
    return times


def peak_rss_kb() -> int:
    """Peak resident set size of THIS process so far, in KiB (Linux
    `ru_maxrss` is already in KiB; stdlib `resource` module, no extra
    dependency)."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


@dataclass
class GpuSample:
    utilization_pct: list[float] = field(default_factory=list)
    memory_used_mib: list[float] = field(default_factory=list)

    @property
    def peak_memory_mib(self) -> float | None:
        return max(self.memory_used_mib) if self.memory_used_mib else None

    @property
    def mean_utilization_pct(self) -> float | None:
        return sum(self.utilization_pct) / len(self.utilization_pct) if self.utilization_pct else None

    @property
    def peak_utilization_pct(self) -> float | None:
        return max(self.utilization_pct) if self.utilization_pct else None


class GpuSampler:
    """Polls `nvidia-smi --query-gpu=utilization.gpu,memory.used
    --format=csv,noheader,nounits` at `interval_s` while active. Used
    as a context manager around a timed block:

        sampler = GpuSampler()
        with sampler:
            do_gpu_work()
        print(sampler.sample.peak_memory_mib)

    Real `nvidia-smi` invocations, not a framework-reported number --
    the SAME measurement technique for every GPU backend this phase
    benchmarks, so CUDA-Q's `nvidia` target and PennyLane's
    `lightning.gpu` are compared on equal footing. If `nvidia-smi` is
    unavailable or a single poll fails, that poll is skipped (not
    fabricated) and sampling continues -- a fully empty `sample` means
    no successful poll landed during the block, reported as `None`/
    `null`, never a made-up number."""

    def __init__(self, interval_s: float = 0.05):
        self.interval_s = interval_s
        self.sample = GpuSample()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def _poll_loop(self) -> None:
        while not self._stop.is_set():
            try:
                out = subprocess.run(
                    ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used",
                     "--format=csv,noheader,nounits"],
                    capture_output=True, text=True, timeout=2,
                )
                if out.returncode == 0 and out.stdout.strip():
                    util_str, mem_str = out.stdout.strip().split(",")
                    self.sample.utilization_pct.append(float(util_str.strip()))
                    self.sample.memory_used_mib.append(float(mem_str.strip()))
            except Exception:
                pass  # a single failed poll is skipped, not fabricated
            self._stop.wait(self.interval_s)

    def __enter__(self) -> "GpuSampler":
        self._stop.clear()
        self._thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc_info) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)
