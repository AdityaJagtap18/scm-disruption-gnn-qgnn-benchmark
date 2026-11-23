# CUDA-Q Integration: Phase 1 Environment and Compatibility Audit

Master prompt: "NVIDIA CUDA-Q Integration for Hybrid QGNN Research."
Phase 1 only (inspection; no installation performed). All findings
below come from actually running commands on this machine on
2026-11-23, not from any previously recorded configuration.

## 1. Actual hardware/software, as inspected now

**The machine itself has changed since the Phase 13-15 PennyLane-GPU/
CUDA-Q benchmarking work in this project.** The previously recorded
environment (Intel Core i5-1335U laptop CPU) does not match what is
actually installed now. Do not reuse any number from
`docs/results/PHASE_13_PENNYLANE_GPU_REPORT.md`,
`PHASE_14_CUDAQ_TECHNOLOGY_ASSESSMENT.md`, or
`PHASE_15_CROSS_BACKEND_COMPARATIVE_EVALUATION.md` as a like-for-like
comparison against anything measured in this new effort — they were
measured on different hardware entirely.

| Component | Previously recorded | Actually installed (inspected now) |
|---|---|---|
| CPU | Intel Core i5-1335U (laptop) | **Intel Core i7-14700K** (desktop, 20 cores / 28 threads) |
| RAM | 32 GB | 31 GiB (confirmed) |
| GPU | NVIDIA GeForce RTX 5060 Ti | NVIDIA GeForce RTX 5060 Ti (confirmed) |
| GPU VRAM | 16 GB | 16311 MiB (confirmed) |
| GPU compute capability | not recorded | **12.0 (Blackwell)** |
| NVIDIA driver | 610.88 | **580.167.08** |
| CUDA (driver-reported) | 13.3 | **13.0** |
| CUDA toolkit (`nvcc`) | not recorded | **12.8** (`/usr/local/cuda-12.8`) |
| OS | Ubuntu 24.04 LTS | Ubuntu 24.04.3 LTS (confirmed), kernel 7.0.0-43-generic |
| glibc | not recorded | 2.39 (Ubuntu 24.04 default) |
| Python | "inspect actual" | **3.12.3** (system and project `.venv` match) |
| Disk free (repo volume) | not recorded | 59 GB free of 199 GB |

**Note the driver/toolkit split, which matters for CUDA-Q's install-time
detection logic (see Section 4):** `nvidia-smi` reports driver 580.167.08
supporting up to CUDA 13.0 runtime; `nvcc` reports the CUDA *toolkit*
installed system-wide is 12.8. These are not required to match — the
driver's reported CUDA version is a ceiling, not the toolkit version a
given library was compiled against. CUDA-Q's own installer detects the
*runtime* CUDA version via `libnvrtc`/`libcudart`/NVML at install time
(Section 4), not `nvcc`.

## 2. Installed packages relevant to this effort (project `.venv`, inspected now)

| Package | Version |
|---|---|
| Python | 3.12.3 |
| torch | 2.14.0+**cu130** |
| pennylane | 0.45.1 |
| pennylane_lightning | 0.45.0 |
| pennylane_lightning_gpu | 0.45.0 |
| qiskit | 2.6.2 |
| qiskit-aer | 0.18.4 (CPU build — **not** `qiskit-aer-gpu`) |
| torch-geometric | 2.8.0.post1 |
| cuda-toolkit (pip meta-package) | 13.0.3.0 |
| cuda-bindings | 13.3.1 |
| nvidia-cublas / cufft / curand / cusolver / cusparse (cu12 + cu13 variants both present) | see `pip list` |
| cudaq | **not installed** |
| cuquantum-python / cupy | **not installed** |

**This is a materially different PyTorch/CUDA stack than was present
during Phase 13.** `torch.cuda.is_available()` now returns `True` and
correctly identifies the RTX 5060 Ti. This was verified directly:

```
torch 2.14.0+cu130
cuda available True
cuda version 13.0
NVIDIA GeForce RTX 5060 Ti
```

**`lightning.gpu` now constructs AND executes a real circuit
successfully** — verified directly with a 6-qubit RY+CNOT-chain circuit
on `default.qubit`, `lightning.qubit`, and `lightning.gpu`, all three
returning plausible (non-NaN) expectation values. This directly
contradicts Phase 13's finding that `lightning.gpu` was slow/had norm
errors — because Phase 13 ran on different, older hardware/drivers.
**This environment's `lightning.gpu` is now a legitimate, working
comparison point for Phase 5 benchmarking**, not a known-broken backend
to route around. (Single-call timing in this smoke test is not a
benchmark — compilation/JIT and GPU context initialization dominate the
first call; Phase 5 will separate these properly.)

`qiskit-aer` (the CPU-only package) is installed; `qiskit-aer-gpu` is
not. `AerSimulator().available_devices()` reports only `('CPU',)`.
Qiskit-Aer GPU support is **not currently available** and is out of
this audit's scope to install (the master prompt's own distinction in
Section 3 groups it as a separate product from CUDA-Q; it is not
needed for any phase of this master prompt and will not be installed
unless separately requested).

## 3. Product disambiguation (per the master prompt's explicit instruction)

These four products are frequently confused. They are **not**
interchangeable, and this audit treats them as four separate things
throughout:

| Product | What it is | Relationship to the others |
|---|---|---|
| **NVIDIA CUDA-Q** (`cudaq` on PyPI; formerly "CUDA Quantum", formerly packaged as `cuda-quantum`) | A standalone quantum-classical heterogeneous computing **platform and compiler toolchain** (MLIR-based), with its own Python bindings, its own kernel DSL (`@cudaq.kernel`), and its own simulator backends ("targets": `qpp-cpu`, `nvidia`, `nvidia-mgpu`, `density-matrix-cpu`, etc.). Not a PennyLane or Qiskit plugin. | Can itself use cuQuantum's cuStateVec/cuTensorNet libraries internally for its `nvidia` target's GPU simulation, but exposes its own programming model, not PennyLane's or Qiskit's. |
| **NVIDIA cuQuantum** | A **library** (cuStateVec for state-vector simulation, cuTensorNet for tensor-network simulation) — a set of GPU-accelerated primitives, not a user-facing quantum programming framework by itself. | Consumed *by* CUDA-Q's `nvidia` target, *by* PennyLane Lightning GPU (which wraps cuStateVec), and *by* `qiskit-aer-gpu` (which also wraps cuStateVec/cuTensorNet). It is the common GPU engine underneath several of the other three products, not a competing one. |
| **PennyLane Lightning GPU** (`pennylane-lightning-gpu`, package name `pennylane_lightning_gpu`) | A PennyLane **device plugin** that runs PennyLane circuits (defined with PennyLane's own API, as already used throughout this project) on a cuQuantum-backed GPU state-vector simulator. | This is the GPU backend already used in Phase 13 of this project's earlier benchmarking, and is **already installed and now functional** in this environment (Section 2). It is the natural "existing PennyLane GPU" comparison point for Phase 5/7, distinct from CUDA-Q. |
| **Qiskit Aer GPU** (`qiskit-aer-gpu`) | A Qiskit **backend plugin**, analogous role to Lightning GPU but for Qiskit circuits. | Not installed in this project and not needed for this master prompt (this project's quantum circuits are defined in PennyLane, not Qiskit; Qiskit is used in this project only for transpilation/costing, per the earlier Quantum Encoding extension — see `docs/results/QUANTUM_ENCODING_CIRCUIT_COSTING_REPORT.md`). Listed here only to satisfy the master prompt's explicit disambiguation requirement. |

**Consequently:** "CUDA-Q" in this master prompt means the standalone
`cudaq` Python package and its own kernel/target model — a circuit
written for CUDA-Q is written in CUDA-Q's own `@cudaq.kernel` DSL, not
as a PennyLane `QNode`. Phase 3's reimplementation of this project's
circuits will therefore be a genuine re-implementation in a different
programming model, not a drop-in device swap — this has direct
consequences for Phase 4 (numerical-equivalence validation must compare
two structurally different implementations of the same intended
circuit) and Phase 6 (CUDA-Q does not plug into a PyTorch `nn.Module`
the way a PennyLane `QNode` does via `qml.qnn.TorchLayer`).

## 4. CUDA-Q installability on this machine (metadata inspection only — no installation performed in this phase)

Inspected via `pip index versions cudaq` and by downloading (not
installing) the `cudaq` sdist from PyPI and reading its build logic
(`hatch_build.py`), without executing any install step:

- **The package is `cudaq`, not `cuda-quantum`.** `pip install
  cuda-quantum` is the **old, deprecated** package name and now raises
  an explicit error at install time directing the user to `pip install
  cudaq` instead — confirmed by actually attempting it (`pip download
  cuda-quantum` fails with `Exception: This package is deprecated.
  Please remove the cuda-quantum package and pip install cudaq
  instead.`). Phase 2 must use `cudaq`.
- Latest published version: **0.17.0** (also available: 0.16.0.post1,
  0.16.0, 0.15.1, ... back to 0.9.0).
- `requires-python = ">=3.11"` — Python 3.12.3 (this environment)
  satisfies this.
- Supports CUDA 12 **and** CUDA 13 (`Environment :: GPU :: NVIDIA CUDA
  :: 12` / `:: 13` classifiers), via separate binary wheels
  (`cuda-quantum-cu12` / `cuda-quantum-cu13`) resolved automatically at
  install time.
- **Install-time CUDA version autodetection logic** (read directly from
  `cudaq`'s own `hatch_build.py`, not assumed): at `pip install cudaq`
  time, a build hook tries, in order, to detect the installed CUDA
  version via (1) `libnvrtc.so.{13,12,11.2,11.1,11.0}`'s
  `nvrtcVersion()`, (2) `libcudart.so.{13,12,11.0}`'s
  `cudaRuntimeGetVersion()`, (3) NVIDIA Management Library
  (`pynvml.nvmlSystemGetCudaDriverVersion`). Whichever succeeds first
  determines whether the `cuda-quantum-cu12` or `cuda-quantum-cu13`
  binary distribution is pulled in as the real dependency. A detected
  version `< 12000` raises `"Your CUDA version is too old"`; `>= 14000`
  raises `"too new"`.
  - Given this environment's driver-reported CUDA 13.0 and the already-
    installed `nvidia-cuda-nvrtc-cu12`/`nvidia-cuda-runtime-cu12`
    packages (cu12 variant) **and** `nvidia-cuda-nvrtc`/`nvidia-cuda-
    runtime` (cu13 "non-suffixed" variant, both present per Section 2),
    the exact library `cudaq`'s installer finds first at runtime in
    this `.venv` cannot be stated with certainty from metadata alone —
    this must be observed directly during Phase 2's actual install and
    recorded exactly, not predicted here.
  - **If a CUDA-Q install in the isolated Phase 2 environment resolves
    to `cuda-quantum-cu12` or `cuda-quantum-cu13`, both are compatible
    builds for this machine's driver (580.167.08, supports up to CUDA
    13.0)** — not a blocker either way.
- **GPU architecture (Blackwell, compute capability 12.0) support
  cannot be confirmed from package metadata.** CUDA-Q's `nvidia` target
  binary is compiled for a range of compute capabilities baked into the
  wheel; whether Blackwell (sm_120) is included in `cudaq` 0.17.0's
  compiled target list is not stated anywhere in the sdist's metadata
  and can only be confirmed by actually running a circuit on the
  `nvidia` target after installation (Phase 2's verification step).
  This is flagged here as the single largest open compatibility
  question for Phase 2, not assumed to be fine. CUDA 13 (which this
  machine's driver supports) added full production support for
  Blackwell, which is a positive signal but not a substitute for an
  actual runtime check.
- Optional extras (`chemistry`, `visualization`) pin `scipy==1.10.1`
  and `openfermionpyscf==0.5` for `python_version < '3.14'` — **not
  needed for this master prompt** (no chemistry workloads); the plain
  `pip install cudaq` (no extras) is the correct install target for
  Phase 2.

## 5. Recommended installation method for Phase 2

```bash
python3 -m venv experiments/cudaq/.venv-cudaq
experiments/cudaq/.venv-cudaq/bin/pip install --upgrade pip
experiments/cudaq/.venv-cudaq/bin/pip install cudaq
```

Rationale:
- A **separate venv**, not a conda environment (no conda/mamba is
  installed on this machine — checked directly, none found — and
  installing one is unnecessary extra surface area when `python3 -m
  venv` already works for every other dependency in this project).
- A **plain `pip install cudaq`** (no version pin on the first install)
  lets the installer's own CUDA-version autodetection pick the correct
  `cu12`/`cu13` binary automatically; the exact resolved version will
  be pinned afterward in `experiments/cudaq/requirements.txt` for
  reproducibility (Phase 2 deliverable), once Phase 2 confirms it works.
- This venv is fully isolated from the project's main `.venv` — it will
  not touch, upgrade, or conflict with the existing
  `pennylane`/`torch`/`qiskit` versions already pinned and relied upon
  by every prior phase of this research.

## 6. Known limitations and open risks going into Phase 2

1. **Blackwell (compute capability 12.0) GPU-target support in
   `cudaq`'s `nvidia` simulator backend is unverified** — the single
   most important thing Phase 2's verification step must check before
   any benchmarking is trusted. If the `nvidia` target fails to
   initialize or produces an error referencing an unsupported compute
   capability, this must be reported as a genuine blocker (per the
   master prompt's own Rule: "if a critical compatibility issue
   appears, stop and report it"), not worked around silently.
2. **This machine is not the one used for Phases 13-15.** Any
   comparison this new effort makes against Phase 13-15's own recorded
   numbers must say so explicitly and never be presented as a
   same-hardware trend line.
3. **`lightning.gpu` is now functional** (Section 2), reversing Phase
   13's finding that it was unusable/slow on this project's prior
   hardware. Phase 5's PennyLane-GPU comparison point will therefore be
   a real, working benchmark this time, not a documented failure.
4. **Qiskit-Aer GPU is not installed and is out of scope.** No action
   needed unless explicitly requested later.
5. **No conda/mamba on this machine** — Phase 2's isolated environment
   will be a plain Python venv, which is sufficient and consistent with
   how the rest of this project already manages dependencies (a single
   `.venv` at the repo root, no conda anywhere in this project's
   history).
6. **No driver, CUDA toolkit, or system package was upgraded during
   this audit** — every command run in Phase 1 was read-only inspection
   (`nvidia-smi`, `nvcc --version`, `pip index versions`, `pip
   download --no-deps`, `lsb_release`, a few in-process PennyLane
   circuit executions using already-installed packages). No system-
   level or project-`.venv`-level state was changed.

## 7. Phase 1 completion statement

Phase 1 (environment and compatibility audit) is complete. No files
outside `docs/cudaq/` and the new, empty
`experiments/cudaq/results/` directory were created or modified; no
packages were installed; no drivers or system software were changed.
This document is the sole Phase 1 deliverable, per the master prompt's
own required structure. Proceeding to Phase 2 (isolated CUDA-Q
installation) requires explicit approval, per this project's standing
phase-gate protocol — not assumed from this audit alone.
