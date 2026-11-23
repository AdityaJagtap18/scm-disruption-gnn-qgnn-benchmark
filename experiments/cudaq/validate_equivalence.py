#!/usr/bin/env python3
"""CUDA-Q Integration, Phase 3: numerical equivalence validation.

Run with the ISOLATED CUDA-Q venv (needs `cudaq`):

    experiments/cudaq/.venv/bin/python experiments/cudaq/validate_equivalence.py

For each of the three circuits (angle, native amplitude, controlled
6-qubit amplitude), generates a fixed set of deterministic random test
cases (seeded `numpy.random.default_rng`), computes PennyLane's exact
(shot-free, `default.qubit`+`backprop`) PauliZ expectation values via
`pennylane_reference.py` -- invoked as a SEPARATE subprocess using the
MAIN project `.venv`'s Python, since `torch`/`pennylane` are not (and
must not be) installed in this isolated CUDA-Q venv -- then computes
CUDA-Q's own exact expectation values (`cudaq.observe`, no
`shots_count`, i.e. exact statevector simulation, not shot sampling)
on BOTH the `qpp-cpu` and `nvidia` targets, using the identical inputs
and weights.

Reports absolute and relative differences (max and mean, per circuit,
per target) against a documented tolerance, and writes the full
per-case results to `experiments/cudaq/results/numerical_validation.json`.

Per the master prompt's explicit instruction: this script does NOT
claim equivalence if the circuits are structurally different (the
amplitude circuits use a different state-preparation ALGORITHM than
PennyLane's own Mottonen decomposition -- see `amplitude_encoding.py`'s
docstring) -- it validates that the two implementations produce
numerically equivalent OBSERVABLE OUTPUTS for the same specified
circuit (angles/weights in, PauliZ expectation values out), which is
the correct and sufficient equivalence criterion for two different
valid implementations of the same specified computation."""

from __future__ import annotations

import json
import os
import subprocess
import sys

import numpy as np

import cudaq

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
MAIN_VENV_PYTHON = os.path.join(REPO_ROOT, ".venv", "bin", "python")
RESULTS_DIR = os.path.join(SCRIPT_DIR, "results")

sys.path.insert(0, SCRIPT_DIR)
import angle_encoding as ang  # noqa: E402
import amplitude_encoding as amp  # noqa: E402
import controlled_amplitude as camp  # noqa: E402

N_CASES = 20
ABS_TOLERANCE = 1e-6  # exact statevector simulation on both sides; any
# larger deviation would indicate a genuine implementation/convention
# mismatch, not float32-vs-float64 rounding (which is << 1e-6 at this
# circuit scale, confirmed empirically below, not assumed).


def generate_cases(circuit: str, n_cases: int, seed: int = 1234) -> list[dict]:
    rng = np.random.default_rng(seed)
    cases = []
    for _ in range(n_cases):
        if circuit == "angle":
            n_qubits = ang.N_QUBITS
            input_vec = rng.uniform(-np.pi, np.pi, size=n_qubits)
        else:
            n_qubits = 6
            raw = rng.normal(size=6)
            input_vec = raw / np.linalg.norm(raw)  # L2-normalized, pre-padding
        n_layers = 2
        weights = rng.uniform(-np.pi, np.pi, size=(n_layers, ang.N_QUBITS if circuit == "angle" else (3 if circuit == "amplitude" else 6), 3))
        cases.append({"input": input_vec.tolist(), "weights_flat": weights.reshape(-1).tolist()})
    return cases


def run_pennylane_reference(circuit: str, cases: list[dict]) -> list[dict]:
    cases_path = os.path.join(RESULTS_DIR, f"_tmp_cases_{circuit}.json")
    out_path = os.path.join(RESULTS_DIR, f"_tmp_pennylane_{circuit}.json")
    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(cases_path, "w") as f:
        json.dump(cases, f)

    cmd = [
        MAIN_VENV_PYTHON, os.path.join(SCRIPT_DIR, "pennylane_reference.py"),
        "--circuit", circuit, "--cases-file", cases_path, "--out-file", out_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"pennylane_reference.py failed for circuit={circuit!r}:\n"
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    with open(out_path) as f:
        return json.load(f)


def run_cudaq_expvals(circuit: str, cases: list[dict], target: str) -> list[list[float]]:
    cudaq.set_target(target)
    outputs = []
    for case in cases:
        weights_flat = case["weights_flat"]
        if circuit == "angle":
            angles = case["input"]
            outputs.append(ang.run_expectation_values(angles, weights_flat))
        elif circuit == "amplitude":
            normalized = np.asarray(case["input"], dtype=complex)
            padded = amp.pad_to_amplitude_vector(normalized, amp.N_AMPLITUDES)
            corrected = amp.bit_reverse_amplitude_vector(padded, amp.N_QUBITS)
            outputs.append(amp.run_expectation_values(corrected, weights_flat))
        else:  # controlled_amplitude
            normalized = np.asarray(case["input"], dtype=complex)
            padded = amp.pad_to_amplitude_vector(normalized, camp.N_AMPLITUDES)
            corrected = amp.bit_reverse_amplitude_vector(padded, camp.N_QUBITS)
            outputs.append(camp.run_expectation_values(corrected, weights_flat))
    return outputs


def compare(pennylane_results: list[dict], cudaq_results: list[list[float]]) -> dict:
    abs_diffs = []
    rel_diffs = []
    for pl, cq in zip(pennylane_results, cudaq_results):
        pl_vals = np.asarray(pl["expvals"], dtype=np.float64)
        cq_vals = np.asarray(cq, dtype=np.float64)
        diff = np.abs(pl_vals - cq_vals)
        abs_diffs.extend(diff.tolist())
        denom = np.maximum(np.abs(pl_vals), 1e-12)
        rel_diffs.extend((diff / denom).tolist())
    abs_diffs = np.asarray(abs_diffs)
    rel_diffs = np.asarray(rel_diffs)
    return {
        "max_absolute_difference": float(abs_diffs.max()),
        "mean_absolute_difference": float(abs_diffs.mean()),
        "max_relative_difference": float(rel_diffs.max()),
        "mean_relative_difference": float(rel_diffs.mean()),
        "n_values_compared": int(abs_diffs.size),
        "within_tolerance": bool(abs_diffs.max() < ABS_TOLERANCE),
    }


def main() -> None:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    full_report = {"abs_tolerance": ABS_TOLERANCE, "n_cases_per_circuit": N_CASES, "circuits": {}}

    for circuit in ["angle", "amplitude", "controlled_amplitude"]:
        print("=" * 70)
        print(f"Circuit: {circuit}")
        print("=" * 70)
        cases = generate_cases(circuit, N_CASES)

        print(f"[{circuit}] running PennyLane reference ({N_CASES} cases, main .venv subprocess)...")
        pennylane_results = run_pennylane_reference(circuit, cases)

        circuit_report = {"targets": {}}
        for target in ["qpp-cpu", "nvidia"]:
            print(f"[{circuit}] running CUDA-Q target={target} ({N_CASES} cases)...")
            try:
                cudaq_results = run_cudaq_expvals(circuit, cases, target)
                comparison = compare(pennylane_results, cudaq_results)
                circuit_report["targets"][target] = {
                    "status": "PASS" if comparison["within_tolerance"] else "FAIL",
                    **comparison,
                    "pennylane_expvals": [r["expvals"] for r in pennylane_results],
                    "cudaq_expvals": [list(v) for v in cudaq_results],
                }
                print(f"[{circuit}] target={target}: max_abs_diff={comparison['max_absolute_difference']:.3e} "
                      f"mean_abs_diff={comparison['mean_absolute_difference']:.3e} "
                      f"status={circuit_report['targets'][target]['status']}")
            except Exception as e:
                circuit_report["targets"][target] = {"status": "ERROR", "error": repr(e)}
                print(f"[{circuit}] target={target}: ERROR -- {e!r}")

        full_report["circuits"][circuit] = circuit_report
        print()

    # Reset to CPU before exiting.
    try:
        cudaq.set_target("qpp-cpu")
    except Exception:
        pass

    out_path = os.path.join(RESULTS_DIR, "numerical_validation.json")
    with open(out_path, "w") as f:
        json.dump(full_report, f, indent=2)

    # Clean up temp files.
    for circuit in ["angle", "amplitude", "controlled_amplitude"]:
        for prefix in ["_tmp_cases_", "_tmp_pennylane_"]:
            p = os.path.join(RESULTS_DIR, f"{prefix}{circuit}.json")
            if os.path.exists(p):
                os.remove(p)

    print("=" * 70)
    print(f"Full report written to {out_path}")
    print("=" * 70)
    for circuit, data in full_report["circuits"].items():
        for target, result in data["targets"].items():
            status = result.get("status")
            print(f"{circuit:22s} {target:10s} {status}")


if __name__ == "__main__":
    main()
