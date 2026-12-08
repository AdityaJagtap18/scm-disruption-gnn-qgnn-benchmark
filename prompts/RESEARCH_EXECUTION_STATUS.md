# Research Execution Status

> Single source of truth for which phase is active. Updated only on evidence
> from an actual phase sign-off document (`docs/results/PHASE_<NN>_SIGNOFF.md`),
> never updated preemptively. Allowed statuses: `PENDING`, `IN_PROGRESS`,
> `BLOCKED`, `COMPLETE`.

| Phase | Task | Status | Approval to Proceed | Sign-off Document |
|---|---|---|---|---|
| 00 | Repository audit | COMPLETE | Required | `prompts/00_REPOSITORY_AUDIT.md` |
| 01 | GAT/GCN severity & OOD evaluation | COMPLETE | Required | `docs/results/PHASE_01_SIGNOFF.md` |
| 02 | Linear-probe RQ3 for GAT/GCN | COMPLETE | Required | `docs/results/PHASE_02_SIGNOFF.md` |
| 03 | Calibration & post-hoc recalibration | COMPLETE | Required | `docs/results/PHASE_03_SIGNOFF.md` |
| 04 | Multiple-comparisons correction | COMPLETE | Required | `docs/results/PHASE_04_SIGNOFF.md` |
| 05 | Effect sizes & confidence intervals | COMPLETE | Required | `docs/results/PHASE_05_SIGNOFF.md` |
| 06 | GraphSAGE historical reproducibility | COMPLETE | Required | `docs/results/PHASE_06_SIGNOFF.md` |
| 07 | Final results consolidation | COMPLETE | Not required (last phase of the original 00-07 roadmap) | `docs/results/PHASE_07_SIGNOFF.md` |
| 08 | Quantum advantage validation | COMPLETE | Required | `docs/results/PHASE_08_SIGNOFF.md` |
| 09 | Early disruption detection | COMPLETE (closed on negative/explanatory finding; B/C not run) | Required | `docs/results/PHASE_09_SIGNOFF.md` |
| 10 | Representation robustness | COMPLETE | Required | `docs/results/PHASE_10_SIGNOFF.md` |
| 11 | Dataset and generalization robustness | COMPLETE (Workstreams D/B/A complete; C deferred -- documented decision) | Required | `docs/results/PHASE_11_SIGNOFF.md` |
| 12 | Calibration and risk prioritization | COMPLETE | Required | `docs/results/PHASE_12_SIGNOFF.md` |
| 13 | PennyLane NVIDIA GPU implementation | COMPLETE (closed on negative/explanatory finding) | Required | `docs/results/PHASE_13_SIGNOFF.md` |
| 14 | NVIDIA CUDA-Q technology assessment | COMPLETE (closed on negative/explanatory finding) | Required | `docs/results/PHASE_14_SIGNOFF.md` |
| 15 | Cross-backend comparative evaluation | COMPLETE | Not required (final phase of the extended roadmap) | `docs/results/PHASE_15_SIGNOFF.md` |

## Rules for updating this file

1. Only the user, or an agent acting on the user's explicit instruction after
   reviewing a phase sign-off document, may change a status.
2. A phase moves to `IN_PROGRESS` only when work on it actually begins.
3. A phase moves to `COMPLETE` only when its sign-off document's
   `Final Status` field says `COMPLETE`.
4. A phase moves to `BLOCKED` when its sign-off document says `BLOCKED`. Name
   the blocker in the "Sign-off Document" column's linked file — do not
   describe it here.
5. No phase may be marked `IN_PROGRESS` or `COMPLETE` while an earlier phase
   it depends on (see the dependency map in `00_REPOSITORY_AUDIT.md`) is not
   `COMPLETE`, unless the audit phase explicitly documents why the dependency
   doesn't apply.
6. Never skip a phase. If a phase is judged unnecessary, it must still be
   marked with a status and a documented justification, not silently
   omitted from this table.

## Roadmap note

Phases 00-07 were the original research validation pipeline (complete,
see below). Phases 08-15 are a separately-approved extension (a new
master prompt: FDE Research Engineering roadmap covering quantum
advantage validation, early disruption detection, representation
robustness, dataset generalization, calibration/risk prioritization, and
NVIDIA GPU-accelerated quantum simulation via PennyLane/CUDA-Q). Each of
08-15 is individually approval-gated, per that roadmap's own phase-gating
rules (Section 10 of the master prompt) — completing one does not
authorize starting the next without explicit approval.

## Current phase

**Phases 00-08 are `COMPLETE`.** Phase 08 independently re-verified the
n=30 GAT provenance audit, reconfirmed GraphSAGE's primary-split
classical-vs-quantum pair (previously historical-only) by exact
reproduction under the determinism fix, and added median/IQR and
jackknife outlier-sensitivity analysis -- strengthening rather than
changing the headline conclusion: the n=30 GAT comparison remains the one
quantitatively robust classical-vs-quantum result in this extension, and
is now also the most stable under outlier-sensitivity checks (see
`docs/results/PHASE_08_SIGNOFF.md`). GCN's and GraphSAGE's 5-seed primary
comparisons were found to be sign-unstable under leave-one-out removal.
No encoder-head interaction claim is made or supported.

**Phase 09 (early disruption detection) is `COMPLETE`, closed on a
negative/explanatory finding.** Event-level attribution traced the
test-period outcome to this dataset's 6-event composition: the 360
"caught" positives all trace to one training-range-severity event whose
recovery tail persists into the test window (recognition of an
already-trained-on pattern, not OOD detection); the 457 missed positives
(including all 84 fresh-onset examples) all trace to the two events whose
severity band has zero training-split representation (see
`docs/results/PHASE_09_SIGNOFF.md`). Workstreams B (horizon variation)
and C (loss-function variation) were **not run** -- the evidence gathered
does not justify running them, but this is explicitly not a claim that
either would fail if tested. The dataset's small event count (3 events
driving the entire test-period outcome) is flagged as a limitation
carried forward to any future phase reusing this dataset.

**Phase 10 (representation robustness) is `COMPLETE`.** Embedding-level
analysis found class separability roughly 2.3-2.7x lower at severity-
split test time than train time (no comparable drop under the primary
split), reported separately from an also-elevated train-test
distribution-shift statistic. A primary-trained frozen encoder's
embeddings, probed fresh on severity-train only (leakage-checked), reach
substantially higher severity-test PR-AUC than the severity-trained
encoder's own embeddings (Phase 02's preserved baseline) -- a pattern
that persists after disclosing and excluding a confirmed 16.2%
primary-train/severity-test time-window overlap (see
`docs/results/PHASE_10_SIGNOFF.md`). No causal claim connects these
observations to the probe-vs-head gap; they are reported as directionally
consistent, descriptive findings only.

**Phase 11 (dataset and generalization robustness) is `COMPLETE`.**
Workstream D found no external dataset cleanly matching this project's
setup. Workstream B found seed43's severity-split is byte-identical
across thresholds 2/3/4 (a provable consequence of a severity gap in its
6 events) -- Phase 09's root-cause diagnosis does not change across that
range, not because the intervention failed, but because the underlying
split cannot change. Workstream A trained GAT/GCN on the already-existing
`seed44` dataset (20 runs, pre-training-validated, leakage-checked):
**PR-AUC magnitude and the GAT-vs-GCN ranking do not generalize** (GCN
clearly exceeds GAT on both seed44 splits, reversing seed43's pattern),
but **the fresh-onset detection failure does generalize** (recall ~0 for
both encoders on seed44's severity split too) -- see
`docs/results/PHASE_11_SIGNOFF.md`. Workstream C (graph-structure
variation) remains deferred, a documented decision carried forward for a
possible future phase.

**Phase 12 (calibration and risk prioritization) is `COMPLETE`.** Extended
Phase 03's recalibration pipeline to primary-split predictions (reusing
`recalibration.py` unchanged); computed severity-grouped ECE/Brier with
group sample counts always reported; re-derived Phase 10's cross-split
transfer-probe predictions to evaluate calibration transfer against the
within-split severity-trained model; and computed Spearman ranking
stability as three separate, never-combined comparisons (across seeds,
across training splits, before/after recalibration). Found: post-hoc
(especially Platt) recalibration substantially improves calibration
without ever degrading ranking (r=1.0 empirically, 220/220 checks); the
quantum-head arm is consistently the least well-calibrated and least
rank-stable of the three arms examined; transfer probes on frozen
primary-trained embeddings are better calibrated on severity-test than
the within-split-trained head on the same population; and operational
ranking quality (precision@K) degrades substantially from the primary to
the severity split for every encoder in both seed43 and seed44 (see
`docs/results/PHASE_12_CALIBRATION_AND_RISK_PRIORITIZATION.md`). seed44
has no quantum-head/matched-classical-control arm (no qgnn_v4 pipeline
was run on it), so several cross-arm findings remain seed43-specific.

**Phase 13 (PennyLane NVIDIA GPU implementation) is `COMPLETE`, closed on
a negative/explanatory finding.** Validated that `lightning.gpu`+
`adjoint` is numerically equivalent to this project's actual `default.
qubit`+`backprop` configuration (float64 machine precision, all four
supported ansatze), then benchmarked both across 4-12 qubits and batch
sizes 1-256: `lightning.gpu` was never faster, 1.6x to ~340x slower
throughout, due to GPU per-call latency and the Lightning device
family's lack of native input-batching (confirmed empirically and via
PennyLane community/staff guidance). No batching fix exists in the
installed PennyLane version; the one plugin that historically supported
GPU-resident batched execution (`default.qubit.torch`) no longer exists.
**Recommendation: do not adopt a GPU-backed PennyLane device for this
project's quantum head at its current circuit size** -- the existing
config is left unchanged. See `docs/results/PHASE_13_PENNYLANE_GPU_REPORT.md`.

**Phase 14 (NVIDIA CUDA-Q technology assessment) is `COMPLETE`, closed on
a negative/explanatory finding.** Installed and tested CUDA-Q (`cudaq`
0.17.0) in an isolated environment that never touched this project's
own `.venv`. Found CUDA-Q's forward-pass per-call overhead on this
project's circuit is lower than PennyLane's `lightning.gpu` (~0.6-1.0
ms/call vs. an implied ~11 ms/call), but it has no PyTorch-native,
backprop/adjoint-equivalent gradient method -- only parameter-shift-
family methods whose cost scales with parameter count. An explicitly
labeled estimate (not a measurement) projects a full training step at
~4.4x more expensive than even the already-rejected `lightning.gpu` at
this project's 42-parameter circuit. CUDA-Q's dedicated batching feature
parallelizes across GPUs/QPUs, not within one GPU call, and does not
apply on this single-GPU machine. A benchmark-contamination incident
(three concurrent processes competing for one GPU) was caught and
corrected mid-phase; only the clean re-run's numbers are reported.
**Recommendation: do not adopt CUDA-Q for this project** -- no project
file was changed. See `docs/results/PHASE_14_CUDAQ_TECHNOLOGY_ASSESSMENT.md`.

**Phase 15 (cross-backend comparative evaluation) is `COMPLETE`,
closing the extended roadmap (Phases 08-15).** Consolidated Phases
13-14's separately-gathered backend findings into one cross-backend
table (read-only merge, no new heavy benchmarking) and ran one
additional lightweight check: CUDA-Q's own `nvidia` and `qpp-cpu`
targets agree numerically to ~3e-7, consistent with their documented
fp32/fp64 precision difference. **Unified recommendation: keep the
existing `default.qubit`+`backprop` configuration** -- confirmed the
fastest backend across every PennyLane and CUDA-Q configuration
examined across Phases 13-15, by 1.6x to nearly three orders of
magnitude depending on comparison. No project file needed to change.
See `docs/results/PHASE_15_CROSS_BACKEND_COMPARATIVE_EVALUATION.md`.

The original 00-07 pipeline's own closing note stands for that scope:
every number in `docs/results/GAT_GCN_FINAL_RESULTS.md` traces to a
specific artifact, re-matched during cross-reference checks; no general
quantum- or classical-superiority claim is supported beyond the single
narrow n=30 result (now further corroborated by Phase 08). The
still-separately-unresolved QGNN-v2-era historical figure discrepancy
(`prompts/00_REPOSITORY_AUDIT.md` Section 8) remains out of scope for both
00-07 and 08-15 unless a future phase explicitly takes it up.

## Separate extension: Quantum Encoding, Circuit Costing & Transpilation

A new, separately-approved extension (its own master prompt, not part of
the Phases 00-15 numbering above): investigates how quantum data
encoding strategies (angle/amplitude/basis) affect state preparation,
circuit complexity, transpilation overhead, predictive performance, and
execution cost. **`COMPLETE`, full approved scope** -- repository audit,
amplitude/basis encoding implementation (isolated `quantum_encoding/`
module, existing angle encoding retained unmodified), a PennyLane-based
circuit-costing utility, a new Qiskit-based transpilation utility
(Qiskit added as a new, additive, costing/transpilation-only dependency
-- never used to train anything), and the primary-split experiment for
all three encoders (GraphSAGE, GAT, GCN; EXP-01 angle reused from each
encoder's existing `qgnn_v4` run, EXP-02 amplitude and EXP-03 basis
newly trained, 5 seeds each) -- GAT/GCN executed after a second,
separate explicit approval. The CPU/GPU execution matrix was both
capability-checked and spot-checked by ACTUAL execution (one seed, all
three encodings): only (classical=CPU, quantum=CPU) is both available
and practical. See `docs/results/QUANTUM_ENCODING_CIRCUIT_COSTING_REPORT.md`,
`docs/results/QUANTUM_ENCODING_TEST_REPORT.md`,
`docs/results/QUANTUM_ENCODING_SIGNOFF.md`.

Key findings: amplitude encoding (3 qubits) reaches comparable or
slightly higher mean PR-AUC than angle encoding (6 qubits) with lower
cross-seed variance, for all three encoders; basis encoding
substantially underperforms both, for all three encoders, directly
explained by a confirmed structural finding that its hard-threshold
quantization gives zero gradient to the classical reduction layer (it
never trains); `qml.BasisEmbedding` does not support PennyLane's batched
execution (worked around with a verified measurement-equivalent
`RX(pi*bit)` implementation); PennyLane leaves amplitude encoding's
state preparation opaque while Qiskit's transpiler decomposes it into
real, measured gate counts; Qiskit-Aer GPU support is confirmed
unavailable on this machine (checked by actual execution, not assumed);
`lightning.gpu` did not complete training within 300s for angle/basis
encoding and failed outright for amplitude encoding with a norm-
validation error (a new, diagnosed finding); classical-GNN-device=GPU
was confirmed infeasible without modifying the existing, shared
training harness. One real bug (a missing encoder tag briefly causing
GAT's run to overwrite GraphSAGE's summary file) was caught mid-run and
fully recovered.

## Separate extension: QGNN Research Validation, Statistical Robustness, Quantum Representation Analysis & Temporal Generalization

A third, separately-approved master prompt (its own numbering, Stages
0-6, not part of either roadmap above): deepens the Quantum Encoding
extension's own findings with proper statistical power (n=30),
parameter-matched classical controls, quantum-representation analysis,
a controlled qubit-budget experiment, and temporal-generalization
testing. **`COMPLETE`, full approved scope**, all six stages
individually approved before execution:

- **Stage 0** (baseline inventory/integrity audit): confirmed GAT/GCN
  already had usable n=30 Phase 08 data for 3 of 9 planned comparisons,
  halving Stage 1's actual new-training scope.
- **Stage 1** (150 new training runs, n=30, seeds 47-76): amplitude
  encoding beats matched-capacity classical controls for all three
  encoders (significant after Holm correction); does not reliably beat
  angle encoding for any encoder.
- **Stage 2** (270 new training runs, parameter-matched nonlinear
  classical controls): amplitude beats its nonlinear control for
  GraphSAGE/GAT fully, GCN partially; angle beats its own nonlinear
  control only for GAT.
- **Stage 3** (quantum representation analysis, read-only against
  Stage 1's saved models): amplitude's quantum representations are more
  separable (silhouette score) and more robust to perturbation than
  angle's, for all three encoders.
- **Stage 4** (90 new training runs, controlled qubit-budget
  experiment): proved amplitude's resource efficiency is a consequence
  of its smaller NATIVE qubit count, not a general property -- forcing
  it to 6 qubits (angle's budget) produces a 5-8x gate-count explosion
  with no PR-AUC benefit.
- **Stage 5** (120 new training runs, rolling-origin temporal splits,
  n=5 -- documented, approved power limitation): inconclusive on
  whether the amplitude advantage persists across temporal windows; all
  four arms move in near-lockstep, dominated by training-data
  availability rather than encoding choice.
- **Stage 6** (consolidation, no new training/computation): synthesized
  Stages 0-5 into `docs/results/qgnn_research_validation/QGNN_FINAL_RESEARCH_VALIDATION_REPORT.md`
  (12 research questions answered, six separate comparative tables,
  four-tier evidence classification), `QGNN_RESEARCH_RESULTS.csv`,
  `QGNN_RESEARCH_LIMITATIONS.md`, `QGNN_PAPER_RESULTS_TABLES.md`, and
  `QGNN_RESEARCH_REPRODUCIBILITY.md`. No quantum computational-advantage
  claim is made anywhere in this effort -- every circuit is classically
  simulated on `default.qubit`+`backprop`, confirmed the fastest
  practical backend across the separate Phases 13-15 benchmarking.

See `docs/results/qgnn_research_validation/` for every stage's own
report, statistics CSV, and sign-off.
