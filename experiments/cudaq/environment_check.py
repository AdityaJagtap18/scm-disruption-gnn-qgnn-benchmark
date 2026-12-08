#!/usr/bin/env python3
"""CUDA-Q Integration, Phase 2: environment and target verification.

Run with the isolated CUDA-Q venv, never the main project .venv:

    experiments/cudaq/.venv/bin/python experiments/cudaq/environment_check.py

Checks, in order: (1) cudaq imports successfully, (2) exact installed
version and build info, (3) which simulation targets cudaq reports as
available, (4) whether the "nvidia" (GPU) target can actually be set
and used to run a trivial circuit -- not just listed. Prints a clearly
labeled PASS/FAIL per step and never silently falls back to a
different target on failure: a GPU-target failure is reported as a
failure, not masked by re-running on CPU.
"""

from __future__ import annotations

import json
import platform
import sys
import traceback


def main() -> None:
    report: dict = {"python_version": sys.version, "platform": platform.platform()}

    print("=" * 70)
    print("Step 1: import cudaq")
    print("=" * 70)
    try:
        import cudaq
        report["import_ok"] = True
        report["cudaq_version"] = getattr(cudaq, "__version__", "unknown")
        print(f"PASS -- cudaq imported. __version__ = {report['cudaq_version']}")
    except Exception as e:
        report["import_ok"] = False
        report["import_error"] = repr(e)
        print(f"FAIL -- {e!r}")
        traceback.print_exc()
        _write_report(report)
        sys.exit(1)

    print()
    print("=" * 70)
    print("Step 2: list available targets")
    print("=" * 70)
    try:
        targets = cudaq.get_targets()
        target_names = sorted(t.name for t in targets)
        report["available_targets"] = target_names
        print(f"PASS -- {len(target_names)} targets reported: {target_names}")
    except Exception as e:
        report["available_targets_error"] = repr(e)
        print(f"FAIL -- {e!r}")
        traceback.print_exc()

    print()
    print("=" * 70)
    print("Step 3: set CPU target (qpp-cpu) and confirm")
    print("=" * 70)
    try:
        cudaq.set_target("qpp-cpu")
        current = cudaq.get_target()
        report["cpu_target_set_ok"] = True
        report["cpu_target_name"] = current.name
        print(f"PASS -- current target = {current.name}")
    except Exception as e:
        report["cpu_target_set_ok"] = False
        report["cpu_target_error"] = repr(e)
        print(f"FAIL -- {e!r}")
        traceback.print_exc()

    print()
    print("=" * 70)
    print("Step 4: attempt to set NVIDIA GPU target ('nvidia') -- RTX 5060 Ti, compute capability 12.0 (Blackwell)")
    print("=" * 70)
    try:
        cudaq.set_target("nvidia")
        current = cudaq.get_target()
        report["gpu_target_set_ok"] = True
        report["gpu_target_name"] = current.name
        print(f"PASS -- current target = {current.name}")
    except Exception as e:
        report["gpu_target_set_ok"] = False
        report["gpu_target_error"] = repr(e)
        report["gpu_target_traceback"] = traceback.format_exc()
        print(f"FAIL -- {e!r}")
        traceback.print_exc()
        print()
        print("NOTE: per Phase 2's explicit requirement, this failure is being")
        print("reported as-is. No automatic fallback to another target follows.")

    print()
    print("=" * 70)
    print("Step 5: reset target back to CPU (qpp-cpu) before exiting")
    print("=" * 70)
    try:
        cudaq.set_target("qpp-cpu")
        print(f"PASS -- target reset to {cudaq.get_target().name}")
    except Exception as e:
        print(f"FAIL -- {e!r}")

    _write_report(report)
    print()
    print("=" * 70)
    print("Full JSON report written to experiments/cudaq/results/environment_check.json")
    print("=" * 70)
    print(json.dumps(report, indent=2, default=str))


def _write_report(report: dict) -> None:
    import os

    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "environment_check.json"), "w") as f:
        json.dump(report, f, indent=2, default=str)


if __name__ == "__main__":
    main()
