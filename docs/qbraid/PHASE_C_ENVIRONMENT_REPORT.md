# Phase C: Isolated Environment and Installation

Master prompt: "qBraid Integration & Feasibility Evaluation for Hybrid
QGNN." Phase C only. **No qBraid account was created, no API key was
generated or configured, no quantum job was submitted, and no cost was
incurred.** The only network activity performed was a standard
`pip install` from PyPI (equivalent in kind to any other Python package
install this project already does) — no call was made to any qBraid or
quantum-vendor API.

---

## 1. What was created

```
experiments/qbraid/
├── .venv/                          (gitignored, like experiments/cudaq/.venv)
├── requirements.txt                (pip freeze of this venv — 41 packages)
├── environment_report.py
├── README.md
└── results/
    └── environment_report.json
```

`circuit_compatibility.py` (Phase D), `benchmark.py` (Phase E), and
`gradient_feasibility.py` (Phase F) — listed in the master prompt's
suggested end-state structure — are **not created yet**, per the
phase-gate instruction to work strictly phase by phase.

**Nothing outside `experiments/qbraid/` and `docs/qbraid/` was touched.**
The main project `.venv` and its `requirements.txt`/`pyproject.toml`
were not modified, upgraded, or downgraded (confirmed by `git status` —
no diff on either file).

---

## 2. Installation

```bash
python3 -m venv experiments/qbraid/.venv
experiments/qbraid/.venv/bin/pip install --upgrade pip
experiments/qbraid/.venv/bin/pip install 'qbraid[qiskit]'
```

`qbraid[qiskit]`, not the bare `qbraid` package, was installed — Phase
D will build this project's angle/amplitude circuits as Qiskit
`QuantumCircuit` objects (mirroring the pattern this repo's own
`src/scm_dataset/modeling/quantum_encoding/transpilation.py` already
uses), so Qiskit support is needed; PennyLane itself is deliberately
**not** installed in this venv (qBraid's separate `pennylane` extra is
a transpile-conversion target, not an execution/differentiation path —
`docs/qbraid/PHASE_B_QBRAID_CAPABILITY_AUDIT.md` Section C — so
installing it here would add isolation risk for no benefit).

Resolved versions (full list in
[`experiments/qbraid/requirements.txt`](../../experiments/qbraid/requirements.txt)):

| Package | Version |
|---|---|
| `qbraid` | **0.13.0** (matches the live PyPI metadata read in Phase B exactly) |
| `qbraid-core` | 0.6.56 |
| `qiskit` | 2.6.2 |
| `qiskit-ibm-runtime` | 0.49.1 |
| `numpy` | 2.5.5 |
| `rustworkx` | 0.18.1 |
| `openqasm3` | 1.0.2 |
| `pyqasm` | 1.4.0 |

**Confirmed absent from this venv** (no `torch`, `pennylane`, `jax`,
`tensorflow`, or `cudaq`) — verified directly by
`environment_report.py`, not assumed: this isolated environment has no
path to PyTorch at all, consistent with Phase B's finding that the
`qbraid` package itself declares no such dependency anywhere.

---

## 3. Hardware/software re-audit (2026-11-23, independently re-run, not copied from Phase A/B or the CUDA-Q investigation)

| Component | Value |
|---|---|
| CPU | Intel(R) Core(TM) i7-14700K, 20 cores / 28 threads |
| RAM | 32,620,732 KiB total (≈31.1 GiB) |
| GPU | NVIDIA GeForce RTX 5060 Ti, 16,311 MiB VRAM, compute capability 12.0 |
| NVIDIA driver | 580.167.08 |
| CUDA toolkit (`nvcc`) | 12.8 (release V12.8.93) |
| OS | Ubuntu 24.04.3 LTS, kernel 7.0.0-43-generic |
| Python (both main venv and this isolated venv) | 3.12.3 |
| Disk free (repo volume) | 54 GB of 199 GB |

**Unchanged from the CUDA-Q investigation's own re-audit on the same
day** (`docs/cudaq/ENVIRONMENT_AUDIT.md`) — independently re-measured
here, not assumed to still hold. This confirms the hardware baseline is
stable across both investigations.

**This GPU (RTX 5060 Ti) is irrelevant to any qBraid GPU benchmark.**
Per Phase B, `qbraid:qbraid:sim:gpu-sv`/`gpu-tn` execute remotely on
qBraid's own NVIDIA GH200 cluster — nothing installed or measured in
this phase runs a quantum circuit on this machine's GPU, and nothing in
Phase E should ever attribute a qBraid GPU-simulator timing to this
hardware.

---

## 4. Findings that confirm, and one that corrects, Phase B's desk research

[`environment_report.py`](../../experiments/qbraid/environment_report.py)'s output
([`results/environment_report.json`](../../experiments/qbraid/results/environment_report.json))
was produced with **zero network calls** — `QbraidProvider()` was only
*constructed* (object instantiation), never asked to list devices or
run anything.

**Confirmed:**
- `qbraid.__version__ == "0.13.0"`, matching the PyPI metadata Phase B
  already read.
- `qbraid.runtime`'s 70+ public members are exactly the provider/device/job
  classes Phase B's docs reading predicted (`QbraidProvider`,
  `BraketProvider`, `AQTProvider`, `IonQProvider`, `RigettiProvider`,
  `QuantinuumProvider`, `PasqalProvider`, `OQCProvider`, `OriginProvider`,
  `QPerfectProvider`, `QudoraProvider`, `OpenQuantumProvider`,
  `AzureQuantumProvider`, `QiskitRuntimeProvider`) — no undocumented
  provider or execution class was found that Phase B's reading missed.
- No `.expval()`/`.get_statevector()`/estimator-primitive class anywhere
  in `qbraid.runtime`'s public API — `Result`/`ResultData`/
  `GateModelResultData`/`AnalogResultData`/`AnnealingResultData` are the
  only result types, consistent with Phase B's "counts only" finding.
  (Confirming this returns real data, not just an absence of a name,
  is a Phase D/F question once a job can actually be run.)

**Corrects Phase B's prediction on one point, worth recording exactly
because the master prompt's own integrity rules require documenting
differences rather than silently reconciling them:**

1. **`QPROGRAM_REGISTRY` is dynamically populated by which optional
   extras are installed, not a fixed set of ~22 types available out of
   the box.** With only `qbraid[qiskit]` installed, the actual registry
   is 8 entries: `gst`, `ionq`, `openqasm3`, `qasm2`, `qasm2_kirin`,
   `qasm3`, `qiskit`, `qubo` — **`pennylane` is absent** (confirmed:
   `"pennylane" in qbraid.QPROGRAM_REGISTRY` → `False`). The docs page's
   22-entry list (Phase B, Section A) is the *union* across every extra
   (`cirq`, `braket`, `pennylane`, `cudaq`, `pytket`, `pyquil`, etc.,
   each registering its own type only if that extra is installed and
   its package importable) — not what any single install provides.
   This does not change Phase B's Section C conclusion (no
   differentiation capability exists regardless of which extras are
   installed), but it does mean **Phase D must install `qbraid[pennylane]`
   explicitly if it ever wants qBraid to accept a native PennyLane
   `QuantumTape`** — this project's own Phase D plan avoids that path
   anyway (Section 2 above), so it is not a blocker, just a correction
   for the record.
2. **`QbraidProvider()` constructs successfully with no API key and no
   `~/.qbraid/` config present** — it does not validate credentials at
   construction time. Phase B's doc-reading audit did not claim
   otherwise explicitly, but this is worth stating as a now-verified
   fact rather than an assumption: credential validation must happen
   lazily, at the first actual device/job call (not tested here, since
   that would require an account — Phase E's job once one exists).

---

## 5. Authentication requirements (restated, not acted on)

- A qBraid account (`account.qbraid.com`) and an API key are required
  for any `QbraidProvider` call beyond construction (device listing,
  job submission). **This step is the user's to take, not this
  investigation's** — per this project's standing operating rules,
  accounts are never created on the user's behalf.
- If/when the user creates one, the key should be supplied via the
  `QBRAID_API_KEY` environment variable or `~/.qbraid/qbraidrc` (per
  Phase B's docs reading) — **never committed to this repository, never
  printed in a script's output, and never included in any
  `results/*.json` file.** `environment_report.py` was written to never
  read or log `QBRAID_API_KEY`'s value, only whether it is *set* — this
  should remain the pattern for every later script in this directory.

---

## 6. What was explicitly NOT done in this phase

- No qBraid account created, no API key generated or stored.
- No call to `QbraidProvider.get_devices()`, `.get_device()`, or `.run()`
  — nothing that would touch qBraid's network API, successfully or
  otherwise.
- No circuit (this project's or a toy example) was submitted anywhere.
- No cost was incurred (nothing in this phase is billable even in
  principle — a local `pip install` has no quantum-cloud cost).
- Main project `.venv`, `requirements.txt`, `pyproject.toml`: untouched.
- Existing PennyLane/CUDA-Q experiment code and results: untouched.

---

## 7. GO/NO-GO recommendation

**GO for Phase D (circuit porting and numerical-equivalence validation)
with one explicit prerequisite carried forward, not yet satisfied:**
Phase D's own text only requires reproducing the angle/amplitude
circuits in qBraid's accepted input formats and comparing outputs
against PennyLane at `atol=1e-6` — this requires actually *running*
circuits on a qBraid simulator, which requires the account/API key from
Section 5 that this phase deliberately did not create.

Two options for how to proceed, surfaced here rather than decided
unilaterally:
1. **The user creates a qBraid account and API key** (free tier is
   sufficient for Phase D's small-scale numerical checks, per Phase B's
   documented daily allowances), and shares how the key should be
   configured (environment variable is recommended — never pasted into
   chat or committed to the repo); Phase D then proceeds against the
   real `qir-sv`/`gpu-sv` simulators.
2. **Phase D proceeds only as far as possible without an account first**
   — building the Qiskit-circuit representations of both circuits and
   validating them locally against this project's own existing
   `quantum_encoding/transpilation.py` output (circuit structure,
   parameter count, gate sequence) — deferring the actual qBraid-side
   execution and counts-vs-expectation-value comparison until the
   account exists.

No blocker was found that rules out either path. Proceeding further
requires the user's explicit direction on which of the two above (or
both, sequenced) they want, plus approval to continue into Phase D
itself, per the master prompt's own phase-gate protocol.
