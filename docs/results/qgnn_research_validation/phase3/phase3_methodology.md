# Phase 3 — Quantum Entanglement Contribution & Ablation Study: Methodology

## Research question

Does entanglement contribute independently to predictive/operational
performance, beyond what the quantum data encoding alone provides? And
how does circuit complexity (depth, two-qubit gate count) relate to
any observed effect?

## Configurations

| Config | Encoding | Entanglement strategy | Qubits | Trainable quantum params | Status |
|---|---|---|---|---|---|
| **Q1** | amplitude | none (new `NoEntanglementLayers`, per-qubit `Rot` only) | 3 | 18 | New: trained this phase |
| **Q2** | amplitude | ring (`BasicEntanglerLayers`, CNOT ring) | 3 | 6 | New: trained this phase |
| **Q3** | amplitude | strongly_entangling (`StronglyEntanglingLayers`) | 3 | 18 | **Reused**: existing production `amplitude_quantum` arm |
| **Q4** | angle | strongly_entangling | 6 | 54 | **Reused**: existing production `angle_quantum` arm |
| **C1** | n/a (classical) | n/a | 0 | 0 (796 classical params, parameter-matched to the quantum head's total) | **Reused**: existing `nonlinear3_h1` classical control |

All four quantum configurations, plus C1, use the SAME frozen
GraphSAGE/GAT/GCN encoder checkpoints already used by every prior
phase (Phase 1/2) — the graph encoder architecture and weights are
never changed or retrained; this is asserted programmatically
(`assert all(not p.requires_grad for p in encoder.parameters())`) in
the training script, not just claimed.

Full rationale for which configurations needed new training vs. could
be reused unmodified is in the Phase 3A audit:
[docs/platform-audit/22-phase3-entanglement-ablation-implementation-map.md](../../../platform-audit/22-phase3-entanglement-ablation-implementation-map.md).

## New code

`src/scm_dataset/modeling/quantum_encoding/ablation.py` (additive only
— no existing production file modified):
- `NoEntanglementLayers`: a template-style class applying only
  per-qubit `qml.Rot` gates (3 params/qubit/layer), zero multi-qubit
  gates, parameter-matched to `StronglyEntanglingLayers`.
- `build_ablation_quantum_layer`/`AblationQuantumEncodingHead`: same
  interface contract as the production `circuit_builder`/`heads`
  module, so they drop into the existing frozen-encoder training
  pipeline unchanged.
- `ablation_circuit_metrics`: `qml.specs`-based measured gate
  count/depth/timing, mirroring the production `costing.py`.
- `statevector_entanglement_entropy`: a genuine quantum-state measure
  (von Neumann entropy of the reduced density matrix, via
  `qml.density_matrix` on the exact `default.qubit` statevector), used
  only for structural validation in `tests/test_phase3_entanglement_ablation.py`,
  not for any of the 30-seed metrics below.

`scripts/run_phase3_entanglement_ablation_training.py`: trains Q1/Q2
only (Q3/Q4/C1 reused as-is), following the exact
load-frozen-encoder/extract-embeddings/train-head/evaluate pipeline
every prior phase's own scripts use.

`scripts/run_phase3_entanglement_ablation_analysis.py`: read-only —
evaluates all five configurations' saved `predictions.csv` files,
computes statistics, writes CSVs and charts. Never trains anything,
never writes into Phase 1/Phase 2/production directories.

## Experimental design

- **Dataset, temporal split, encoder weights, feature dimensions,
  training/validation procedure, loss, evaluation metrics**: held
  identical to Phase 1/2 and all production runs — only the head
  architecture (Q1/Q2's new ansatz) changes.
- **Encoders**: GraphSAGE and GCN run as the primary comparison; GAT
  included as the secondary architecture (all three run to the full
  30 seeds — compute cost per run was small enough, see "Pilot" below,
  that restricting GAT to a subset was unnecessary).
- **Seeds**: 30 paired seeds (42-71) for every (encoder, config)
  combination — all five configurations use the same seed set, so every
  comparison below is over genuinely paired seeds (verified: 450 =
  3 encoders x 5 configs x 30 seeds, 0 missing combinations).
- **Threshold policies evaluated per run**: fixed 0.5 (matches
  production default) and a validation-only, 90%-target-recall
  threshold selected with Phase 2's existing, tested
  `select_fixed_recall_threshold` (max precision subject to
  achieved-recall >= target on the VALIDATION split only, deterministic
  tie-break, explicit infeasibility marking) — reused unmodified from
  `scripts/run_phase2_fixed_recall_evaluation.py`, never reimplemented.
  Test-split labels are never used for threshold selection.
- **Statistics**: paired permutation test (10,000 permutations),
  Wilcoxon signed-rank, paired t-test, Cohen's d effect size, 10,000-
  resample paired bootstrap 95% CI — all from the project's own
  `significance.py`/`effect_size.py`/`qgnn_research_validation.statistics`
  modules. Holm-Bonferroni correction applied per metric, over the full
  predeclared family of 5 comparisons x 3 encoders = 15 tests per
  metric (5 metrics x 15 = 75 total tests; never mixed across metrics).

## Predeclared comparisons (5, matching Phase 3's design)

1. Q2 (ring) vs. Q1 (none) — does adding ring entanglement alone help?
2. Q3 (strongly_entangling) vs. Q1 (none) — does adding
   strongly-entangling, parameter-matched, help? (the cleanest
   entanglement-isolation comparison)
3. Q2 (ring) vs. Q3 (strongly_entangling) — does entanglement
   *topology* matter, among circuits that do entangle?
4. Q4 (angle) vs. Q3 (amplitude) — does encoding type matter, holding
   entanglement strategy fixed?
5. Q3 (amplitude quantum) vs. C1 (parameter-matched classical
   nonlinear control) — the original "is quantum doing anything
   feature-matched classical nonlinearity can't" question Phase 1/2
   already asked, re-run here for cross-reference.

## Pilot

A 1-seed pilot (seed 42, GraphSAGE, amplitude/none, 3 epochs) was run
first to validate end-to-end wiring; then a full-epoch 1-seed run
confirmed realistic per-seed cost (~8.5s wall time: head-only training
on a frozen encoder with 3-qubit `default.qubit` simulation is cheap).
GAT and GCN were each pilot-checked once (5 epochs, ring entanglement)
before the full run. All 180 new training runs (3 encoders x 2
entanglement strategies x 30 seeds) then completed directly.

**Process note**: an earlier attempt to background the full run via
`nohup ... &` silently detached from the harness's tracking without
actually terminating; a second launch was started before this was
discovered, briefly running two copies of the same training in
parallel. This was caught (both processes found live via `ps aux`),
the stray one killed, and all resulting duplicate run directories
deduplicated (latest-timestamp-wins, the same convention already used
elsewhere in this repository for rerun seeds) before any analysis ran.
Because training is fully determined by `set_seed(seed)`, duplicate
runs for the same seed are expected to be numerically identical;
deduplication is a disk-cleanliness fix, not a correctness fix.

## What was NOT run

- **Qubit-count sweep (4/6/8 qubits)**: amplitude encoding's qubit
  count is fixed by `N_REDUCED_FEATURES=6` (`ceil(log2(6))=3`), and
  angle/basis encoding's is fixed at 6. Varying qubit count
  independently of the encoding would require changing
  `N_REDUCED_FEATURES` itself — a change to the shared feature-
  reduction step every other phase's results also depend on — which
  was out of scope per the instruction not to change the graph
  encoder/feature pipeline. The depth sweep (1/2/3 layers) was also not
  run for the same reason: the primary controlled comparison (Q1 vs.
  Q2 vs. Q3 at fixed depth=2) is the one the task asked to establish
  first, and its result (no significant entanglement effect at any
  tested configuration — see `phase3_research_findings.md`) did not
  justify the added compute of a further sweep, per the task's own
  instruction: "First establish a controlled primary comparison, then
  expand only where the initial results justify it."
- **Custom repo ansatze** (`hardware_efficient_ring`,
  `reduced_entanglement` in `quantum/circuit.py`) were not added as
  extra configurations — they are angle-encoding-hardcoded and were
  out of the five configurations the task specified.

## Known limitations (stated here, not discovered later)

1. **Q2 (ring) has only 6 trainable quantum parameters vs. 18 for
   Q1/Q3** (`BasicEntanglerLayers` uses 1 rotation/qubit/layer vs. 3 for
   `Rot`). Any Q2 comparison is confounded by parameter count as well
   as entanglement topology. Q1-vs-Q3 is the clean, parameter-matched
   entanglement comparison.
2. **Amplitude encoding's state preparation can itself be entangled**,
   independent of the ansatz — confirmed directly via
   `statevector_entanglement_entropy` in
   `tests/test_phase3_entanglement_ablation.py`. So Q1 ("no
   entanglement") is only guaranteed entanglement-free in its ansatz,
   not necessarily in the full circuit, for the amplitude arm
   specifically. (Angle encoding's "none" configuration IS fully
   product-state, confirmed to float64 precision.)
3. Classical simulation only (`default.qubit`); no quantum-hardware
   claim is made anywhere in this phase.
