# Phase D: Circuit Porting and Numerical Equivalence

Master prompt: "qBraid Integration & Feasibility Evaluation for Hybrid
QGNN." **Both halves of Phase D are now complete.** Section 1-4 below
(unchanged from the first pass) cover the offline half — porting both
primary circuits to Qiskit and checking them against PennyLane with
Qiskit's own local, exact `Statevector` class, no account needed.
Section 6 covers the cloud-execution half, added once the user created
a qBraid account and configured `QBRAID_API_KEY` — the same validated
circuits were actually submitted to and run on qBraid's free
`qbraid:qbraid:sim:qir-sv` simulator (CPU, free tier, shot-based).

---

## 1. What was done

Three new files, all under `experiments/qbraid/` (none outside it, and
nothing in `src/`, `scripts/`, or any existing experiment/config
touched):

- [`pennylane_reference.py`](../../experiments/qbraid/pennylane_reference.py) — run with the **main** venv; calls this
  project's actual, unmodified `quantum_encoding.circuit_builder.build_encoding_quantum_layer("angle"|"amplitude", ...)`
  with externally supplied, already-numeric `(input, weights)` pairs,
  returns PauliZ expectation values. Deliberately the same structure as
  the already-working `experiments/cudaq/pennylane_reference.py`.
- [`circuit_compatibility.py`](../../experiments/qbraid/circuit_compatibility.py) — run with the **isolated qBraid venv**
  (`qiskit`, no `torch`/`pennylane`); generates 20 deterministic random
  test cases per circuit (`numpy.random.default_rng(1234)`, byte-for-byte
  the same generation order `experiments/cudaq/validate_equivalence.py`
  already used — this project's angle/amplitude test cases are now one
  consistent set shared across the CUDA-Q and qBraid investigations),
  builds the gate-equivalent Qiskit circuit for each case, evaluates
  exact PauliZ expectation values via `qiskit.quantum_info.Statevector`
  (local linear algebra, zero network calls), and compares against the
  PennyLane reference (obtained via a subprocess call to the main venv,
  the same cross-venv pattern the CUDA-Q investigation established).
- [`results/circuit_compatibility.json`](../../experiments/qbraid/results/circuit_compatibility.json) — full per-case numeric
  output of the run below.

**Circuit construction was a direct, documented gate-for-gate port**,
not re-derived from scratch: `qml.AngleEmbedding(rotation="Y")` → one
`RY` per qubit; `qml.StronglyEntanglingLayers` → per-qubit-per-layer
`Rot(phi,theta,omega)` decomposed as `RZ(phi)` then `RY(theta)` then
`RZ(omega)` (PennyLane's own `Rot` convention), followed by a
range-parameterized CNOT ring (`CNOT(i, (i+r) % n_qubits)`, `r = (layer
% (n_qubits-1)) + 1`); `qml.AmplitudeEmbedding` → Qiskit's
`StatePreparation` on the zero-padded, already-L2-normalized 6-dim
vector. This exact decomposition (including the range-sequence formula
and CNOT direction) was copied from this project's own, already-
validated CUDA-Q port (`experiments/cudaq/angle_encoding.py` /
`amplitude_encoding.py`), not independently re-derived — reducing the
risk of introducing a new convention bug while porting to a second
framework.

---

## 2. Results (20 cases per circuit, `atol=1e-6`, exact statevector on both sides)

| Circuit | Variant | Max abs. diff vs. PennyLane | Status |
|---|---|---:|---|
| Angle (6 qubits) | as constructed | **7.273e-08** | **PASS** |
| Amplitude (3 qubits) | as constructed (no endianness correction) | **1.527e+00** | **FAIL** |
| Amplitude (3 qubits) | bit-reversed amplitude vector | **1.170e-07** | **PASS** |

(Full per-case expectation values for both frameworks and all variants
are in `results/circuit_compatibility.json`.)

---

## 3. The endianness finding — documented, not silently corrected

**Angle encoding needed no correction.** `AngleEmbedding` applies one
independent single-qubit rotation per wire, and a single-qubit `PauliZ`
expectation value on wire/qubit `i` is invariant to whatever global
bit-ordering convention the simulator uses internally — there is no
multi-qubit state-indexing step for this circuit's encoding to get
wrong. Confirmed directly: the as-constructed Qiskit circuit matched
PennyLane to 7.3e-8 with no adjustment.

**Amplitude encoding needed a bit-reversal correction, confirmed
empirically, not assumed from the CUDA-Q precedent.** Without it, the
Qiskit circuit's output differed from PennyLane's by up to 1.527 — far
outside tolerance, and large enough to mean a **structurally different
quantum state** was prepared (not a numerical precision issue). The
root cause: PennyLane's `AmplitudeEmbedding` assigns amplitude-vector
index `i` to the computational basis state where wire 0 is the **most
significant bit**; Qiskit's `StatePreparation` (like essentially every
other framework **except** PennyLane) assigns index `i` with qubit 0 as
the **least significant bit**. Applying the same bit-reversal
permutation this project's CUDA-Q investigation already derived and
validated for exactly this mismatch (`bit_reverse_amplitude_vector`,
`experiments/cudaq/amplitude_encoding.py`) — reused here, not
re-derived — brings the two frameworks into agreement to 1.17e-7.

**Practical consequence for Phase E/F/G**: any amplitude-encoding
circuit submitted to qBraid (whose underlying simulators, built on
standard quantum-computing conventions, should be expected to share
Qiskit's little-endian convention — to be confirmed directly once
execution is possible, not assumed) must have its input amplitude
vector bit-reversed before submission, exactly as this script already
does. Angle encoding needs no such adjustment.

---

## 4. What this does and does not establish

**Established**: this project's two primary circuits can be
represented, gate-for-gate and bit-for-bit, as Qiskit `QuantumCircuit`
objects — the input format qBraid's SDK (confirmed in Phase C,
`qbraid[qiskit]` install) accepts and transpiles from — and that
representation is numerically verified correct against PennyLane's
exact output, to the master prompt's own `atol=1e-6` standard, for both
circuits. The one real convention difference (amplitude encoding's
endianness) was found and documented empirically, exactly as the master
prompt requires, not silently patched over.

**Not established — this is NOT a qBraid execution result**: none of
this ran on any qBraid-hosted simulator or hardware. Qiskit's
`Statevector` class is a local, exact, shot-free computation — useful
as a pre-submission correctness gate (the circuit object is now known
to be right before anything is sent anywhere), but it says nothing yet
about what qBraid's own `qir-sv`/`gpu-sv` simulators would return (which
are shot-sampled counts, per `PHASE_B_QBRAID_CAPABILITY_AUDIT.md`
Section A — a materially different thing to validate, needing many
shots to approximate these same exact expectation values, and needing
the account this phase still does not have). Circuit construction/
local-execution **times** recorded in `results/circuit_compatibility.json`
(build: ~2-3 ms, local exact-statevector eval: ~18-37 ms, for all 20
cases combined) are **not** a qBraid performance measurement of any
kind — they only characterize how fast Qiskit's own local linear algebra
is on this machine, included for completeness, not as a benchmark input
for Phase E.

---

## 5. Status after the offline half

Complete and passing. Section 6 below covers the cloud-execution half.

---

## 6. Cloud-execution half (qBraid account now configured)

**Credential handling**: the user's qBraid API key lives only in
`experiments/qbraid/.env` (gitignored twice over — `experiments/` is
already ignored repo-wide, and `.env`/`*.env` was added to `.gitignore`
as a second, explicit safeguard) and is loaded into a command's
environment with `source experiments/qbraid/.env` immediately before
running a script that needs it. The key's value was never read, logged,
or echoed by any script or by this investigation at any point — only
its *presence* and *length* were checked.

### 6.1 Smoke test

Before submitting the full validation set, [`smoke_test.py`](../../experiments/qbraid/smoke_test.py)
confirmed authentication with the smallest possible request: a 2-qubit
Bell-pair circuit, 100 shots. Result: `{'00': 49, '11': 51}` — correct
Bell-state statistics, confirming both that the key works and that the
device executes correctly. `provider.get_devices()` returned **33
devices** visible to this account (confirming Phase B's documented
device catalog is accurate, not inflated marketing).

### 6.2 Two device facts discovered experimentally (Phase B could only read these from docs; now confirmed directly)

- `device.metadata()` for `qbraid:qbraid:sim:qir-sv` reports
  **`"batch_job_support": false`** — confirmed directly, resolving
  Phase B's open question (Section I.1): this device has NO batch-job
  grouping mechanism at all (unlike `gpu-sv`/`gpu-tn`'s `as_batch=True`).
  Every circuit submitted to it is its own separate job, with its own
  submission and polling overhead, no exceptions.
- **Maximum shots per job is 2,000, not unlimited** — discovered the
  hard way: a first attempt at `shots=20_000` was rejected outright by
  qBraid's API (`RequestsApiError: Shot count 20000 exceeds the maximum
  of 2000 for device qbraid:qbraid:sim:qir-sv`), before any job ran or
  was charged. This matches the Phase B blog-sourced figure ("up to 30
  qubits and 2000 shots, for free") exactly, now confirmed from the
  API's own authoritative error message rather than a secondary source.
  All results below use `shots=2000`.
- `pricing: {perTask: 0.0, perShot: 0.0, perMinute: 0.0}` — confirmed
  free, as expected.

### 6.3 What was run

[`cloud_execution.py`](../../experiments/qbraid/cloud_execution.py) submitted the SAME 20 angle +
20 amplitude test cases (identical seed=1234 generation as the offline
half) as individual jobs (`shots=2000` each) to `qbraid:qbraid:sim:qir-sv`,
for both amplitude endianness variants — **60 real jobs total**, all on
the free tier. Shot counts were converted to per-qubit `<Z_i>` estimates
(`counts_to_expvals`, same classical-bit-ordering convention as Qiskit's
own docs: bit 0 = rightmost character, qubit *i* measured into
classical bit *i* by `measure_all()`) and compared against the already-
computed EXACT PennyLane reference (not recomputed — pulled directly
from `results/circuit_compatibility.json`, so both halves of Phase D
share one ground truth).

**All 60 jobs succeeded. No errors, no NaN/Inf, nothing discarded.**

### 6.4 Results

| Circuit | Variant | Max abs. diff vs. exact PennyLane | Mean abs. diff | Max deviation in shot-noise σ (expected σ ≈ 0.0224 at 2,000 shots) | Fraction of values within 3σ |
|---|---|---:|---:|---:|---:|
| Angle (6q) | as constructed | 0.0673 | 0.0171 | 3.01σ | 99.2% |
| Amplitude (3q) | no endianness correction | **1.5507** | 0.2964 | **69.35σ** | 18.3% |
| Amplitude (3q) | bit-reversed | 0.0659 | 0.0152 | 2.95σ | 100.0% |

**The endianness finding from the offline half (Section 3) is now
confirmed on the real qBraid simulator, not just locally in Qiskit**:
without the bit-reversal correction, the deviation (max 69σ, only 18.3%
of values within 3σ of pure shot noise) is wildly outside anything shot
noise could produce — a genuinely different quantum state, matching
the offline Qiskit `Statevector` finding (1.527) almost exactly (1.551
here). With the correction applied, both the angle and the corrected
amplitude circuit land at **essentially the same, small max deviation
(~3σ)** as each other, and **99-100% of all individual values fall
within 3 standard errors of pure shot noise** — the quantitative
signature of a circuit that is correct and whose only disagreement with
the exact PennyLane reference is ordinary sampling noise, not a
structural or convention error.

### 6.5 Timing (not yet a performance benchmark — Phase E's job — but recorded since it was measured)

| Circuit set (20 jobs) | Submission time | Result-wait time | Per-circuit end-to-end |
|---|---:|---:|---:|
| Angle, as-is | 28.05 s | 57.26 s | ~4.27 s |
| Amplitude, as-is | 28.45 s | 57.57 s | ~4.30 s |
| Amplitude, bit-reversed | 29.53 s | 51.83 s | ~4.07 s |

**~4.1-4.3 seconds per circuit, end-to-end, for a 3-6 qubit circuit with
2,000 shots.** For comparison, this project's real training step
(batch=2048, PennyLane `default.qubit`+backprop) completes its ENTIRE
forward+backward+optimizer step for 2,048 samples in well under a
second (the full 450-step training run finishes in 26.4 seconds total —
`docs/cudaq/PREDICTIVE_EXPERIMENT_PROTOCOL.md`). At ~4.2s/circuit with
no batching available on this device (`batch_job_support: False`,
Section 6.2), executing 2,048 forward-pass circuits alone — before any
gradient computation — would take on the order of **2.4 hours**, purely
from per-job network/queueing overhead on a free, otherwise-idle
simulator. This is a measured number, not an extrapolation from a
different circuit or framework, and it is consistent with — in fact
slightly worse than — the qualitative prediction in
`PHASE_B_QBRAID_CAPABILITY_AUDIT.md` Section D.5 ("network and queueing
latency will almost certainly dominate... for a circuit this small").

### 6.6 What this does and does not establish

**Established**: both primary circuits execute correctly on qBraid's
real, free CPU simulator, with shot-sampled results statistically
indistinguishable from exact PennyLane output once the amplitude
endianness correction is applied (and clearly, severely wrong without
it) — this is genuine, experimentally-verified numerical equivalence
within the limits shot-based execution allows, directly answering
Research Question 1 ("Can qBraid execute our existing angle and
amplitude circuits?") with a qualified **yes**, qualified because
qBraid's shot cap (2,000) makes exact `atol=1e-6` agreement structurally
unreachable regardless of circuit correctness — a platform limitation,
not a circuit-porting failure.

**Not established**: GPU execution (`gpu-sv`/`gpu-tn`, Research
Question 2) — deliberately not run in this phase. Those simulators are
NOT free in the same unconditional way `qir-sv` is (25-125 circuits/day
free allowance, then $0.05/minute, per `PHASE_B_QBRAID_CAPABILITY_AUDIT.md`
Section D.3) and execute remotely on qBraid's GH200 cluster, not this
machine's RTX 5060 Ti — running them is a separate, explicit decision
for Phase E, not bundled into this phase's free CPU-only validation.
Timing numbers above are also not yet a controlled Phase E benchmark
(no warm-up repetitions, no batch-size sweep, no resource-utilization
capture) — they are reported here only because they were a direct
by-product of this phase's real job submissions, and because they
already point clearly toward Phase E's expected conclusion.

---

## 7. Next step

Both halves of Phase D are complete. Ready for Phase E (performance
benchmarking) given explicit approval — which will need a separate,
explicit decision about whether to spend any of the GPU simulators'
daily free allowance (Section 6.6), consistent with this project's
standing rule not to run paid/cost-bearing steps without being asked
first.
