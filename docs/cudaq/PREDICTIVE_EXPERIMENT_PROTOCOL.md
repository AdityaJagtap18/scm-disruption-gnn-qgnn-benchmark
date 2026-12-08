# CUDA-Q vs PennyLane: Predictive-Performance Experiment Protocol

Status: **Investigation complete through Phase G** (Phases D and E
deliberately skipped per Phase C's measured result — see Section 7). Final
recommendation: [`FINAL_PREDICTIVE_EVALUATION.md`](FINAL_PREDICTIVE_EVALUATION.md).
Phase F results: [`PREDICTIVE_PERFORMANCE_RESULTS.md`](PREDICTIVE_PERFORMANCE_RESULTS.md) /
[`STATISTICAL_COMPARISON.md`](STATISTICAL_COMPARISON.md). Phase B results:
[`GRADIENT_BRIDGE_VALIDATION.md`](GRADIENT_BRIDGE_VALIDATION.md).

Companion script: [`experiments/cudaq_predictive/audit_existing_pipeline.py`](../../experiments/cudaq_predictive/audit_existing_pipeline.py)
(read-only; re-run any time to re-verify the facts below against the current
repository state; writes `experiments/cudaq_predictive/results/phaseA_audit_report.json`).

## 1. Source-of-truth pipeline (what the new work must reuse, not reinvent)

**Primary architecture — QGNN-v4**, `src/scm_dataset/modeling/quantum/{circuit.py,heads.py,model.py,train.py}`,
driven by `scripts/run_qgnn_v4_experiment.py` + `configs/qgnn_v4.yaml`. Earlier
`qgnn.py`/`qgnn_v2.py`/`qgnn_v2_reupload.py`/`qgnn_v3.py` are frozen prior
iterations — not the target for new work. A second, newer package
`src/scm_dataset/modeling/quantum_encoding/*` (config `quantum_encoding_v1.yaml`)
adds the amplitude/basis encoding variants on top of the same frozen embeddings.

- **Circuit** (`quantum/heads.py:30-66,154-330`): frozen 128-dim GraphSAGE/GAT/GCN
  embedding → `Linear(128, n_qubits=6)` → `angle = pi * tanh(...)` →
  `AngleEmbedding(rotation="Y")` → `StronglyEntanglingLayers` (`n_layers=2`) →
  `[qml.expval(PauliZ(i)) ...]` → `Linear(6, 1)` → logit (`BCEWithLogitsLoss`,
  no sigmoid). Amplitude variant (`quantum_encoding/encodings.py:50-124`): same
  `Linear` output L2-normalized → `qml.AmplitudeEmbedding` on `ceil(log2(6))=3`
  qubits. **Device/diff method: `default.qubit`, `diff_method="backprop"`
  everywhere this is the actually-used configuration** — confirmed in both
  configs and `quantum/circuit.py:35-40`.
- **Frozen-embedding generation**: classical encoder trained first, then
  explicitly frozen (`graph_embedding_reduction.py:36-61`,
  `requires_grad_(False)`), embeddings extracted under `torch.no_grad()`. No
  joint/end-to-end training of GNN+quantum head anywhere in this repo.
- **Training**: `torch.optim.Adam` (hardcoded), `BCEWithLogitsLoss(pos_weight=...)`
  with `class_weighting: balanced` (`pos_weight = n_negative/n_positive` on the
  train split), `epochs=100`, `lr=0.001`, `weight_decay=1e-4`,
  `early_stopping_patience=10` on validation PR-AUC, best-state checkpoint
  reload. Classical GNNs batch per time-snapshot (full-graph); QGNN heads batch
  flat `(supplier, time)` rows, `batch_size=2048`.
- **Split**: `src/scm_dataset/benchmark/splits.py` `temporal_split`, pure
  fractional (no seed dependence): `train_frac=0.7`, `val_frac=0.15`,
  `horizon_periods=104` weeks → clean 70/15/15 temporal split.
- **Primary dataset**: `scm_v1_black_swan_seed43` (confirmed in every relevant
  config and hardcoded as `_PRIMARY_DATASET_ID` in `run_graphsage_experiment.py:37`).
- **Thresholding**: validation-only everywhere, confirmed with no exceptions
  across `evaluate.py`/`qgnn.py`/`qgnn_v2.py`. Primary configs use
  `policy: fixed, value: 0.5`.
- **Predictions/manifests**: every run writes `predictions.csv`
  (`supplier_id,time,risk_probability,actual_disruption,split,predicted_disruption`),
  `metrics.json`, `calibration.json`, `run_metadata.json` (seed, config_hash,
  git commit, split counts, `pos_weight`, `software_versions` — **PennyLane
  version is not currently recorded**, confirmed by the audit script; new
  manifests in this investigation must add it).
- **Existing statistical stack** (`significance.py`, `effect_size.py` — paired
  t-test, Wilcoxon, Holm/Bonferroni correction, Cohen's d / Hedges' g, Cliff's
  delta, percentile bootstrap CI, n_boot=10000) must be reused as-is, not
  reimplemented. Results currently in `experiments/significance/phase04_significance_tests.csv`
  and `experiments/effect_sizes/phase05_effect_sizes.csv`.

## 2. Critical finding: the PennyLane side of the 6-way comparison already exists

The audit script's directory scan confirms **30-seed (seed42-71) PennyLane
`default.qubit`+backprop results already exist on disk for all six primary
model x encoding combinations**:

| Architecture | Angle encoding | Amplitude encoding |
|---|---|---|
| GraphSAGE | 30/30 seeds, `experiments/qgnn_v4/*primary_ext_all_quantum_seed*` | 30/30 seeds, `experiments/quantum_encoding/results/*primary_ext_all_amplitude_seed*` |
| GAT | 30/30 seeds, `experiments/qgnn_v4/*gat_primary_ext_all_gat_quantum_seed*` | 30/30 seeds, `experiments/quantum_encoding/results/*primary_ext_all_gat_amplitude_seed*` |
| GCN | 30/30 seeds, `experiments/qgnn_v4/*gcn_primary_ext_all_gcn_quantum_seed*` | 30/30 seeds, `experiments/quantum_encoding/results/*primary_ext_all_gcn_amplitude_seed*` |

Basis encoding only has 5/30 seeds and is independently documented as
structurally broken (hard-threshold quantization → ~zero gradient almost
everywhere, confirmed in `quantum_encoding/encodings.py` and
`tests/test_quantum_encoding_basis.py`) — consistent with the master prompt's
instruction to keep non-primary circuits out of the primary comparison.

**Consequence**: this investigation does **not** need to run any new PennyLane
training. The "PennyLane default.qubit+backprop" arm of the 6x3-framework
comparison is a *read* of existing `predictions.csv`/`metrics.json` files, not
a new experiment. New work is concentrated on the CUDA-Q `qpp-cpu`/`nvidia`
arms (Experiments A and B) and on extending the statistical testing to cover
all six comparisons at the full n=30 (today only one GAT comparison has been
tested at n=30; the rest of `phase04_significance_tests.csv`/`phase05_effect_sizes.csv`
is n=5 — now that n=30 data exists for every arm, the new protocol should
re-run the existing significance/effect-size functions at n=30 throughout,
not silently mix sample sizes across comparisons).

Two gaps to fix before final reporting (confirmed missing by grepping
`metrics.py`/`calibration.py`): **specificity** and **Matthews correlation
coefficient** are not computed anywhere in the existing stack and must be
added (both are trivially derivable from the confusion matrix already saved
per run — no retraining needed, just a new `evaluate_predictions.py` pass over
existing `predictions.csv` files).

## 3. CUDA-Q work already completed (prior session, commits `645069b`..`289479e`)

Fully isolated from `src/scm_dataset/` (own venv, `docs/cudaq/*.md` +
`experiments/cudaq/*` only, zero changes to the modeling package). Summary:

- **Circuits**: angle (6q), native amplitude (3q), controlled-amplitude (6q)
  reimplemented as CUDA-Q kernels, matching the PennyLane circuits above.
- **Numerical validation**: 20 random cases x 3 circuits x 2 targets
  (`qpp-cpu`, `nvidia`) vs. PennyLane — **all pass at 1e-6 tolerance**, max
  deviation 3.1e-7 (ordinary fp rounding). Two real conventions were found and
  corrected: `Rot` decomposition order, and opposite qubit-endianness between
  PennyLane and CUDA-Q for amplitude state prep.
- **CPU/GPU benchmark**: CUDA-Q loses decisively at this circuit scale.
  Batch=256, angle encoding: PennyLane backprop = 38,681 circuits/s vs.
  CUDA-Q `nvidia` = 1,064/s (~36x slower) vs. `qpp-cpu` = 22/s (~1,775x
  slower). Root cause: CUDA-Q 0.17.0 kernel args have no native batch
  broadcasting (`list[list[float]]` raises `RuntimeError`) — every "batch" is
  a serial Python loop over `cudaq.observe`.
- **PyTorch differentiation investigation (directly relevant to Phase B
  below)**: no `TorchLayer` equivalent and no exact adjoint/backprop gradient
  exposed for kernel parameters in CUDA-Q 0.17.0 — only `CentralDifference`,
  `ForwardDifference`, `ParameterShift`, all operating on flat `list[float]`
  parameters with no connection to `torch.autograd`. `ParameterShift` was
  verified directly: exactly 2 circuit evaluations per parameter. **The prior
  session extrapolated** (not measured end-to-end) a training-step cost at
  this project's real batch size (256) of ~21,760 serial circuit evaluations
  — ≈2.2h on `qpp-cpu`, ≈19.6s on `nvidia`, vs. PennyLane's real ≈0.01-0.02s
  for the whole batch — and **explicitly decided not to build a
  `torch.autograd.Function` bridge**, reasoning that building it would "only
  spend further effort confirming a result these numbers already establish."
  `FINAL_COMPARISON.md`'s recommendation: retain PennyLane; do not adopt
  CUDA-Q as an execution backend, unless CUDA-Q later adds native batch
  broadcasting or a PyTorch-autograd-integrated diff path (neither exists in
  0.17.0).

**Why this doesn't close Phase B**: that conclusion is an *extrapolation* from
component-level benchmarks, not a measured end-to-end training step. The
master prompt's feasibility pilot (Phase C below) exists precisely to convert
this into real measured evidence from a small number of actual training
steps — which either confirms the extrapolation with real numbers (likely,
given the magnitude of the gap) or reveals it was wrong. Per master-prompt
rule 10.9 ("never report estimates as measured training results"), the
existing CUDA-Q docs' numbers must continue to be cited as extrapolated, and
Phases B/C must produce a separately labeled, actually-measured number before
any final recommendation is updated.

## 4. Planned phases (master prompt mapping)

Everything below is new work; none of it has been implemented yet.

- **Phase B** — `torch_autograd_bridge.py`: a `torch.autograd.Function`
  wrapping `cudaq.observe` (forward) and `cudaq.gradients.ParameterShift`
  (backward), supporting gradients w.r.t. both circuit weights and the
  `reduce` layer's encoded inputs, preserving gradient flow through the
  classical `Linear` projection and head. `gradient_validation.py`: compare
  against PennyLane on identical inputs/parameters, plus independent
  finite-difference checks, on both `qpp-cpu` and `nvidia` targets (confirming
  the GPU target actually executes, not just accepts the call). Pure
  correctness work — no training.
- **Phase C** — `feasibility_pilot.py`: GraphSAGE+angle, one fixed seed, the
  real primary split, a small number of real training steps through the
  Phase B bridge. Measures and records (not extrapolates): elapsed time,
  circuit-evaluation count, NaN/Inf occurrences, forward-pass numerical
  equivalence, gradient correctness in situ. Produces the real "stop/go" and
  runtime estimate for Phase D, superseding the prior session's extrapolation
  with a measured number of the same order.
- **Phase D** (gated on Phase C's measured result) — `train_controlled.py`:
  full Experiment A, same architecture/loss/split/seeds as the existing
  PennyLane runs (Section 2), new experiment IDs, CUDA-Q `qpp-cpu` and
  `nvidia` as the only new arms (PennyLane arm is read from existing results,
  not retrained).
- **Phase E** — `train_optimized.py`: Experiment B, CUDA-Q-optimized
  configuration search (gradient method, CPU/GPU target, optimizer/LR,
  batching strategy), kept strictly separate from Phase D's results per
  master-prompt rule 10.8.
- **Phase F** — `evaluate_predictions.py` (adds specificity/MCC to the
  existing metrics stack, applied uniformly to old PennyLane and new CUDA-Q
  predictions) + `statistical_analysis.py` (reuses `significance.py`/
  `effect_size.py` at n=30 throughout, paired by seed, Holm-corrected).
- **Phase G** — `FINAL_PREDICTIVE_EVALUATION.md`: framework recommendation,
  explicitly separating predictive performance, training efficiency, inference
  efficiency, numerical equivalence, gradient correctness, and framework
  limitations, per the master prompt's final-question structure.

## 5. Experimental integrity (reiterated from the master prompt)

New experiment IDs/output directories only (`experiments/cudaq_predictive/results/...`);
`experiments/qgnn_v4/`, `experiments/quantum_encoding/`, `experiments/classical_gnn/`,
`experiments/significance/`, `experiments/effect_sizes/` are read, never
overwritten. Same dataset (`scm_v1_black_swan_seed43`) and split manifests for
every paired comparison. Package versions (including PennyLane, now also
recorded) and hardware recorded per run. Failed/incomplete runs recorded, not
discarded. Phase D and Phase E results are never combined when claiming a pure
framework comparison. No quantum-advantage claim from a comparison between two
classical simulation frameworks.

## 6. Phase B result (summary; full detail in GRADIENT_BRIDGE_VALIDATION.md)

`torch_autograd_bridge.py`'s gradients were verified three independent ways,
all passing: finite-difference (`gradcheck`), cross-framework agreement with
PennyLane (~1e-7), and `nvidia`-target execution (761 MiB GPU memory
allocated, numerically matching `qpp-cpu` to 3.2e-7). One real bug was found
and fixed in the *validation harness* (a non-leaf-tensor `.grad` always
reading `None`, unrelated to the bridge itself) — recorded in that doc.

## 7. Phase C result: feasibility pilot — measured, not extrapolated

**Data**: real frozen GraphSAGE-Full embeddings (128-dim) and
`supplier_disrupted` labels for the real primary split, extracted via the
project's own `load_frozen_encoder`/`extract_supplier_embeddings`/
`build_v4_prepared` (seed 42, `scm_v1_black_swan_seed43`), by
`prepare_pilot_embeddings.py` (main venv; no retraining). Model: the same
`Linear(128,6) -> pi*tanh -> circuit -> Linear(6,1)` structure as
`HybridQuantumHead`, with the circuit executed through the Phase B bridge
(`feasibility_pilot.py`, isolated venv) — same `Adam`/`lr=0.001`/
`weight_decay=1e-4`/`BCEWithLogitsLoss(pos_weight=37.67, matching the
project's own frozen-encoder run exactly)` as every real training run in
this repo.

**Measured (not extrapolated) results**:

| Run | Target | Batch | Steps | Result |
|---|---|---|---|---|
| 1 | `nvidia` | 2048 (real production batch size) | 1 | **159.8s for one step** (fwd: 2048 circuit evals, bwd: 172,032 evals = 2048 x 84) |
| 2 | `nvidia` | 16 | 5 | ~1.25s/step; loss 0.724 -> 0.704, no NaN/Inf, no instability |
| 3 | `qpp-cpu` | 16 | 1 warmup + 3 measured | ~1.17s/step (after discarding warmup); comparable to `nvidia` at this batch size — consistent with Phase 4's own finding that a 6-qubit circuit is too small to benefit from GPU parallelism |

No NaN/Inf/instability was observed in any run.

**Extrapolation (steps/epochs only — the per-step cost above is measured,
not extrapolated)**: `steps_per_epoch = ceil(18600/2048) = 10`. Using the
existing real PennyLane run's own epoch count (45, from
`experiments/qgnn_v4/20260914T142100Z_primary_quantum_seed42/run_metadata.json`,
stopped early) as "typical", and the config's full epoch budget (100) as
"max":

| Target | Typical (45 epochs) | Max (100 epochs) |
|---|---|---|
| CUDA-Q `nvidia` | ~20.0 hours | ~44.4 hours |
| CUDA-Q `qpp-cpu` | ~18.7 hours | ~41.5 hours |
| **PennyLane `default.qubit`+backprop (actually measured, same seed/checkpoint)** | **26.4 seconds (the whole run)** | — |

**Slowdown: ~2,700x (typical) to ~6,050x (max epochs)** — within the prior
CUDA-Q investigation's extrapolated 1,000x-500,000x range
(`docs/cudaq/QGNN_INTEGRATION.md`), now anchored to one genuinely measured
real-batch-size training step rather than a pure component extrapolation.
**This is a measured confirmation of that prior extrapolation, not a new
independent finding that happens to agree with it by coincidence** — same
root cause (no native batch broadcasting + 2 parameter-shift evaluations per
parameter per sample), now observed directly in a working end-to-end step.

One open discrepancy, flagged rather than resolved (does not affect the
conclusion either way, since both CUDA-Q targets are already orders of
magnitude too slow): this pilot's measured `qpp-cpu` throughput
(~1,150 circuit evaluations/s) is roughly 50x higher than
`PERFORMANCE_BENCHMARK.md`'s earlier figure (~22/s) for a nominally similar
circuit. Likely due to a difference in how observables are batched per
`cudaq.observe` call between that benchmark script and this bridge, not
investigated further here since it has no bearing on the go/no-go decision.

**Decision, per the master prompt's own rule ("if the CUDA-Q bridge is
prohibitively slow, stop and report the measured evidence rather than
launching an impractical full experiment")**: **do not run Phase D** (the
full controlled 30-seed x 6-architecture CUDA-Q training comparison) — it
would cost on the order of 20-44 GPU-hours *per single seed, per single
architecture, on the faster of the two targets*, for a result Phase A
already shows the PennyLane arm has finished for all 30 seeds across all 6
architectures. Experiment A's final answer, to the precision this pilot
measured it: **CUDA-Q 0.17.0 cannot be trained end-to-end on this project's
hybrid QGNN circuits at a practical cost — confirmed empirically, not just
by extrapolation.**

Phase E (`train_optimized.py`, CUDA-Q-optimized configuration search) remains
available as a separate, explicitly-exploratory question per the master
prompt's own Section 4 — whether any CUDA-Q-side configuration (gradient
method, batching strategy) narrows this gap — but nothing in CUDA-Q 0.17.0's
documented API (no native batch broadcasting, no exact/adjoint gradient for
kernel parameters) suggests a path to closing a ~2,700x gap, and Phase A/B/C
have not searched for one.

## 8. Phases F/G (completed)

Per the user's direction, Phase E was skipped and the investigation went
straight to Phase F (statistical comparison across the six existing
PennyLane arms, n=30, new metrics added) and Phase G (final write-up). See
[`PREDICTIVE_PERFORMANCE_RESULTS.md`](PREDICTIVE_PERFORMANCE_RESULTS.md),
[`STATISTICAL_COMPARISON.md`](STATISTICAL_COMPARISON.md), and
[`FINAL_PREDICTIVE_EVALUATION.md`](FINAL_PREDICTIVE_EVALUATION.md) for
results. The investigation is complete; Phase E remains available as future
work if CUDA-Q's API changes in a way that could close the measured gap.
