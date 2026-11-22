# Sign-off -- Quantum Encoding, Circuit Costing & Transpilation (Initial Implementation)

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`'s format, for
this new, separate extension (not part of the Phases 00-15 roadmap).

## Objective

Implement an experimental framework investigating how quantum data
encoding strategies (angle/amplitude/basis) affect state preparation,
circuit complexity, transpilation overhead, predictive performance, and
execution cost -- running ONLY the primary-split, GraphSAGE-encoder
experiment initially, per the user's explicit stop condition.

## Approval

The user approved, in order: (1) the Phase 0 audit findings and a
7-point implementation plan, including the decision to add Qiskit as a
new, additive, costing/transpilation-only dependency (PennyLane remains
the only library that trains anything); (2) proceeding with
implementation after that plan was finalized.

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
python scripts/run_quantum_encoding_report.py
pytest tests/ -q
```

EXP-01 (angle) was NOT executed -- it reuses the existing
`experiments/qgnn_v4/20261116T145517Z_primary_phase08_rerun_quantum_
seed{42-46}` runs directly.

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

- `experiments/quantum_encoding/results/` -- 10 new run directories (2
  encodings x 5 seeds), each with the standard run artifact set
  (`model.pt`, `predictions.csv`, `metrics.json`, `calibration.json`,
  `training_history.csv`, `performance_metrics.json`,
  `quantum_resource_summary.json`, `plots/`).
- `experiments/quantum_encoding/circuit_metrics/` -- 3 JSON files
  (one per encoding).
- `experiments/quantum_encoding/transpilation/` -- 3 JSON files (one per
  encoding, covering all 4 optimization levels each).
- `experiments/quantum_encoding/reports/` -- `execution_matrix.json`,
  `phase5_consolidated_results.json`.
- `experiments/quantum_encoding/plots/` -- 7 PNG plots.
- No existing checkpoint, config, or prior result file was modified or
  overwritten. `experiments/` remains gitignored, consistent with this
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
- GAT/GCN expansion and the full CPU/GPU execution matrix were NOT
  executed, per the user's explicit stop condition -- interfaces are
  wired in and verified not to disturb existing GraphSAGE behavior, but
  running them has not itself been validated.

## Final Status

`COMPLETE` for the authorized scope (Phases 0-5 executed; Phases 6-7
prepared, not executed; Phase 8-9 complete for the executed scope).

All non-negotiable Phase 0 restrictions were honored: no existing
experimental implementation was modified; no previous result was
overwritten; the primary split was never regenerated; no data leakage
was introduced (the frozen encoder's checkpoint, preprocessing, and
split boundaries were reused exactly as `run_qgnn_v4_experiment.py`
already does); no existing model architecture was changed; existing
preprocessing/data loaders were reused wherever applicable; the new work
lives entirely in an isolated `quantum_encoding/` module.

## Approval to Proceed

`REQUIRED`

Per the prompt's own explicit stop condition: **do not start GAT, GCN,
or the full CPU/GPU execution matrix without separate, explicit
approval.** This sign-off closes the authorized initial scope only.
