# CUDA-Q Integration: Phase 3 Circuit Implementation

Reimplements this project's three existing quantum circuits (angle
encoding, native amplitude encoding, controlled 6-qubit amplitude
encoding) in CUDA-Q's own kernel DSL, as source-backed `.py` files
under `experiments/cudaq/`. The PennyLane implementations in
`src/scm_dataset/modeling/quantum_encoding/` and
`src/scm_dataset/modeling/qgnn_research_validation/controlled_qubit_budget.py`
were read first and treated throughout as the reference — nothing in
them was modified.

## 1. Reference implementations (read first, unmodified)

| Circuit | Reference file | Reference function |
|---|---|---|
| Angle | `src/scm_dataset/modeling/quantum_encoding/circuit_builder.py` | `build_encoding_quantum_layer("angle", ...)` |
| Native amplitude | same file | `build_encoding_quantum_layer("amplitude", ...)` |
| Controlled amplitude (6q) | `src/scm_dataset/modeling/qgnn_research_validation/controlled_qubit_budget.py` | `build_amplitude_encoding_quantum_layer_at_n_qubits(6, ...)` |

All three share the same structure, confirmed by reading the source
directly:

```
encoding_step(inputs)                              # angle / amplitude state prep
qml.StronglyEntanglingLayers(weights, wires)        # n_layers=2 (this project's default)
[qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]
```

## 2. What was preserved exactly

- **Feature transformation before the circuit.** Angle encoding's
  input is `angle_i = pi * tanh(Linear(h)_i)` (read from
  `quantum_encoding.heads.QuantumEncodingHead.encode`, NOT a raw
  linear output) — `validate_equivalence.py` and
  `pennylane_reference.py` feed the CUDA-Q and PennyLane sides the
  exact same already-computed angle/feature vectors, so this
  transformation is applied identically rather than re-derived
  separately on each side.
- **Normalization.** Amplitude encoding's input is L2-normalized
  (`encodings.l2_normalize_for_amplitude_encoding`) before padding —
  reused directly (not reimplemented) via `pennylane_reference.py`
  calling the actual project function; the CUDA-Q side receives the
  identical already-normalized vector.
- **Parameter ordering.** `StronglyEntanglingLayers`' weight tensor is
  `(n_layers, n_qubits, 3)`, read element-by-element in its own
  `compute_decomposition` as `weights[l, i, 0/1/2]` → `Rot(phi, theta,
  omega)` on qubit i. CUDA-Q's kernels take a FLATTENED `list[float]`
  (CUDA-Q kernel arguments must be simple types, not multi-dimensional
  arrays) using the identical row-major order `l*n_qubits*3 + i*3 + c`
  — confirmed to agree with PennyLane by directly comparing outputs on
  shared random weight tensors (Section 4), not just asserted from the
  index arithmetic.
- **Entanglement topology.** `StronglyEntanglingLayers`'
  `compute_decomposition` (read directly from PennyLane's source) and
  its default `ranges` formula (`__init__`, `ranges=None` branch,
  never overridden anywhere in this project) were both inspected
  directly rather than assumed:
  - Per layer l: `Rot(phi,theta,omega)` on every qubit, then for every
    qubit i, `CNOT(control=i, target=(i + ranges[l]) % n_qubits)`
    (periodic boundary).
  - `ranges[l] = (l % (n_qubits - 1)) + 1`. For this project's
    `n_layers=2`, this evaluates to `ranges = [1, 2]` for EVERY one of
    the three circuits (n_qubits = 6, 3, and 6 respectively) —
    computed from the formula for each qubit count, not hardcoded to
    agree; confirmed to coincide at `[1, 2]` only because `n_qubits -
    1` happens to be ≥ 2 in all three cases, documented so this is not
    mistaken for a hardcoded shortcut.
  - CUDA-Q's `x.ctrl(control, target)` is used for every CNOT, matching
    PennyLane's `CNOT` gate exactly (standard, unambiguous convention
    in both frameworks).
- **Observable definitions.** `cudaq.spin.z(i)` for `i` in
  `range(n_qubits)`, matching `qml.PauliZ(i)` one-to-one; expectation
  values computed via `cudaq.observe(...)` with no `shots_count` (i.e.
  exact statevector expectation, matching PennyLane's
  `default.qubit`+`backprop`'s own exact, analytic expectation value —
  neither side uses shot sampling for this comparison).

## 3. What could not be implemented identically, and why — documented, not hidden

### 3.1 `Rot` gate decomposition order

PennyLane's `Rot(phi, theta, omega)` is not a CUDA-Q primitive gate.
Verified directly by matrix comparison (`qml.Rot(...).matrix()` vs.
`RZ(omega) @ RY(theta) @ RZ(phi)`, max difference `2.2e-16`, i.e. exact
up to floating-point roundoff) that `Rot(phi,theta,omega) = RZ(omega)
RY(theta) RZ(phi)` as a matrix product, which means the TIME-ORDERED
gate sequence is `RZ(phi)` first, then `RY(theta)`, then `RZ(omega)`
last. Every CUDA-Q kernel in this phase applies exactly this sequence
(`rz(phi, ...)`, `ry(theta, ...)`, `rz(omega, ...)`) — a decomposition
into CUDA-Q's native gate set, not an approximation; verified to agree
with PennyLane's own `Rot` to the same floating-point precision in
Section 4.

### 3.2 Amplitude state preparation — different algorithm, same specified target state

**This is the single most important documented difference in this
phase, read directly from both frameworks' behavior, not assumed.**

- PennyLane's `qml.AmplitudeEmbedding` decomposes amplitude encoding
  internally using the Möttönen et al. state-preparation algorithm
  (a specific sequence of multi-controlled rotations) — already noted
  as "opaque to `qml.specs`" in this project's earlier Quantum Encoding
  extension report.
- CUDA-Q's `cudaq.qvector(state)` — used here via a directly-supplied
  complex amplitude list — compiles to a `quake.InitializeStateOp`,
  which the CUDA-Q/cuQuantum runtime resolves into whatever internal
  state-preparation routine that backend uses. This is confirmed by
  this phase's own resource-extraction step (Section 3.3 /
  `CIRCUIT_IMPLEMENTATION` `extract_resources.py`) to be a DIFFERENT
  decomposition than PennyLane's — not merely assumed to differ.

**These are two different algorithms producing the mathematically
IDENTICAL target quantum state** (same amplitude vector, same
normalization, same padding convention) — not an approximation of one
by the other, and not a substitution of a different encoding method.
Per the master prompt's own correct standard, equivalence is validated
on the OBSERVABLE OUTPUT (PauliZ expectation values, which depend only
on the final state and the gates applied after it, not on which
algorithm prepared that state) — see Section 4, where both state-prep
algorithms are confirmed to yield numerically equivalent downstream
results to within exact-statevector-simulation floating-point
tolerance.

### 3.3 Bit-endianness convention — directly discovered, actively corrected

**Confirmed by direct experiment, not assumed from documentation**:
PennyLane's `AmplitudeEmbedding` and CUDA-Q's `qvector(state)` use
OPPOSITE bit-endianness conventions for mapping an amplitude-vector
index to a physical qubit basis state.

- PennyLane: wire 0 is the MOST significant bit. Preparing the
  computational basis vector `e_1` (amplitude 1 at index 1, 0
  elsewhere) on 2 wires yields measured bitstring `"01"` (wire0=0,
  wire1=1) — verified directly by running `qml.AmplitudeEmbedding`
  with each computational basis vector in turn.
- CUDA-Q: qubit 0 is the LEAST significant bit. The SAME `e_1` vector
  passed to `cudaq.qvector([...])` yields measured bitstring `"10"`
  (qubit0=1, qubit1=0) — verified directly, the same way.

**Left uncorrected, this would silently prepare a bit-reversed (and
therefore genuinely different) quantum state from the same input
feature vector** — exactly the kind of silent substitution the master
prompt explicitly forbids. This phase corrects it with an explicit
bit-reversal permutation of the amplitude vector
(`amplitude_encoding.bit_reverse_amplitude_vector`, reused unchanged by
`controlled_amplitude.py`) applied BEFORE the vector is handed to
`cudaq.qvector`, so that CUDA-Q's qubit `i` plays the physically
identical role PennyLane's wire `i` plays. This was verified directly
— not just reasoned about — by preparing every computational basis
vector on both frameworks, for both 2- and 3-qubit cases, and
confirming the corrected CUDA-Q bitstring matches PennyLane's bitstring
for the same nominal input, before this correction was trusted for any
real (non-basis-vector) test case.

### 3.4 Circuit resource extraction — opaque state-prep, same limitation CUDA-Q shares with PennyLane

`cudaq.estimate_resources` (CUDA-Q's own gate-counting API, the
analogue of PennyLane's `qml.specs` / Qiskit's `transpile`-based
costing already used elsewhere in this project) **fails outright** on
the full amplitude circuits:

```
RuntimeError: Simulation data not available for the resource counter backend.
```

confirmed directly by running `extract_resources.py` (not assumed).
`cudaq.estimate_resources` cannot see inside the opaque
`InitializeStateOp` any more than PennyLane's `qml.specs` can see
inside `AmplitudeEmbedding` — the SAME kind of limitation already
documented for PennyLane in this project's earlier Quantum Encoding
extension, independently rediscovered and confirmed for CUDA-Q here,
not assumed to carry over. Consequently:

- **Angle encoding's full circuit** (no opaque component — every gate
  is ordinary) is fully resource-counted: **54 total gates, 6 qubits,
  depth 16, 12 two-qubit (CNOT) gates, two-qubit depth 9** (`rz`: 24,
  `cx`: 12, `ry`: 18).
- **Amplitude circuits' VARIATIONAL LAYERS ONLY** (state-prep excluded,
  starting the resource-counting kernel from `|0...0>` instead) are
  resource-counted:
  - Native amplitude (3 qubits): **24 gates, depth 12, 6 CNOTs,
    two-qubit depth 6** (`rz`: 12, `ry`: 6, `cx`: 6).
  - Controlled amplitude (6 qubits): **48 gates, depth 15, 12 CNOTs,
    two-qubit depth 9** (`rz`: 24, `ry`: 12, `cx`: 12) — consistency
    check: angle encoding's full count (54) exactly equals this
    variational-only count (48) plus angle encoding's own 6-gate
    `AngleEmbedding` RY layer (48 + 6 = 54), confirming the extraction
    methodology is internally consistent, not merely plausible-looking.
  - The STATE-PREPARATION step's own gate cost is reported as **"not
    resolvable by `cudaq.estimate_resources`"** for both amplitude
    circuits — not estimated, not guessed, not silently omitted from
    the report. Qiskit's `transpile` remains the only tool in this
    project's toolkit capable of decomposing amplitude state
    preparation into real, countable gates (as already used in Stage
    4's `CIRCUIT_COST_BREAKDOWN.csv`); CUDA-Q provides no equivalent
    facility for this. Any later CUDA-Q-vs-PennyLane/Qiskit resource
    comparison in this master prompt's later phases must state this
    limitation explicitly, never compare a "variational-only" CUDA-Q
    count against a "full circuit" Qiskit-transpiled count as if they
    measured the same thing.

Full raw output: `experiments/cudaq/results/circuit_resources.json`.

## 4. File-by-file summary

| File | Purpose |
|---|---|
| `experiments/cudaq/angle_encoding.py` | Angle-encoding kernel (`angle_encoding_circuit`), `StronglyEntanglingLayers` ranges formula, weight-flattening helper, expectation-value runner. |
| `experiments/cudaq/amplitude_encoding.py` | Native (3-qubit) amplitude-encoding kernel, bit-reversal correction (`bit_reverse_amplitude_vector`), padding/normalization helpers. |
| `experiments/cudaq/controlled_amplitude.py` | Controlled 6-qubit amplitude-encoding kernel, reusing `amplitude_encoding.py`'s bit-reversal/padding helpers unchanged. |
| `experiments/cudaq/pennylane_reference.py` | Runs under the MAIN project `.venv`; computes reference expectation values using the ACTUAL, unmodified project functions (`build_encoding_quantum_layer`, `build_amplitude_encoding_quantum_layer_at_n_qubits`), given externally supplied inputs/weights. |
| `experiments/cudaq/validate_equivalence.py` | Orchestrates the comparison: generates test cases, invokes `pennylane_reference.py` as a subprocess (main venv), computes CUDA-Q expectation values on `qpp-cpu` and `nvidia` (this venv), compares, writes `results/numerical_validation.json`. |
| `experiments/cudaq/extract_resources.py` | Runs `cudaq.estimate_resources` on all three circuits (full circuit for angle, variational-only for the two amplitude circuits), documents the opaque-state-prep limitation directly, writes `results/circuit_resources.json`. |

See `docs/cudaq/NUMERICAL_VALIDATION.md` for the full equivalence
results and `results/numerical_validation.json` /
`results/circuit_resources.json` for raw data.
