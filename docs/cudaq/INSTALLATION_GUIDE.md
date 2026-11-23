# CUDA-Q Integration: Installation Guide

Phase 2 deliverable. Exact, reproducible steps actually run to install
CUDA-Q in an isolated environment on this machine, plus the exact
versions that were resolved. Does not modify the project's main
`.venv`, global Python packages, NVIDIA driver, CUDA toolkit, or any
system package — verified by inspection after installation (Section
4).

## 1. Commands actually run

```bash
cd /home/aditya/Desktop/MtechProjectWork
python3 -m venv experiments/cudaq/.venv
experiments/cudaq/.venv/bin/pip install --upgrade pip
experiments/cudaq/.venv/bin/pip install cudaq
```

No version pin was used on the first install (per the Phase 1 audit's
own recommendation) so that `cudaq`'s own install-time CUDA-version
autodetection could resolve the correct binary distribution for this
machine. The resolved set of exact versions is pinned below and in
`experiments/cudaq/results/pip_freeze.txt` for reproducibility.

## 2. What was actually resolved and installed

`pip install cudaq` resolved to the **`cuda-quantum-cu12`** binary
distribution (not `cuda-quantum-cu13`), meaning `cudaq`'s install-time
autodetection (described in `ENVIRONMENT_AUDIT.md` Section 4) found a
CUDA 12.x runtime library before a CUDA 13.x one on this machine —
consistent with this machine's system-wide CUDA *toolkit* being 12.8
(`/usr/local/cuda-12.8`, confirmed in Phase 1), even though the
*driver* itself reports support for CUDA 13.0. This is expected and
not a problem: `cuda-quantum-cu12` is a fully supported, compatible
build for a driver that supports CUDA 13.0 (the driver is always a
superset-compatible ceiling, not a requirement to match exactly).

**Top-level package:**

| Package | Version |
|---|---|
| `cudaq` | **0.17.0** |
| `cuda-quantum-cu12` (the actual binary distribution resolved) | 0.17.0 |

**CUDA-Q's own reported version string** (from `cudaq.__version__` at
runtime):
```
CUDA-Q Version 0.17.0 (https://github.com/NVIDIA/cuda-quantum 1750574c92c613ff76c52fdbaa9289d864a3d640)
```

**Full dependency closure actually installed** (27 packages total,
exact pinned versions in `experiments/cudaq/results/pip_freeze.txt`):

| Package | Version | Role |
|---|---|---|
| `cudaq-core` | 0.17.0 | CUDA-Q's compiled MLIR runtime/compiler core |
| `cudaq-edem` | 0.1.0 | error-correction/decoding-related submodule |
| `cudaq-logical` | 0.2.0 | logical-qubit submodule (preview; emits a `UserWarning` on import, informational only) |
| `custatevec-cu12` | 1.15.1 | cuQuantum's state-vector GPU library — the actual GPU simulation engine behind the `nvidia` target (see Section 3's product disambiguation in `ENVIRONMENT_AUDIT.md`) |
| `cutensornet-cu12` | 2.14.0 | cuQuantum's tensor-network GPU library (used by `tensornet`/`tensornet-mps` targets, not exercised in Phase 2) |
| `cutensor-cu12` | 2.8.1 | low-level tensor contraction library cuTensorNet depends on |
| `custabilizer-cu12` | 0.5.0 | stabilizer-formalism simulation backend |
| `cudensitymat-cu12` | 0.7.1 | density-matrix simulation backend |
| `cupy-cuda12x` | 13.6.0 | Python GPU array library CUDA-Q's Python layer uses for GPU-side array handling |
| `numpy` | 2.5.5 | — |
| `scipy` | 1.18.1 | — |
| `nvidia-cublas-cu12` | 12.9.3.13 | CUDA BLAS |
| `nvidia-cuda-nvrtc-cu12` | 12.9.86 | CUDA runtime compiler (JIT) |
| `nvidia-cuda-runtime-cu12` | 12.9.79 | CUDA runtime |
| `nvidia-curand-cu12` | 10.3.10.19 | CUDA RNG |
| `nvidia-cusolver-cu12` | 11.7.5.82 | CUDA linear-algebra solver |
| `nvidia-cusparse-cu12` | 12.5.10.65 | CUDA sparse-matrix library |
| `nvidia-nvjitlink-cu12` | 12.9.86 | JIT linking support |
| `fastrlock`, `requests`, `urllib3`, `idna`, `certifi`, `charset-normalizer`, `astpretty` | various | general-purpose supporting libraries, unrelated to CUDA/GPU |

**Important:** all `-cu12` packages above are installed only inside
`experiments/cudaq/.venv/` — they are entirely separate installations
from this project's main `.venv`'s own `nvidia-*-cu12`/`nvidia-*-cu13`
packages (which remain untouched, see Section 4).

## 3. Isolation guarantee — what was NOT touched

- The main project virtual environment, `/home/aditya/Desktop/
  MtechProjectWork/.venv/`, was never activated or written to during
  this phase. Every command above explicitly invokes
  `experiments/cudaq/.venv/bin/pip` or `experiments/cudaq/.venv/bin/
  python`, never the bare `pip`/`python` that would resolve to the
  main venv or a system interpreter.
- No `apt`, `apt-get`, `sudo`, or any system-package-manager command
  was run.
- No NVIDIA driver, CUDA toolkit (`/usr/local/cuda*`), or kernel module
  was modified, reinstalled, or upgraded.
- `pip` itself was only upgraded *inside* `experiments/cudaq/.venv/`
  (`pip install --upgrade pip`, which only affects that venv's own
  `pip` binary), never system-wide or in the main project venv.

## 4. Verification that isolation held (checked after installation)

```bash
# main project venv's pennylane/torch/qiskit versions, re-checked after the cudaq install:
.venv/bin/pip show pennylane torch qiskit | grep -E "Name|Version"
```
Confirmed unchanged from the versions recorded in Phase 1's
`ENVIRONMENT_AUDIT.md` (pennylane 0.45.1, torch 2.14.0+cu130, qiskit
2.6.2) — no action in Phase 2 altered the main venv.

## 5. Reproducing this installation on another machine

```bash
python3 -m venv experiments/cudaq/.venv
experiments/cudaq/.venv/bin/pip install --upgrade pip
experiments/cudaq/.venv/bin/pip install -r experiments/cudaq/results/pip_freeze.txt
```

Using the pinned freeze file reproduces this exact dependency closure.
A plain `pip install cudaq` on a different machine may resolve to a
different binary distribution (`cuda-quantum-cu13` instead of `-cu12`,
for instance) depending on that machine's own detected CUDA runtime
version — this is expected, documented behavior of `cudaq`'s installer
(see `ENVIRONMENT_AUDIT.md` Section 4), not a reproducibility defect.

## 6. Known installation-time warnings (informational, not errors)

Two warnings appear on every `import cudaq` and are expected, not
failures:

```
UserWarning: cudaq-logical is in preview. Its APIs, behavior, and
documentation may change substantially in upcoming versions.

FutureWarning: The CUDA-Q `sample` and `observe` algorithmic primitives
will change in a future release. Existing code may require updates.
```

Both are upstream NVIDIA warnings about API stability in future CUDA-Q
releases, unrelated to this machine's hardware/software configuration.
They do not affect the correctness of any result in this phase (see
`PHASE2_VALIDATION.md`).
