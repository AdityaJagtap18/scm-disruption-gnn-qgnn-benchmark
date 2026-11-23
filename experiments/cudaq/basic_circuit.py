#!/usr/bin/env python3
"""CUDA-Q Integration, Phase 2: minimal deterministic circuit (Bell state).

Run with the isolated CUDA-Q venv:

    experiments/cudaq/.venv/bin/python experiments/cudaq/basic_circuit.py

Circuit: H(q0), CNOT(q0, q1) -- the canonical Bell state
(|00> + |11>) / sqrt(2). Expected measurement probabilities: 00 ~ 0.5,
11 ~ 0.5, 01 ~ 0.0, 10 ~ 0.0 (within sampling noise for a finite shot
count; exact for the deterministic statevector amplitudes themselves).

Executes first on the CPU target ('qpp-cpu'), unconditionally. Then
attempts the SAME kernel object on the GPU target ('nvidia'). If GPU
execution fails, the failure is captured and reported in full -- this
script does not fall back to CPU and present that as a GPU result.
"""

from __future__ import annotations

import json
import os
import traceback

import cudaq

SHOTS = 10000
TOLERANCE = 0.03  # loose; shot noise at 10000 shots on a p=0.5 Bernoulli has std ~0.005


@cudaq.kernel
def bell_state():
    qubits = cudaq.qvector(2)
    h(qubits[0])
    x.ctrl(qubits[0], qubits[1])
    mz(qubits)


def run_on_target(target_name: str) -> dict:
    result_entry: dict = {"target": target_name}
    try:
        cudaq.set_target(target_name)
        actual = cudaq.get_target()
        result_entry["target_confirmed"] = actual.name

        result = cudaq.sample(bell_state, shots_count=SHOTS)
        counts = {bitstring: result.count(bitstring) for bitstring in result}
        probs = {k: v / SHOTS for k, v in counts.items()}
        result_entry["counts"] = counts
        result_entry["probabilities"] = probs

        p00 = probs.get("00", 0.0)
        p11 = probs.get("11", 0.0)
        p01 = probs.get("01", 0.0)
        p10 = probs.get("10", 0.0)
        bell_ok = (
            abs(p00 - 0.5) < TOLERANCE
            and abs(p11 - 0.5) < TOLERANCE
            and p01 < TOLERANCE
            and p10 < TOLERANCE
        )
        result_entry["bell_state_verified"] = bool(bell_ok)
        result_entry["status"] = "PASS" if bell_ok else "FAIL (probabilities outside tolerance)"
        print(f"[{target_name}] counts={counts} probs={probs} "
              f"verified={bell_ok}")
    except Exception as e:
        result_entry["status"] = "ERROR"
        result_entry["error"] = repr(e)
        result_entry["traceback"] = traceback.format_exc()
        print(f"[{target_name}] ERROR: {e!r}")
        traceback.print_exc()
    return result_entry


def main() -> None:
    report = {"shots": SHOTS, "tolerance": TOLERANCE, "runs": []}

    print("=" * 70)
    print("Running Bell-state circuit on CPU target: qpp-cpu")
    print("=" * 70)
    report["runs"].append(run_on_target("qpp-cpu"))

    print()
    print("=" * 70)
    print("Attempting Bell-state circuit on GPU target: nvidia (RTX 5060 Ti, Blackwell, cc 12.0)")
    print("=" * 70)
    gpu_result = run_on_target("nvidia")
    report["runs"].append(gpu_result)

    # Always leave the process on the CPU target when finished.
    try:
        cudaq.set_target("qpp-cpu")
    except Exception:
        pass

    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "basic_circuit_result.json")
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2, default=str)

    print()
    print("=" * 70)
    print(f"Full JSON report written to {out_path}")
    print("=" * 70)
    print(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
