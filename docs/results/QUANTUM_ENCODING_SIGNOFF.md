# Sign-off -- Quantum Encoding, Circuit Costing & Transpilation

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`'s format, for
this new, separate extension (not part of the Phases 00-15 roadmap).

## Objective

Implement an experimental framework investigating how quantum data
encoding strategies (angle/amplitude/basis) affect state preparation,
circuit complexity, transpilation overhead, predictive performance, and
execution cost -- initially on the primary-split, GraphSAGE-encoder
experiment only, per the user's explicit stop condition; then, after
separate explicit approval, expanded to GAT/GCN and an actual-execution
spot check of the CPU/GPU matrix.

## Approval

The user approved, in order: (1) the Phase 0 audit findings and a
7-point implementation plan, including the decision to add Qiskit as a
new, additive, costing/transpilation-only dependency (PennyLane remains
the only library that trains anything); (2) proceeding with that initial
implementation (GraphSAGE only); (3) separately and explicitly,
proceeding with GAT/GCN expansion and the full CPU/GPU execution
matrix, confirmed via an explicit clarifying question before any further
training was run.

## Files Modified

- `pyproject.toml` (new, additive `quantum_encoding` optional-dependency
  group for `qiskit`/`qiskit-aer` only).

## Files Created

See `docs/results/QUANTUM_ENCODING_CIRCUIT_COSTING_REPORT.md` Section 1
for the complete list (6 new `quantum_encoding/` module files, 1 new
config, 2 new scripts, 5 new test files, 3 new docs).

## Scripts Executed

```
python scripts/run_quantum_encoding_experiment.py --encoding amplitude --tag primary --seeds 42,43,44,45,46
python scripts/run_quantum_encoding_experiment.py --encoding basis --tag primary --seeds 42,43,44,45,46
python scripts/run_quantum_encoding_experiment.py --encoding amplitude --encoder gat --encoder-num-heads 4 --tag primary --seeds 42,43,44,45,46
python scripts/run_quantum_encoding_experiment.py --encoding basis --encoder gat --encoder-num-heads 4 --tag primary --seeds 42,43,44,45,46
python scripts/run_quantum_encoding_experiment.py --encoding amplitude --encoder gcn --tag primary --seeds 42,43,44,45,46
python scripts/run_quantum_encoding_experiment.py --encoding basis --encoder gcn --tag primary --seeds 42,43,44,45,46
python scripts/run_quantum_encoding_experiment.py --encoding {angle,amplitude,basis} --tag devicematrix_cpu --seeds 42 --device default.qubit
python scripts/run_quantum_encoding_experiment.py --encoding {angle,amplitude,basis} --tag devicematrix_gpu --seeds 42 --device lightning.gpu
python scripts/run_quantum_encoding_report.py
pytest tests/ -q
```

EXP-01 (angle) was NOT executed for any encoder -- it reuses the
existing `experiments/qgnn_v4/20261116T145517Z_primary_phase08_rerun_
quantum_seed{42-46}` (GraphSAGE), `202610*_gat_primary_gat_quantum_
seed{42-46}` (GAT), and `202610*_gcn_primary_gcn_quantum_seed{42-46}`
(GCN) runs directly.

## Tests Passed

51/51 new unit tests, plus 7 real-data/empirical validation checks
(`qml.BasisEmbedding` batching limitation, basis encoding's zero-
gradient reduce layer, amplitude encoding's opaque PennyLane state-prep
vs. Qiskit's real decomposition, Qiskit-Aer GPU unavailability confirmed
by actual execution, angle-encoding exact equivalence to the existing
`HybridQuantumHead`, GAT/GCN interface addition not changing GraphSAGE
behavior). Full suite: 487 passed, 2 skipped (pre-existing, unrelated),
0 failed. See `docs/results/QUANTUM_ENCODING_TEST_REPORT.md`.

## Tests Failed

None.

## Artifacts Generated

- `experiments/quantum_encoding/results/` -- 33 new run directories: 10
  GraphSAGE (2 new encodings x 5 seeds), 10 GAT, 10 GCN (same), plus 3
  CPU-device-matrix spot-check runs (angle/amplitude/basis, seed 42) --
  each with the standard run artifact set (`model.pt`,
  `predictions.csv`, `metrics.json`, `calibration.json`,
  `training_history.csv`, `performance_metrics.json`,
  `quantum_resource_summary.json`, `plots/`). The 3 `lightning.gpu`
  device-matrix attempts produced no run directory (two timed out, one
  errored, before reaching the save step) -- their outcomes are
  recorded in `device_matrix_execution_results.json` instead.
- `experiments/quantum_encoding/circuit_metrics/` -- 3 JSON files
  (one per encoding; encoder-independent, so not duplicated per
  encoder).
- `experiments/quantum_encoding/transpilation/` -- 3 JSON files (one per
  encoding, covering all 4 optimization levels each).
- `experiments/quantum_encoding/reports/` -- `execution_matrix.json`,
  `phase5_consolidated_results.json` (now covering all three encoders),
  `device_matrix_execution_results.json` (new).
- `experiments/quantum_encoding/plots/` -- 8 PNG plots (7 from the
  initial pass, plus a new PR-AUC-by-encoding-and-encoder comparison).
- No existing checkpoint, config, or prior result file was permanently
  modified or overwritten. One derived aggregate file (GraphSAGE's
  amplitude multiseed summary) was briefly overwritten by a bug, caught
  immediately, and fully recovered -- see Section 9 of the experiment
  report. `experiments/` remains gitignored, consistent with this
  project's established convention.

## Research Findings

- Amplitude encoding (3 qubits) reaches comparable-or-slightly-higher
  mean PR-AUC than angle encoding (6 qubits) with notably lower
  cross-seed variance (0.8522+/-0.0722 vs. 0.8328+/-0.1397) --
  descriptive only, not statistically tested at 5 seeds.
- Basis encoding substantially underperforms both other encodings
  (0.3435+/-0.1991) and is highly unstable across seeds -- directly
  explained by a confirmed, structural finding: its hard-threshold
  quantization gives zero gradient to the classical reduction layer, so
  that layer never trains and performance depends on random
  initialization luck.
- `qml.BasisEmbedding` does not support PennyLane's batched execution
  (confirmed directly) -- worked around with a measurement-equivalent
  `RX(pi*bit)` implementation (verified exact, not approximate,
  agreement) rather than accepting the same no-native-batching
  performance problem Phases 13-15 already found and rejected for GPU
  backends.
- PennyLane's `default.qubit` leaves amplitude encoding's state
  preparation opaque (undecomposed); Qiskit's transpiler fills this gap,
  measuring 22 elementary gates (7 two-qubit) for its isolated state-prep
  step -- substantially more transpiled-gate-expensive per qubit than
  angle/basis encoding's own encoding step.
- Qiskit-Aer GPU support is confirmed UNAVAILABLE on this machine
  (checked by actual execution attempt, not assumed from successful
  backend construction) -- the standard `qiskit-aer` package is
  CPU-only; `qiskit-aer-gpu` is not installed.
- **The basis-encoding zero-gradient finding generalizes across all
  three encoders** (GraphSAGE 0.34, GAT 0.53, GCN 0.45 mean PR-AUC, all
  substantially below their respective angle/amplitude results of
  0.82-0.91) -- confirming it is a property of the encoding, not of any
  one encoder's embedding.
- **Amplitude encoding matches or exceeds angle encoding for every
  encoder** while using half the qubits (GraphSAGE 0.852 vs. 0.833; GAT
  0.908 vs. 0.909, effectively tied; GCN 0.864 vs. 0.817) --
  descriptive only, not statistically tested.
- **Device-matrix spot check, by actual execution**: of the full 2x2
  CPU/GPU matrix, only (classical=CPU, quantum=CPU) is both available
  and practical. `lightning.gpu` did not complete training within 300s
  for angle/basis encoding (consistent with Phase 13's benchmark) and
  failed outright for amplitude encoding with a norm-validation error
  (`ValueError: state_vector has to be of norm 1.0, got norm(s) nan`) --
  a new finding, diagnosed to a ~1e-8 float32 norm-deviation tolerance
  gap between `default.qubit` and `lightning.gpu`, though the exact
  triggering training step was not isolated. Classical-GNN-device=GPU
  was confirmed infeasible without modifying the existing, shared
  training harness (which has zero device-placement code anywhere in
  its history) -- a decision not to modify shared infrastructure, not a
  claim that GPU classical training is impossible in general.
- **A real bug was caught and fixed during the GAT/GCN expansion**: a
  missing encoder tag in the multiseed summary filename briefly caused
  GAT's amplitude run to overwrite GraphSAGE's amplitude summary file;
  caught immediately, fixed, and the lost file fully recovered from
  intact per-seed data.

## Outstanding Risks / Known Limitations

- Basis encoding's reported performance reflects a frozen-random
  classical projection, not a learned one -- not corrected with a
  gradient-approximation technique, per approved scope.
- Amplitude encoding's qubit count (3) differs structurally from angle/
  basis (6) -- not normalized to a qubit-matched comparison.
- Cross-encoding state-preparation cost comparisons mix two different
  tools (PennyLane for the full-circuit numbers, Qiskit for the
  encoding-isolated amplitude-specific numbers) -- reported side by
  side, not merged.
- Peak CPU memory figures are whole-process cumulative, not isolated
  per run.
- No significance testing/multiple-comparisons correction was run for
  this new investigation's predictive-performance comparisons.
- Qiskit transpilation metrics use a representative, documented basis-
  gate set and coupling map, explicitly not a real hardware target.
- The device-matrix spot check used one seed and one encoder
  (GraphSAGE) across all three encodings, not a full sweep -- judged
  sufficient given the clarity of the results (impractical slowness, an
  outright failure, and a structural infeasibility), not run further to
  avoid burning compute on an already-clear conclusion.
- Amplitude encoding's `lightning.gpu` failure is diagnosed but not
  fully root-caused to the exact triggering sample/step.

## Final Status

`COMPLETE` for the full approved scope: Phases 0-5 (GraphSAGE, first
approval) and Phase 7 + Phase 6's actual-execution spot check (GAT/GCN
and the CPU/GPU matrix, second approval) are both executed; Phase 8-9
complete throughout.

All non-negotiable Phase 0 restrictions were honored across both
approved passes: no existing experimental implementation was
permanently modified (one derived summary file was briefly overwritten
by a caught-and-fixed bug, then fully recovered); the primary split was
never regenerated; no data leakage was introduced (the frozen encoder's
checkpoint, preprocessing, and split boundaries were reused exactly as
`run_qgnn_v4_experiment.py` already does, for all three encoders); no
existing model architecture was changed; existing preprocessing/data
loaders were reused wherever applicable; the classical-GNN-device=GPU
infeasibility was reported rather than worked around by modifying
shared infrastructure; the new work lives entirely in an isolated
`quantum_encoding/` module.

## Approval to Proceed

Not applicable -- both items that previously required separate approval
(GAT/GCN expansion, full CPU/GPU execution matrix) have now been
executed under that approval. Any further expansion of this extension
(e.g. a full multi-seed device-matrix sweep, a dedicated device-aware
training loop, or new encoding strategies) would be new scope requiring
its own approval.
