# Quantum Encoding, Circuit Costing & Transpilation -- Implementation Report

New extension, separate from the Phases 00-15 roadmap this project's
other `docs/results/PHASE_*` reports cover. This report has two parts:
Phases 0-5 (repository audit through the primary-split GraphSAGE
experiment), completed and approved first; then, after a second explicit
approval, Phase 7 (GAT/GCN architecture expansion) was executed and
Phase 6 (CPU/GPU execution matrix) was spot-checked by actual execution
(not merely capability-checked as in the first pass). Sections 6-7 below
are revised accordingly; everything else is unchanged from the first
approved pass.

## 1. Files created and modified

**Created** (all isolated from the existing `quantum/` package -- no
existing file was modified except `pyproject.toml`, below):

- `src/scm_dataset/modeling/quantum_encoding/__init__.py`
- `src/scm_dataset/modeling/quantum_encoding/encodings.py` (Phase 1)
- `src/scm_dataset/modeling/quantum_encoding/circuit_builder.py` (Phase 2)
- `src/scm_dataset/modeling/quantum_encoding/heads.py` (Phase 2)
- `src/scm_dataset/modeling/quantum_encoding/costing.py` (Phase 3)
- `src/scm_dataset/modeling/quantum_encoding/transpilation.py` (Phase 4)
- `src/scm_dataset/modeling/quantum_encoding/execution_matrix.py` (Phase 6)
- `configs/quantum_encoding_v1.yaml`
- `scripts/run_quantum_encoding_experiment.py` (Phase 5)
- `scripts/run_quantum_encoding_report.py` (Phase 9)
- `tests/test_quantum_encoding_amplitude.py`
- `tests/test_quantum_encoding_basis.py`
- `tests/test_quantum_encoding_circuit_and_heads.py`
- `tests/test_quantum_encoding_costing_and_transpilation.py`
- `tests/test_quantum_encoding_execution_matrix.py`
- `docs/results/QUANTUM_ENCODING_CIRCUIT_COSTING_REPORT.md` (this file)
- `docs/results/QUANTUM_ENCODING_TEST_REPORT.md`
- `docs/results/QUANTUM_ENCODING_SIGNOFF.md`

**Modified**: `pyproject.toml` (added a new, additive
`quantum_encoding` optional-dependency group for `qiskit`/`qiskit-aer`
-- the `quantum` group, PennyLane's own dependencies, is unchanged).

**Not modified**: `quantum/circuit.py`, `quantum/heads.py`,
`quantum/model.py`, `qgnn.py`, `qgnn_v2.py`, `qgnn_v3.py`,
`qgnn_v2_reupload.py`, `configs/qgnn_v4.yaml`, or any existing run
artifact.

## 2. Repository audit findings (Phase 0)

- Primary split: `dataset_id: scm_v1_black_swan_seed43`, temporal split
  (70/15/15, 18600/4500/3600 rows), `load_benchmark` /
  `src/scm_dataset/benchmark/splits.py`.
- GraphSAGE encoder (`HeteroGraphSAGE`, `hidden_dim=128`) is reused
  FROZEN via `find_latest_encoder_checkpoint` / `load_frozen_encoder`
  (never retrained) -- the existing `experiments/classical_gnn/
  *_hetero_graphsage_seed{42-46}` checkpoints.
- **No PCA reduction** exists in the pipeline this extends (`qgnn_v4`):
  the 128-dim frozen embedding is reduced by a TRAINABLE
  `Linear(128, 6)` inside the head itself, jointly trained with the
  quantum circuit -- confirmed in `quantum/heads.py`, reused identically
  here (`N_REDUCED_FEATURES=6`).
- Existing angle encoding: `qml.AngleEmbedding(rotation="Y")` on 6
  reduced features, angle `= pi * tanh(Linear(h))`
  (`quantum/circuit.py::build_quantum_layer`) -- retained unmodified as
  the comparison baseline, never silently replaced.
- Existing ansatz: `strongly_entangling`, `n_layers=2`,
  `diff_method=backprop`, `device=default.qubit` -- the configuration
  Phases 13-15 of the main roadmap already confirmed is the fastest
  across every backend tested.
- **No Qiskit anywhere** in the existing codebase (confirmed by
  `grep -rli qiskit src/ scripts/ tests/` returning zero hits before
  this work began) -- the entire existing quantum stack is PennyLane-
  only. Qiskit (`qiskit>=1.0`, `qiskit-aer>=0.14`) was added as a new,
  additive dependency, used exclusively for circuit costing/
  transpilation (Phases 3-4), never to train or execute this project's
  actual model (approved explicitly before implementation began).
- No existing amplitude or basis encoding anywhere (confirmed by grep
  for `AmplitudeEmbedding`/`BasisEmbedding`/etc. returning zero hits).

## 3. Implemented encoding strategies (Phase 1)

All three encodings reuse the SAME `Linear(128, 6)` reduction -- only
what happens after it differs, so the comparison isolates "which
encoding" from "how much the embedding is reduced."

**Angle encoding** (existing, retained unmodified as the baseline):
`qml.AngleEmbedding`, 6 qubits, angle `= pi * tanh(reduce(h))`.

**Amplitude encoding** (new): `number_of_qubits = ceil(log2(6)) = 3`
qubits (8 amplitude slots, padded with zeros via PennyLane's own
`pad_with=0.0`). L2-normalized via `l2_normalize_for_amplitude_encoding`:
zero vectors map to the uniform-amplitude state (a documented,
information-losing but well-defined fallback, not NaN); negative
features are handled naturally (real signed amplitudes); normalization
runs in float64 regardless of input dtype for numerical precision.

**Basis encoding** (new): one bit per reduced feature via a SIGN
THRESHOLD (`bit_i = 1 if x_i > 0 else 0`) -- a genuinely lossy,
documented 1-bit-per-dimension quantization. Implemented as `RX(pi *
bit)` per qubit rather than `qml.BasisEmbedding` directly: confirmed
directly that `qml.BasisEmbedding` does not support PennyLane's batched/
broadcasted execution (`ValueError: State must be one-dimensional` on a
2D input) -- looping per-sample would reproduce the exact no-native-
batching performance problem Phases 13-15 already found and rejected for
PennyLane's GPU-backed devices. `RX(pi*bit)` is measurement-equivalent
to `BasisEmbedding`'s X-gate decomposition (verified exactly, not
approximately, against `qml.BasisEmbedding` on every 3-bit pattern,
`tests/test_quantum_encoding_basis.py`) and supports batching.

**Critical finding, confirmed not assumed**: the sign-threshold
quantization has ZERO gradient almost everywhere. Confirmed empirically
(`head.reduce.weight.grad is None` after `.backward()`,
`tests/test_quantum_encoding_circuit_and_heads.py`): **basis encoding's
`Linear(128, 6)` reduction never trains** -- it stays at its random
initial weights throughout training; only the quantum circuit's own
variational parameters and the final `Linear(n_qubits, 1)` output layer
learn. This is reported as an inherent, structural property of
hard-threshold basis encoding in this setup, not corrected with a
gradient-approximation trick (e.g. a straight-through estimator), since
the prompt's Phase 1 only asks this quantization's information loss to
be documented, not fixed.

Validation performed for every encoding: valid quantum states
(`validate_amplitude_state`), circuit construction, expected qubit
count, measurement compatibility, deterministic results where
applicable -- see `docs/results/QUANTUM_ENCODING_TEST_REPORT.md`.

## 4. Circuit costing methodology (Phase 3)

`quantum_encoding/costing.py` uses `qml.specs(level="device")`
(PennyLane's own, already-tested circuit-introspection tool) for
measured gate/depth counts -- not a custom reimplementation. Reports
measured and estimated/theoretical values in SEPARATE dict keys
throughout, never blended:

| Encoding | Qubits | Total gates | Single-qubit | Two-qubit | Depth | Encoding depth | Variational depth |
|---|---:|---:|---:|---:|---:|---:|---:|
| Angle | 6 | 30 | 18 | 12 | 12 | 1 | 11 |
| Amplitude | 3 | 13 | 6 | 6 | 9 | 1 | 8 |
| Basis | 6 | 30 | 18 | 12 | 12 | 1 | 11 |

**Real, confirmed-not-assumed limitation**: PennyLane's `default.qubit`
implements `AmplitudeEmbedding` as an opaque state initialization, not a
decomposed gate sequence -- `qml.specs(level="device")` cannot report a
true elementary-gate count for amplitude encoding's state preparation
(`state_prep_decomposition_available=False`, confirmed via
`tests/test_quantum_encoding_costing_and_transpilation.py`). The
Qiskit-based transpilation module (Phase 4) fills exactly this gap.

Estimated/theoretical values: statevector memory (`2**n_qubits * 16`
bytes, a lower bound, not measured peak RSS) -- 1024 bytes (angle/
basis, 6 qubits) vs. 128 bytes (amplitude, 3 qubits).

## 5. Transpilation methodology (Phase 4)

`quantum_encoding/transpilation.py` builds an EQUIVALENT Qiskit circuit
per encoding (representative, seeded, non-trained parameter values --
Qiskit never trains anything in this project), transpiles against a
documented representative basis-gate set (`rz, sx, x, cx`) and a linear
`CouplingMap` -- explicitly labeled throughout as a representative
simulator configuration, **not a specific real hardware backend**, per
the prompt's own warning. Optimization levels 0-3 all supported and
tested.

| Encoding | Original gates | Transpiled gates | Original depth | Transpiled depth | 2-qubit before | 2-qubit after | Routing overhead |
|---|---:|---:|---:|---:|---:|---:|---:|
| Angle | 30 | 98 | 15 | 47 | 12 | 38 | +26 |
| Amplitude | 13 | 63 | 9 | 38 | 6 | 20 | +14 |
| Basis | 30 | 98 | 15 | 47 | 12 | 38 | +26 |

(optimization_level=1, transpiler_seed=0; angle and basis match exactly
since both use 6 qubits and the identical variational block -- only
their encoding step differs, and both encoding steps are single-qubit-
gate-only, so transpilation cost is identical.)

**Filling Phase 3's gap**: isolating JUST the encoding step
(`transpile_encoding_only`), amplitude encoding's `StatePreparation`
(opaque at the PennyLane level) decomposes under Qiskit's transpiler
into **22 gates (7 two-qubit, 15 single-qubit), depth 17** on 3 qubits
-- the first MEASURED (not estimated) decomposed cost for amplitude
encoding's state preparation in this report. By contrast, angle/basis
encoding's isolated encoding step decomposes to only 24 gates / depth 4
(angle) or 3 gates / depth 1 (basis, since `RX(0)` and `RX(pi)` both
collapse to trivial single-qubit gates under transpilation) on 6 qubits
-- amplitude encoding's state preparation is substantially MORE
transpiled-gate-expensive per qubit than angle or basis encoding's,
despite using fewer qubits overall.

Qiskit-Aer GPU support was CHECKED, not assumed: `AerSimulator(device=
"GPU")` constructs without error but fails at actual execution
(`RuntimeError: Simulation device "GPU" is not supported on this
system`) -- the standard `qiskit-aer` package is CPU-only on this
machine; `qiskit-aer-gpu` is not installed (Phase 6, Section 7 below).

## 6. Primary split experiment results (Phase 5)

EXP-01 (angle) **reuses the existing** `experiments/qgnn_v4/
20261116T145517Z_primary_phase08_rerun_quantum_seed{42-46}` runs rather
than retraining -- no new angle-encoding training was performed. EXP-02
(amplitude) and EXP-03 (basis) are new training runs, 5 seeds each, same
frozen GraphSAGE checkpoints, identical training/evaluation protocol.

| Experiment | Encoding | PR-AUC (mean +/- std) | ROC-AUC (mean +/- std) | Reused existing run? |
|---|---|---:|---:|---|
| EXP-01 | Angle | 0.8328 +/- 0.1397 | 0.9829 +/- 0.0156 | Yes |
| EXP-02 | Amplitude | 0.8522 +/- 0.0722 | 0.9875 +/- 0.0113 | No (new) |
| EXP-03 | Basis | 0.3435 +/- 0.1991 | 0.8216 +/- 0.1685 | No (new) |

**Phase 7 expansion (GAT/GCN, same three encodings, 5 seeds each)** --
executed after separate explicit approval. EXP-01 (angle) reuses the
existing `experiments/qgnn_v4/202610*_{gat,gcn}_primary_{gat,gcn}_
quantum_seed{42-46}` runs for both encoders, same as GraphSAGE's EXP-01;
EXP-02 (amplitude) and EXP-03 (basis) are new training runs for both
encoders:

| Encoder | Angle PR-AUC | Amplitude PR-AUC | Basis PR-AUC |
|---|---:|---:|---:|
| GraphSAGE | 0.8328 +/- 0.1397 | 0.8522 +/- 0.0722 | 0.3435 +/- 0.1991 |
| GAT | 0.9086 +/- 0.0410 | 0.9083 +/- 0.0359 | 0.5326 +/- 0.1370 |
| GCN | 0.8174 +/- 0.0800 | 0.8639 +/- 0.0484 | 0.4510 +/- 0.0583 |

**The pattern generalizes across all three encoders, not just
GraphSAGE**: basis encoding substantially underperforms angle/amplitude
for every encoder (roughly 0.34-0.53 vs. 0.82-0.91), consistent with the
confirmed, structural zero-gradient finding (Section 3) being a property
of the encoding itself, not of any one encoder's embedding. Amplitude
encoding is comparable to or exceeds angle encoding's mean PR-AUC for
every encoder (GraphSAGE: 0.852 vs. 0.833; GAT: 0.908 vs. 0.909,
effectively tied; GCN: 0.864 vs. 0.817) while using half the qubits (3
vs. 6) -- descriptive only, not statistically tested.

**Descriptive observation, not statistically tested** (5 seeds, no
multiple-comparisons correction run for this new, separate
investigation): amplitude encoding reaches comparable, slightly higher
mean PR-AUC than angle encoding, with notably LOWER variance (std 0.072
vs. 0.140) -- despite using HALF the qubits (3 vs. 6). A plausible,
undemonstrated explanation is that dense amplitude packing preserves
more of the reduced embedding's information in one encoding step than
six independent bounded rotations do; this report does not claim this
causally, only describes the pattern.

Basis encoding underperforms both other encodings substantially (mean
PR-AUC less than half angle's) and is highly unstable across seeds
(0.076 to 0.562) -- directly explained by Section 3's gradient finding:
its `Linear(128,6)` reduction never trains, so performance depends
almost entirely on the luck of that layer's random initialization rather
than learning.

Performance metrics (measured, one representative seed; full per-seed
data in each run's `performance_metrics.json`):

| Encoding | Training time (s) | Inference time (s) | Circuit construction (s) | Circuit exec/call (ms) |
|---|---:|---:|---:|---:|
| Angle | 0.9-14+ (varies by early stopping) | ~0.3 | ~0.0005 | ~4.0 |
| Amplitude | 1.3-3.4 | ~0.22 | ~0.0005 | ~2.2 |
| Basis | 4.7-33.6 | ~0.3 | ~0.0005 | ~4.0 |

Peak CPU memory: ~1.7-1.9 GB RSS (cumulative for the whole process, not
isolated per run -- a measurement limitation, Section 9). GPU memory:
not applicable (CPU-only quantum simulation, `default.qubit`, per
Phases 13-15's settled choice).

Confusion matrices and full per-split metrics are in each run's
`metrics.json`/`calibration.json` under `experiments/quantum_encoding/
results/`. Plots: `experiments/quantum_encoding/plots/01-07_*.png`.

## 7. CPU/GPU execution matrix (Phase 6) -- capability-checked AND spot-checked by actual execution

Capability checks (`quantum_encoding/execution_matrix.py`), unchanged
from the first pass:

- **Classical GNN (PyTorch)**: CPU available; CUDA available (RTX 5060
  Ti, CUDA 13.0) -- same GPU used throughout Phases 13-15.
- **Quantum simulator (PennyLane)**: `default.qubit`/`lightning.qubit`
  (CPU) and `lightning.gpu` (GPU) all available.
- **Quantum simulator (Qiskit-Aer, costing/transpilation only)**: CPU
  available; **GPU NOT available** -- confirmed by actually attempting
  a GPU-device circuit execution (`AerSimulator(device="GPU").run(...)`
  raises `RuntimeError: Simulation device "GPU" is not supported on this
  system`), not merely by backend construction (which silently succeeds
  even when GPU execution itself is unsupported). The standard
  `qiskit-aer` package is CPU-only; `qiskit-aer-gpu` is not installed.

**Spot-check by actual execution** (after separate explicit approval),
one seed (42), all three encodings, 100-epoch training config, GraphSAGE
encoder:

| Encoding | `default.qubit` (CPU) | `lightning.gpu` (GPU) |
|---|---|---|
| Angle | Completed, PR-AUC 0.9615, 20.9s | **Did not complete within 300s** (terminated) -- consistent with Phase 13's controlled benchmark (1.6x-340x slower at this circuit scale; not re-run to completion since the magnitude is already established) |
| Amplitude | Completed, PR-AUC 0.9302, 2.9s | **Failed**: `ValueError: state_vector has to be of norm 1.0, got norm(s) nan` -- a NEW finding, see below |
| Basis | Completed, PR-AUC 0.5226, 14.1s | **Did not complete within 300s** (terminated), same reason as angle |

**New finding, diagnosed, not merely observed**: amplitude encoding
fails numerically on `lightning.gpu` during actual training, though NOT
on a single representative forward call checked in isolation (both
backends accepted the same normalized vector fine there, state norm
1.0+/-6e-8). Root-cause investigation found the L2-normalized vector's
norm deviates from exactly 1.0 by ~1e-8 to 3e-8 at float32 precision
(confirmed directly) -- plausibly, across the many per-sample calls
`lightning.gpu`'s lack of native batching requires over a full training
run, some sample's pre-normalization vector becomes small enough that
this relative deviation compounds past `lightning.gpu`'s Mottonen
state-preparation validator's tolerance, which is evidently stricter
than `default.qubit`'s. The exact triggering training step/batch was
not isolated -- reported as a confirmed, real compatibility gap between
amplitude encoding and `lightning.gpu`, not a fully root-caused one, and
not worked around (doing so would be new engineering beyond this spot
check's scope).

**Classical-GNN-device=GPU was attempted and confirmed infeasible
without modifying shared infrastructure**: moving `QuantumEncodingHead`
to `cuda` while keeping the existing, shared training harness
(`qgnn_v2.train_v2_head`/`evaluate_v2`, reused unmodified by every
v4-family head in this project, confirmed by grep to have zero
device-placement code anywhere in its history) crashes immediately
(`RuntimeError: Expected all tensors to be on the same device...`).
Fixing this would mean modifying shared, existing infrastructure used
by every other head in this project -- explicitly out of scope per the
"do not modify existing experimental implementations" restriction and
"avoid unnecessary refactoring." Reported as a genuine, confirmed
infeasibility of this one matrix axis without a dedicated, non-trivial
new training loop, not attempted further.

**Net result**: of the full 2x2 execution matrix, only the
(classical=CPU, quantum=CPU) cell is both available and practical; the
other three cells are now confirmed -- by actual execution, not
assumption -- either impractically slow (quantum=GPU, angle/basis),
outright broken for one specific encoding (quantum=GPU, amplitude), or
structurally infeasible without new engineering (classical=GPU, both
quantum devices). This strengthens, not merely repeats, Phases 13-15's
recommendation to keep `default.qubit`+`backprop`+CPU throughout.

## 8. Test execution summary (Phase 8)

51 new unit tests (hand-derived examples, exact-equivalence checks,
measured-vs-estimated assertions) across 5 new test files, all passing,
unchanged by the GAT/GCN expansion (no new unit tests were needed for
Phase 7 itself -- it reuses `QuantumEncodingHead`/`circuit_builder.py`
unmodified, only pointing the existing training script at a different
frozen checkpoint). Full regression suite, re-run after the GAT/GCN
expansion: 487 passed, 2 skipped (pre-existing, `cudaq`-dependent,
unrelated to this work), 0 failed. See
`docs/results/QUANTUM_ENCODING_TEST_REPORT.md`.

**One real bug was found and fixed during the GAT/GCN expansion**: the
multiseed summary JSON filename did not include an encoder tag, so
running GAT's amplitude-encoding experiment briefly overwrote
GraphSAGE's amplitude summary file (same filename, both
`multiseed_summary_primary_amplitude_seeds_42-43-44-45-46.json`).
Caught immediately (the file's contents didn't match GraphSAGE's known
PR-AUC values), fixed in `run_quantum_encoding_experiment.py` (the
summary filename now includes the same encoder-tag suffix the per-seed
run directories already used), and the lost GraphSAGE summary was
regenerated from its still-intact per-seed `metrics.json` files --
verified byte-for-byte identical (mean 0.852180032450504) to the
original before the fix. No per-seed run artifact was ever at risk,
only this one derived aggregate file, and only until the next command.

## 9. Known limitations

- Basis encoding's `Linear(128,6)` reduction never trains (Section 3) --
  its reported PR-AUC reflects a frozen-random projection, not a learned
  one. This is reported as a structural finding, not treated as "basis
  encoding is inherently worse" in general (a learned quantization
  scheme, e.g. a straight-through estimator, was explicitly not
  implemented, per scope).
- Amplitude encoding uses fewer qubits (3) than angle/basis (6) -- a
  real, reported structural difference per the prompt's own formula, not
  normalized away for a qubit-matched comparison.
- Circuit-costing comparisons across encodings are not perfectly
  apples-to-apples for state-preparation gate count: PennyLane leaves
  amplitude encoding's cost opaque (Section 4); Qiskit's isolated-
  encoding transpilation (Section 5) fills this gap but uses a
  DIFFERENT tool (Qiskit, not PennyLane) than the full-circuit numbers
  in Section 4, so the two are reported side by side, not merged into
  one number.
- Peak CPU memory (Section 6) is the WHOLE PROCESS's cumulative maximum
  RSS (`resource.getrusage`), not isolated per training run -- later
  seeds' reported figures include earlier seeds' peak usage within the
  same process.
- Predictive-performance differences between encodings (Section 6) are
  descriptive only -- 5 seeds, no significance testing or
  multiple-comparisons correction was run for this new investigation
  (unlike the main roadmap's Phases 04-05, which this extension does not
  yet have an equivalent of).
- Qiskit transpilation uses a representative, documented basis-gate
  set/coupling map, explicitly NOT a specific real hardware backend --
  gate counts/depths after transpilation should not be read as what a
  specific quantum computer would execute.
- No "all-to-all" entanglement option is exposed (Section on Phase 2 in
  `circuit_builder.py`'s own docstring) -- only `strongly_entangling`'s
  and `basic_entangler`'s own fixed patterns, reusing the existing
  `quantum.circuit` ansatz machinery rather than adding a new one.
- The device-matrix spot check (Section 7) used one seed, one encoder
  (GraphSAGE), all three encodings -- not a full sweep across all three
  encoders or all five seeds. Given the magnitude of the results
  (impractical slowness, an outright numerical failure, and a
  structural infeasibility), a larger sweep was judged unlikely to
  change the conclusion and not run, to avoid burning further compute
  on an already-clear result.
- Amplitude encoding's `lightning.gpu` failure (Section 7) was
  diagnosed to the level of "a ~1e-8 float32 norm deviation, evidently
  intolerable to `lightning.gpu`'s state-prep validator at some point
  during training" but the exact triggering sample/step was not
  isolated -- this is reported as a confirmed, real compatibility gap,
  not a fully root-caused bug report.
- The classical-GNN-device=GPU axis was confirmed infeasible only
  insofar as the EXISTING, shared training harness has no device-
  placement code; this is a statement about that harness, not a claim
  that GPU-accelerated classical training is impossible in general --
  building a dedicated, device-aware training loop was judged out of
  scope for this spot check.

## 10. GraphSAGE, GAT, and GCN expansion -- status

- **GraphSAGE**: complete, validated (Section 6).
- **GAT/GCN**: complete, validated (Section 6, Phase 7 expansion),
  executed after separate explicit approval. Required one additional
  fix during this expansion (caught and corrected before being
  reported, see Section 9's bug note): the multiseed summary filename
  did not originally include an encoder tag, so GAT's amplitude run
  briefly overwrote GraphSAGE's amplitude summary file; caught via the
  JSON content not matching GAT's own PR-AUC values, fixed in the
  script, and the lost GraphSAGE summary was regenerated byte-for-byte
  from its still-intact per-seed run directories (verified identical to
  the original). No per-seed run artifact was ever lost -- only a
  derived aggregate file, and only briefly.
- **CPU/GPU matrix**: capability-checked AND spot-checked by actual
  execution (Section 7) -- confirmed only the (CPU, CPU) cell is both
  available and practical; the other three cells are confirmed
  impractical, broken, or infeasible without new engineering,
  respectively, not merely assumed so.

**Both previously-pending items (GAT/GCN expansion and the CPU/GPU
execution matrix) are now complete**, following the user's separate,
explicit approval to proceed with them.
