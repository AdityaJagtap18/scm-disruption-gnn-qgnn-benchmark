# CUDA-Q Integration: Phase 2 Validation Report

Isolated CUDA-Q installation (`docs/cudaq/INSTALLATION_GUIDE.md`),
import verification, target inspection, and a minimal Bell-state
circuit executed on both CPU and GPU targets. All results below are
from actually running `experiments/cudaq/environment_check.py` and
`experiments/cudaq/basic_circuit.py` with
`experiments/cudaq/.venv/bin/python` on 2026-11-23; raw JSON output is
saved in `experiments/cudaq/results/`.

## 1. Installation status

**SUCCESS.** `cudaq` 0.17.0 installed into an isolated venv at
`experiments/cudaq/.venv/`, resolving to the `cuda-quantum-cu12` binary
distribution. See `INSTALLATION_GUIDE.md` for the full dependency
closure and isolation verification.

## 2. Import verification

**SUCCESS.** `import cudaq` succeeds. Reported version string:
```
CUDA-Q Version 0.17.0 (https://github.com/NVIDIA/cuda-quantum 1750574c92c613ff76c52fdbaa9289d864a3d640)
```
Two expected, non-fatal warnings are emitted on import (API-preview
and future-primitive-change notices from NVIDIA itself) — documented
in `INSTALLATION_GUIDE.md` Section 6, not errors.

## 3. Available targets

**32 targets reported** by `cudaq.get_targets()`:

```
anyon, braket, compiler-bench-ftqc-clifford-t, custabilizer,
density-matrix-cpu, dynamics, fermioniq, horizon, infleqtion, ionq,
iqm, nvidia, nvidia-fp64, nvidia-mgpu, nvidia-mqpu, nvidia-mqpu-fp64,
nvidia-mqpu-mps, oqc, orca, orca-photonics, pasqal, qbraid, qpp-cpu,
quake_fake, quantinuum, quantum_machines, quera, scaleway, stim,
tensornet, tensornet-mps, tii
```

Most of these are either hardware-provider stubs (`ionq`, `iqm`,
`quantinuum`, `pasqal`, `oqc`, `anyon`, etc. — require a cloud API key
and real QPU access, not evaluated here, out of scope for this master
prompt) or specialized simulators (`stim` for Clifford circuits,
`tensornet*` for tensor-network simulation, `nvidia-mgpu`/`nvidia-mqpu*`
for multi-GPU setups this single-GPU machine does not have). The two
relevant to this master prompt's CPU-vs-GPU comparison are:

- **`qpp-cpu`** — CPU state-vector simulator (the CUDA-Q analogue of
  PennyLane's `default.qubit`/`lightning.qubit`).
- **`nvidia`** — single-GPU state-vector simulator, backed by cuQuantum's
  `custatevec-cu12` library (the CUDA-Q analogue of PennyLane's
  `lightning.gpu`).

## 4. GPU target detection and initialization

**SUCCESS.** `cudaq.set_target("nvidia")` completes without error, and
`cudaq.get_target().name` confirms `"nvidia"` is the active target
immediately afterward. This alone does not prove GPU *execution*
(Section 5-6 do), but confirms the `nvidia` target is registered,
resolvable, and does not fail outright on this Blackwell (compute
capability 12.0) GPU — the single open question flagged in Phase 1's
`ENVIRONMENT_AUDIT.md` Section 4/6 is resolved: **Blackwell is
supported by this CUDA-Q build's `nvidia` target on this machine.**

## 5. CPU circuit execution (Bell state, `qpp-cpu`)

**SUCCESS.** Circuit: `H(q0)` then `CNOT(q0, q1)`, 10,000 shots.

| Outcome | Count | Probability | Expected |
|---|---:|---:|---:|
| `00` | 5033 | 0.5033 | ~0.5 |
| `11` | 4967 | 0.4967 | ~0.5 |
| `01` | 0 | 0.0 | ~0.0 |
| `10` | 0 | 0.0 | ~0.0 |

Bell-state verification check (`|p - 0.5| < 0.03` for `00`/`11`, `p <
0.03` for `01`/`10`): **PASSED.** Matches the theoretically expected
`(|00> + |11>)/sqrt(2)` state within shot-noise tolerance (expected
std at p=0.5, n=10000 is ~0.005; observed deviation 0.0033-0.0045 is
consistent with ordinary sampling noise).

## 6. GPU circuit execution (Bell state, `nvidia`)

**SUCCESS.** Same circuit object, same shot count, run immediately
after the CPU run with no code changes other than the target name.

| Outcome | Count | Probability | Expected |
|---|---:|---:|---:|
| `00` | 5045 | 0.5045 | ~0.5 |
| `11` | 4955 | 0.4955 | ~0.5 |
| `01` | 0 | 0.0 | ~0.0 |
| `10` | 0 | 0.0 | ~0.0 |

Bell-state verification check: **PASSED.** Matches the CPU run within
expected shot-to-shot sampling variation (both runs are independent
10,000-shot samplings of the identical, exact theoretical
distribution — the ~0.1 percentage-point difference between the two
runs' `00` probabilities is ordinary statistical noise, not a
numerical discrepancy between CPU and GPU execution).

### Independent sanity check that this is genuine GPU execution, not a silent CPU fallback

Because a target successfully "setting" does not by itself prove the
circuit ran on the GPU rather than silently falling back to CPU
internally, an additional, separate check was run (not one of the
required deliverable scripts, kept here for transparency): a 26-qubit
GHZ-state circuit was executed on the `nvidia` target while sampling
`nvidia-smi` GPU memory usage every 0.5s from a separate process.
Baseline GPU memory usage (desktop compositor, browser, etc.) was
~580-590 MiB; it rose to ~757 MiB at the moment CUDA-Q's GPU context
and cuStateVec state vector were allocated, then returned toward
baseline once the (very fast, sub-second) circuit finished. This is
real GPU memory allocation tied to this process's execution, not a
label without substance. `cupy` (installed as part of `cudaq`'s own
GPU dependency closure) was also separately confirmed to see exactly 1
CUDA device from inside this venv (`cupy.cuda.runtime.getDeviceCount()
== 1`), consistent with the single RTX 5060 Ti this machine has.

## 7. Compatibility errors encountered

**None, for the required Phase 2 scope.** No GPU target failure,
no Blackwell-incompatibility error, no CUDA-version mismatch error was
encountered at any step. (One unrelated, inconsequential issue was hit
and immediately corrected during ad-hoc exploration, not in any
deliverable script: an inline `@cudaq.kernel` defined via `python -c`
raised `RuntimeError: could not retrieve source for function` — CUDA-Q
kernels require `inspect`-recoverable source, i.e. a real `.py` file,
which both deliverable scripts already are. Not a compatibility
problem, a kernel-authoring requirement, documented here for
completeness since the master prompt asks to capture and report every
error encountered, not only the ones that mattered.)

## 8. Summary table

| Check | Result |
|---|---|
| `cudaq` installed in isolated venv | PASS |
| Main project `.venv` left untouched | PASS (verified by re-checking versions after install) |
| `import cudaq` | PASS |
| `cudaq.__version__` | `CUDA-Q Version 0.17.0` |
| Targets listed | PASS (32 targets) |
| `qpp-cpu` target set | PASS |
| `nvidia` (GPU) target set | **PASS** |
| CPU Bell-state execution | PASS, verified against theoretical distribution |
| GPU Bell-state execution | **PASS**, verified against theoretical distribution |
| Blackwell (cc 12.0) compatibility with `nvidia` target | **CONFIRMED WORKING** |
| GPU memory actually allocated during execution (independent sanity check) | CONFIRMED (580 MiB -> 757 MiB during execution) |

## 9. Phase 2 completion statement

Phase 2 is complete. CUDA-Q installs cleanly in isolation, imports
successfully, and — critically — its `nvidia` GPU target both
initializes and correctly executes a circuit on this machine's RTX
5060 Ti (Blackwell), which was the single largest open risk flagged
at the end of Phase 1. No compatibility blocker was found. Proceeding
to Phase 3 (reimplementing this project's actual angle/amplitude/
controlled-amplitude circuits in CUDA-Q's kernel DSL) requires explicit
approval, per this project's standing phase-gate protocol.
