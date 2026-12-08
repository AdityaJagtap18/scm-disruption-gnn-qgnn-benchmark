# Phase A: Repository Audit for qBraid Integration Feasibility Evaluation

Master prompt: "qBraid Integration & Feasibility Evaluation for Hybrid
QGNN" (`docs/qbraid/` series). Phase A only — inspection and
documentation. **No qBraid package was installed, no cloud job was
executed, no model or experiment code was modified, and no
benchmarking was run to produce this document.** Every fact below was
read directly from the repository as it exists on the `cudaq-integration`
branch on 2026-11-23; nothing is inferred or assumed.

---

## 1. Why two things look relevant and which one is "the" QGNN

This repository contains **two separate, non-interacting quantum
implementations**. Only one of them is the "existing hybrid QGNN" the
qBraid master prompt means (it explicitly names angle + amplitude
encoding as the primary encodings, frozen 128-dim embeddings, and a
`Linear(128,6) -> pi*tanh -> circuit -> Linear(6,1)` head, which matches
one of these and not the other):

| Package | Encodings | Status |
|---|---|---|
| `src/scm_dataset/modeling/quantum/` (`circuit.py`, `heads.py`, `model.py`, `train.py`) | Angle only (`AngleEmbedding`, RY) | QGNN-v4's original implementation (PENNYLANE_QGNN_IMPLEMENTATION_PLAN.md). Still the one used for the primary 30-seed angle-encoding runs and for every ansatz/init/stability ablation (Phases 1–4 of the QGNN-v4 roadmap). |
| `src/scm_dataset/modeling/quantum_encoding/` (`encodings.py`, `circuit_builder.py`, `heads.py`, `costing.py`, `transpilation.py`, `execution_matrix.py`) | Angle, amplitude, basis | **A later, purely-additive extension** ("Quantum Encoding, Circuit Costing & Transpilation") that added amplitude and basis encoding as new, separately-identifiable alternatives. **This is the module the qBraid master prompt's "primary encodings: angle, amplitude" and the GAT+amplitude 0.889 PR-AUC result actually come from.** |

A third, older generation (`qgnn.py`, `qgnn_v2.py`, `qgnn_v2_reupload.py`,
`qgnn_v3.py`) implements v1–v3 QGNN variants with a hand-rolled ansatz
(manually-created `nn.Parameter`, not PennyLane's `StronglyEntanglingLayers`).
These are superseded by v4 and are **not** in scope for qBraid porting —
mentioned here only so they are not confused with the primary circuits
during Phase B/D.

**Conclusion for this audit: the circuits to port in Phase D are the two
defined in `quantum_encoding/circuit_builder.py::build_encoding_quantum_layer`
(`encoding_type="angle"` and `encoding_type="amplitude"`)**, not
`quantum/circuit.py::build_quantum_layer`. The two modules share the
same ansatz-building blocks (`quantum_encoding/circuit_builder.py` imports
`ANSATZ_BUILDERS` directly from `quantum/circuit.py` — not reimplemented)
and the same observable convention, so citing either file for the
*variational* circuit definition is accurate; the *encoding* step itself
only exists in `quantum_encoding/`.

---

## 2. Circuit specifications

Both circuits are built by [`circuit_builder.build_encoding_quantum_layer`](../../src/scm_dataset/modeling/quantum_encoding/circuit_builder.py:76), structured as:

```
reduced features -> [encoding step] -> StronglyEntanglingLayers(n_layers=2) -> [PauliZ(i) for i in range(n_qubits)]
```

### 2.1 Angle encoding (`encoding_type="angle"`)

- Qubits: **6** (`N_REDUCED_FEATURES`, [encodings.py:34](../../src/scm_dataset/modeling/quantum_encoding/encodings.py:34))
- Encoding gate: `qml.AngleEmbedding(inputs, wires=range(6), rotation="Y")` — one `RY(angle_i)` per qubit, no entanglement in the encoding step itself ([circuit_builder.py:106](../../src/scm_dataset/modeling/quantum_encoding/circuit_builder.py:106))
- Classical pre-processing of the angle (in [`QuantumEncodingHead.encode`](../../src/scm_dataset/modeling/quantum_encoding/heads.py:57)): `angle = pi * tanh(Linear(128, 6)(h))` — bounds every angle to `(-pi, pi)`
- Ansatz: `qml.StronglyEntanglingLayers`, `n_layers=2`, weight shape `(2, 6, 3)` = 36 parameters (3 rotation angles per qubit per layer, plus PennyLane's own range-parameterized CNOT/CZ entangling pattern — fixed, not parameterized)
- Device: `default.qubit`; `diff_method="backprop"`; `interface="torch"`
- Measurement: `[qml.expval(qml.PauliZ(i)) for i in range(6)]` — 6 real-valued outputs
- Wrapped as `qml.qnn.TorchLayer` — an ordinary `nn.Module`, so `.parameters()` includes the 36 ansatz weights automatically

### 2.2 Amplitude encoding (`encoding_type="amplitude"`)

- Qubits: **3** (`AMPLITUDE_ENCODING_N_QUBITS = ceil(log2(6)) = 3`, [encodings.py:39](../../src/scm_dataset/modeling/quantum_encoding/encodings.py:39)) — fewer than angle encoding by construction, not a tunable choice
- Encoding gate: `qml.AmplitudeEmbedding(features, wires=[0,1,2], pad_with=0.0, normalize=False)` ([encodings.py:124](../../src/scm_dataset/modeling/quantum_encoding/encodings.py:124)) — the 6-dim reduced vector is zero-padded to 8 = 2³ amplitude slots
- Classical pre-processing (**caller's responsibility, not the circuit's** — kept as an independently-testable step): L2-normalization in float64, with an explicit zero-vector fallback to the uniform-amplitude state `[1/sqrt(6), ...]` when `||x|| < 1e-12` ([`l2_normalize_for_amplitude_encoding`](../../src/scm_dataset/modeling/quantum_encoding/encodings.py:60))
- Ansatz: same `StronglyEntanglingLayers` builder, `n_layers=2`, weight shape `(2, 3, 3)` = 18 parameters — on 3 qubits instead of 6
- Device/diff_method/interface: identical to angle (`default.qubit`, `backprop`, `torch`)
- Measurement: `[qml.expval(qml.PauliZ(i)) for i in range(3)]` — 3 real-valued outputs

### 2.3 Basis encoding (exists, out of scope per master prompt)

A third encoding (`RX(pi*bit)` per qubit, 6 qubits, hard-threshold
quantization) also lives in this module. It has a **documented,
confirmed-by-test gradient dead zone**: the `Linear(128,6)` reduce layer
never receives gradient for this encoding (`x > 0` has zero derivative
almost everywhere), so only the circuit weights and output layer train
([encodings.py:140](../../src/scm_dataset/modeling/quantum_encoding/encodings.py:140)). Flagged here only because it is a real property of this
module a reader might otherwise assume applies to angle/amplitude too —
it does not. Per the master prompt's own instruction, basis encoding is
**not** a Phase D/E/F porting target.

---

## 3. Input/output dimensions and parameter counts

```
Frozen GraphSAGE-Full supplier embedding  [batch, 128]
        |  Linear(128, 6)                           <- trainable "reduce" bottleneck, SAME width for angle/amplitude
        v
   reduced features  [batch, 6]
        |  encoding-specific transform (tanh*pi for angle, L2-normalize for amplitude)
        v
   quantum circuit (TorchLayer)  [batch, 6] -> [batch, n_qubits]
        |  Linear(n_qubits, 1)                      <- trainable "out" layer
        v
   raw logit  [batch]                                <- BCEWithLogitsLoss, no sigmoid
```

Measured parameter counts (from [`PARAMETER_COUNT_REPORT.csv`](../results/qgnn_research_validation/PARAMETER_COUNT_REPORT.csv), produced by the existing research-validation pipeline, not recomputed here):

| Model | `reduce` (Linear 128→n) | circuit (`core`) | `out` (Linear n→1) | **Total trainable** |
|---|---:|---:|---:|---:|
| `angle_quantum` | 774 (128×6+6) | 36 | 7 | **817** |
| `amplitude_quantum` | 774 (128×6+6) | 18 | 4 | **796** |

Note `reduce` is identical in parameter count for both encodings (both
reduce 128→6 before the encoding-specific step) — only the circuit
(`core`) and output layer differ, because amplitude's circuit runs on 3
qubits instead of 6.

**Differentiation requirement, precisely**: for angle encoding, gradients
must be computable with respect to **42 real parameters per sample**: 6
encoded input angles + 36 ansatz weights (confirmed directly in the
prior CUDA-Q investigation: [`GRADIENT_BRIDGE_VALIDATION.md`](../cudaq/GRADIENT_BRIDGE_VALIDATION.md:61) — "840 for 10 samples = exactly 84 per sample = exactly 2 x 42 parameters"). For amplitude encoding the
equivalent count is 3 encoded amplitudes-worth-of-gradient (amplitude
encoding's gradient w.r.t. the *input* is more involved since
`AmplitudeEmbedding` is a nonlinear/normalizing map, not a per-qubit
rotation — not independently re-derived in this audit; flagged as a
Phase F question) + 18 ansatz weights.

---

## 4. Batch sizes and training configuration

From [`quantum/train.py::train_v4_head_with_diagnostics`](../../src/scm_dataset/modeling/quantum/train.py:88) (the loop every real QGNN-v4/quantum-encoding run in this
repo actually uses) and [`configs/qgnn_v4.yaml`](../../configs/qgnn_v4.yaml):

| Setting | Value |
|---|---|
| Default training `batch_size` | **2048** (full-batch chunks; the master prompt's "2,048" benchmark batch size matches this, not an arbitrary round number) |
| Optimizer | `torch.optim.Adam`, `lr=0.001`, `weight_decay=0.0001` |
| Loss | `BCEWithLogitsLoss` with balanced class weighting (`pos_weight` computed from the train split) |
| Max epochs | 100 (`cfg.training.epochs`) |
| Early stopping | patience 10, monitored on validation PR-AUC |
| Dataset | `scm_v1_black_swan_seed43`, temporal split 70/15/15 → **18,600 / 4,500 / 3,600** rows (train/val/test), per [`QUANTUM_ENCODING_CIRCUIT_COSTING_REPORT.md`](../results/QUANTUM_ENCODING_CIRCUIT_COSTING_REPORT.md) |
| Steps/epoch at batch=2048 | `ceil(18600/2048) = 10` |
| A real primary-split run's actual epoch count | 45 (early-stopped), per `experiments/qgnn_v4/20260914T142100Z_primary_quantum_seed42/run_metadata.json` (cited in [`PREDICTIVE_EXPERIMENT_PROTOCOL.md`](../cudaq/PREDICTIVE_EXPERIMENT_PROTOCOL.md)) → ≈450 optimizer steps total for one seed |
| Measured wall-clock for that run | **26.4 seconds, the entire training run**, on PennyLane `default.qubit`+backprop, CPU |

This 26.4-second, 450-step, batch-2048 number is the benchmark any
qBraid-backed training path must be compared against — not a
single-circuit microbenchmark.

---

## 5. Existing benchmark baselines (already measured — reuse, do not re-derive)

From `experiments/cudaq/results/benchmark_batch_sweep.csv`, cited
verbatim in [`docs/cudaq/FINAL_COMPARISON.md`](../cudaq/FINAL_COMPARISON.md), forward-pass throughput (circuit
executions/second) at batch=256, this project's actual circuit configs:

| Backend | Angle (6-qubit) | Native amplitude (3-qubit) | Native batching? |
|---|---:|---:|---|
| PennyLane `default.qubit`+backprop (**this project's real config**) | 38,681/s | 114,298/s | Yes — tensor broadcasting |
| PennyLane `lightning.gpu`+adjoint (secondary; real `backprop` config fails outright on this device) | 93.5/s | 173.9/s | No (observed) |
| CUDA-Q `qpp-cpu` | 21.8/s | 15.9/s | No — serial Python loop |
| CUDA-Q `nvidia` (GPU) | 1,064.2/s | 523.7/s | No — serial Python loop |

Full end-to-end training-step cost (CUDA-Q `nvidia`, batch=2048,
measured not extrapolated, [`PREDICTIVE_EXPERIMENT_PROTOCOL.md` §7](../cudaq/PREDICTIVE_EXPERIMENT_PROTOCOL.md)): **159.8 s for one optimizer step**
(forward: 2,048 circuit evals; backward: 172,032 evals = 2,048 × 84
parameter-shift evaluations). Extrapolated full-run cost: **~20–44
GPU-hours per seed per architecture**, vs. PennyLane's measured 26.4 s
for the whole run — a ~2,700×–6,050× slowdown. Root causes identified:
(1) no native batch broadcasting, (2) no backprop/adjoint gradient for
kernel parameters, only 2-evaluations-per-parameter parameter-shift.

**These two root causes are exactly what Phase B must check for qBraid,
independently — not assumed to be shared or absent.**

---

## 6. Existing best result (reference only — do not modify, overwrite, or reproduce incorrectly)

From the completed `docs/results/qgnn_research_validation/` effort
(30 seeds, 42–71, Holm-corrected statistics), GAT + amplitude encoding
is this project's best configuration to date:

| Metric | Value |
|---|---:|
| PR-AUC | 0.889 |
| ROC-AUC | 0.989 |
| MCC | 0.745 |
| F1 | 0.647 |
| Specificity | 0.970 |
| Brier score | 0.107 |

These are PennyLane results. A qBraid pilot (Phase G, if reached) would
be compared *against* this number, never merged with it or presented as
a qBraid-native result.

---

## 7. Frozen embedding generation and integration points

- Frozen encoder loading: [`graph_embedding_reduction.load_frozen_encoder`](../../src/scm_dataset/modeling/graph_embedding_reduction.py:36) — loads an existing `hetero_graphsage`/GAT/GCN checkpoint, calls `.eval()`, sets `requires_grad_(False)` on every parameter. No gradient ever reaches the graph encoder.
- Embedding extraction: [`extract_supplier_embeddings`](../../src/scm_dataset/modeling/graph_embedding_reduction.py:84) — runs under `torch.no_grad()`, returns a `(supplier_id, time)`-indexed DataFrame of 128-dim embeddings (`hidden_dim=128`, `num_layers=2`, the frozen `hetero_graphsage` config).
- **The natural integration point for a qBraid-backed circuit is [`QuantumEncodingHead`](../../src/scm_dataset/modeling/quantum_encoding/heads.py:34)**, specifically the object returned by [`build_encoding_quantum_layer`](../../src/scm_dataset/modeling/quantum_encoding/circuit_builder.py:76): it is consumed purely as an `nn.Module` mapping `[batch, 6]` (angle) or `[batch, 6]` pre-normalization (amplitude) to `[batch, n_qubits]`. A qBraid port that reproduces this exact `nn.Module` contract (forward signature, output shape, and `.parameters()` exposing trainable weights to the outer `Adam` optimizer) would not require any change to `heads.py`, `train.py`, or any run script.
- Everything upstream (frozen encoder, embedding extraction, dataset loading, train/val/test split, evaluation metrics) is encoding/backend-agnostic and must **not** be touched by a qBraid port, per the master prompt's own integrity rules.

---

## 8. Dependencies and environment constraints

### 8.1 Main project environment (quantum training — must not be modified)

From [`pyproject.toml`](../../pyproject.toml) and the most recent live
audit ([`docs/cudaq/ENVIRONMENT_AUDIT.md`](../cudaq/ENVIRONMENT_AUDIT.md), 2026-11-23 — re-verify in Phase C rather than trusting this as current, since hardware/drivers have already changed once mid-project):

| Component | Value |
|---|---|
| Python | 3.12.3 |
| torch | 2.14.0+cu130 |
| pennylane | 0.45.1 |
| pennylane-lightning | 0.45.0 |
| pennylane-lightning-gpu | 0.45.0 |
| torch-geometric | 2.8.0.post1 |
| qiskit / qiskit-aer | 2.6.2 / 0.18.4 (CPU build) — **optional `quantum_encoding` extra, used only for circuit costing/transpilation metrics, never to train or execute the actual model** |
| CPU | Intel Core i7-14700K (20C/28T) |
| RAM | 31 GiB |
| GPU | NVIDIA GeForce RTX 5060 Ti, 16,311 MiB VRAM, compute capability 12.0 (Blackwell) |
| NVIDIA driver / CUDA runtime | 580.167.08 / 13.0 (driver-reported) |
| CUDA toolkit (`nvcc`) | 12.8 |
| OS | Ubuntu 24.04.3 LTS, kernel 7.0.0-43-generic, glibc 2.39 |

PennyLane and its CUDA/Torch stack live in the single main `.venv` at
the repo root. **qBraid must not be installed there** (master prompt
rule: "never modify the main project virtual environment").

### 8.2 Isolated-environment precedent (template for `experiments/qbraid/`)

Two isolated environments already exist from the CUDA-Q investigation
and are a direct structural precedent for Phase C:

- `experiments/cudaq/.venv` — plain `python3 -m venv`, `cudaq==0.17.0` only, no PyTorch. Scripts: `environment_check.py`, `angle_encoding.py`, `amplitude_encoding.py`, `validate_equivalence.py`, `bench_common.py`, `benchmark_cpu.py`, `benchmark_gpu.py`, `benchmark_batch.py` — a reusable layout for `experiments/qbraid/`'s equivalent files.
- A second copy of that venv had CPU-only `torch==2.15.0+cpu` added specifically to build the PyTorch-autograd bridge (`experiments/cudaq_predictive/`) — confirming the pattern "isolated venv, add only what's needed for the specific sub-phase, never touch the main venv."

### 8.3 An unresolved observation worth flagging for Phase B

`experiments/cudaq/results/environment_check.json`'s own
`cudaq.get_targets()` listing (captured during the CUDA-Q audit,
unrelated to this qBraid evaluation at the time) includes a target
literally named **`"qbraid"`** alongside `nvidia`, `qpp-cpu`,
`ionq`, `braket`, etc. This means **CUDA-Q 0.17.0 itself ships a qBraid
execution target**. Phase B must determine explicitly whether:
(a) this is the same qBraid platform this master prompt is evaluating
(the qBraid SDK/job-submission layer, likely Qiskit/cirq/braket-circuit
based) or an unrelated internal CUDA-Q target name, and
(b) if qBraid is reachable *through* CUDA-Q's own target mechanism, it
would inherit CUDA-Q's already-confirmed blockers (no native batch
broadcasting, no backprop-compatible gradient) rather than solve them,
since the *CUDA-Q kernel/execution layer* — not the target — is what
imposes those limitations.
This is not resolved by anything in this audit; it is a first question
for Phase B, not an assumption to carry forward.

---

## 9. Potential compatibility issues to carry into Phase B (derived from this project's own CUDA-Q lessons, not assumed to apply)

1. **Native batch broadcasting.** PennyLane's `default.qubit` batches
   the full `[2048, 6]` input tensor in one call; this is the single
   largest factor in its throughput advantage (155× from batch=1 to
   batch=256 alone, per `FINAL_COMPARISON.md` §5). If qBraid's execution
   interface requires one circuit submission per sample (as CUDA-Q
   does), the same order-of-magnitude slowdown should be expected
   regardless of GPU/cloud backend speed — verify explicitly, do not
   assume otherwise.
2. **Differentiation path.** `diff_method="backprop"` on `default.qubit`
   differentiates the whole circuit analytically through PyTorch's own
   autograd graph, at effectively the cost of one extra forward-shaped
   pass. CUDA-Q's only gradient path (`ParameterShift`) costs 2
   evaluations per parameter per sample with no PyTorch integration —
   confirmed the project's single largest root cause of infeasibility.
   Phase B must determine whether qBraid exposes anything equivalent to
   backprop/adjoint-through-statevector with native PyTorch autograd
   integration, or only a parameter-shift/finite-difference estimator.
3. **GPU is not automatically faster at this circuit scale.** Both
   CUDA-Q `nvidia` and PennyLane `lightning.gpu` were *slower* than
   PennyLane CPU `default.qubit`+backprop for 3–6 qubit circuits (GPU
   utilization 2–10%/≤36% — far too small a circuit to occupy a modern
   GPU; dispatch overhead dominates). Any qBraid GPU or remote-GPU
   (e.g., GH200) backend should be expected to face the same ceiling,
   and remote/network dispatch latency could make it worse, not better.
4. **Remote/cloud execution latency is a new risk this audit cannot
   assess from static inspection.** Unlike CUDA-Q (purely local), qBraid
   is a platform with hosted/cloud execution options; Phase B's
   "synchronous or asynchronous," "cloud execution overhead," and
   "cost" columns are not optional detail — for 2,048-sample batches at
   10 steps/epoch, any nontrivial per-call network round-trip would
   dominate over actual circuit execution time at this circuit scale.
5. **Amplitude encoding's current speed advantage is fragile to
   constant-per-call overhead.** Amplitude (3 qubits, native) is
   *faster* than angle (6 qubits) on every PennyLane benchmark measured
   in this project, and Stage 4 of the research-validation effort
   proved this is specifically because of its smaller native qubit
   count (padding it to 6 qubits made it 5–8× *more* expensive with no
   accuracy gain — `QUANTUM_RESOURCE_COMPARISON.md`). Any qBraid-side
   overhead that is roughly constant per circuit call (job
   serialization, queueing, compilation) rather than proportional to
   qubit count would erode or reverse this advantage — a specific,
   falsifiable thing for Phase E to measure, not assume either way.

---

## 10. Files inventory (all paths referenced above, for Phase B/C/D/E/F/G to cite directly)

| Purpose | Path |
|---|---|
| Primary circuit construction (angle + amplitude) | [`src/scm_dataset/modeling/quantum_encoding/circuit_builder.py`](../../src/scm_dataset/modeling/quantum_encoding/circuit_builder.py) |
| Encoding-specific pre/post-processing | [`src/scm_dataset/modeling/quantum_encoding/encodings.py`](../../src/scm_dataset/modeling/quantum_encoding/encodings.py) |
| Quantum head (`QuantumEncodingHead`) | [`src/scm_dataset/modeling/quantum_encoding/heads.py`](../../src/scm_dataset/modeling/quantum_encoding/heads.py) |
| Circuit costing (`qml.specs`-based) | [`src/scm_dataset/modeling/quantum_encoding/costing.py`](../../src/scm_dataset/modeling/quantum_encoding/costing.py) |
| Qiskit transpilation (costing only, never training) | [`src/scm_dataset/modeling/quantum_encoding/transpilation.py`](../../src/scm_dataset/modeling/quantum_encoding/transpilation.py) |
| Backend/device capability probe | [`src/scm_dataset/modeling/quantum_encoding/execution_matrix.py`](../../src/scm_dataset/modeling/quantum_encoding/execution_matrix.py) |
| Original QGNN-v4 angle-only circuit/ansatz builder (shared `ANSATZ_BUILDERS`) | [`src/scm_dataset/modeling/quantum/circuit.py`](../../src/scm_dataset/modeling/quantum/circuit.py) |
| Original QGNN-v4 heads (`HybridQuantumHead` family) | [`src/scm_dataset/modeling/quantum/heads.py`](../../src/scm_dataset/modeling/quantum/heads.py) |
| Instrumented training loop (batch size, optimizer, early stopping) | [`src/scm_dataset/modeling/quantum/train.py`](../../src/scm_dataset/modeling/quantum/train.py) |
| Frozen encoder loading / embedding extraction | [`src/scm_dataset/modeling/graph_embedding_reduction.py`](../../src/scm_dataset/modeling/graph_embedding_reduction.py) |
| Quantum-encoding experiment runner (angle/amplitude/basis training) | [`scripts/run_quantum_encoding_experiment.py`](../../scripts/run_quantum_encoding_experiment.py) |
| QGNN-v4 experiment runner | [`scripts/run_qgnn_v4_experiment.py`](../../scripts/run_qgnn_v4_experiment.py) |
| Primary dataset/encoder config | [`configs/qgnn_v4.yaml`](../../configs/qgnn_v4.yaml), [`configs/quantum_encoding_v1.yaml`](../../configs/quantum_encoding_v1.yaml) |
| Parameter counts (measured) | [`docs/results/qgnn_research_validation/PARAMETER_COUNT_REPORT.csv`](../results/qgnn_research_validation/PARAMETER_COUNT_REPORT.csv) |
| Best-configuration final results | [`docs/results/qgnn_research_validation/QGNN_RESEARCH_VALIDATION_MASTER_SUMMARY.md`](../results/qgnn_research_validation/QGNN_RESEARCH_VALIDATION_MASTER_SUMMARY.md) |
| PennyLane-vs-CUDA-Q benchmark data | `experiments/cudaq/results/benchmark_batch_sweep.csv` (gitignored working tree; referenced by `docs/cudaq/FINAL_COMPARISON.md`) |
| CUDA-Q environment/capability audit (methodology precedent for Phase B/C) | [`docs/cudaq/ENVIRONMENT_AUDIT.md`](../cudaq/ENVIRONMENT_AUDIT.md) |
| CUDA-Q gradient-bridge validation (methodology precedent for Phase F) | [`docs/cudaq/GRADIENT_BRIDGE_VALIDATION.md`](../cudaq/GRADIENT_BRIDGE_VALIDATION.md) |
| CUDA-Q final predictive evaluation (methodology precedent for Phase G and the Outcome framework) | [`docs/cudaq/FINAL_PREDICTIVE_EVALUATION.md`](../cudaq/FINAL_PREDICTIVE_EVALUATION.md) (uncommitted in the working tree as of this audit — read as-is, not assumed finalized/merged) |
| Tests covering the angle/amplitude/basis encodings | `tests/test_quantum_encoding_amplitude.py`, `tests/test_quantum_encoding_basis.py`, `tests/test_quantum_encoding_circuit_and_heads.py`, `tests/test_quantum_encoding_costing_and_transpilation.py`, `tests/test_quantum_encoding_execution_matrix.py` |

---

## 11. Unresolved questions for Phase B

1. Is "qBraid" in this master prompt the qBraid-SDK/job-submission
   platform (`qbraid` PyPI package, `docs.qbraid.com`), or does it
   relate to the `"qbraid"` target already visible inside this
   machine's installed CUDA-Q 0.17.0 (Section 8.3)? Needs a direct
   answer before Phase C environment setup.
2. Does qBraid expose any simulator with native tensor/batch
   broadcasting (the single factor that makes PennyLane's CPU backend
   ~150× faster at batch=256 than at batch=1), or does every qBraid
   backend require a per-sample loop like CUDA-Q does?
3. Does qBraid offer a backprop-equivalent (exact, through-statevector)
   differentiation path with native PyTorch autograd integration
   (`qml.qnn.TorchLayer`'s role), or only parameter-shift/finite-
   difference estimators (CUDA-Q's limitation)?
4. Is qBraid's GPU access local (this machine's RTX 5060 Ti) or remote
   (e.g., hosted GH200 instances)? The master prompt explicitly warns
   not to conflate these — Phase C must determine which applies before
   any benchmark number is reported as "GPU performance" without
   qualification.

---

## 12. GO/NO-GO recommendation

**GO for Phase B** (qBraid SDK and backend capability investigation),
with no code changes and no installation yet. This audit found:

- A clean, well-isolated integration point (`QuantumEncodingHead` /
  `build_encoding_quantum_layer`) that a qBraid-backed circuit could
  slot into without touching training, evaluation, or data code.
- Two fully-specified, small circuits (6-qubit angle, 3-qubit
  amplitude, 36/18 variational parameters) with exact gate sequences,
  parameter counts, and a precise differentiation cost (42/84
  parameter-shift evaluations per sample for angle) already measured
  against PennyLane, CUDA-Q CPU, and CUDA-Q GPU.
- A fully-worked precedent (the CUDA-Q investigation, Phases 1–7 plus
  the newer, uncommitted Predictive Evaluation Phases A–G) for exactly
  this kind of audit → capability-matrix → isolated-install →
  numerical-validation → benchmark → gradient-validation → pilot
  structure, including the specific failure modes (no native batching,
  no PyTorch-integrated exact gradient, GPU not helpful at this circuit
  scale) that Phase B must check for qBraid independently rather than
  assume either way.
- One concrete, unresolved question (Section 8.3 / 11.1) that should be
  the first thing Phase B settles, since it changes what "installing
  qBraid" even means in this environment.

No blocker to proceeding was found. Proceeding to Phase B requires
explicit approval, per the master prompt's own phase-gate protocol.
