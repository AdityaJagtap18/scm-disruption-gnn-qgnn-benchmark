# Stage 0: Baseline Inventory

QGNN Research Validation, Statistical Robustness, Quantum Representation
Analysis & Temporal Generalization master prompt. This document
inventories every historical artifact the master prompt's "Existing
primary-split results" table traces to, before any new training begins.

## 1. Repository structure inspected

- Dataset loader: `src/scm_dataset/modeling/data.py::load_benchmark`.
- Primary temporal split: `src/scm_dataset/benchmark/splits.py`
  (`dataset_id: scm_v1_black_swan_seed43`, `strategy: temporal,
  train_frac: 0.7, val_frac: 0.15`).
- Classical GNN checkpoints: `experiments/classical_gnn/` (GraphSAGE,
  GAT, GCN), trained via `scripts/run_graphsage_experiment.py`.
- QGNN-v4 training pipeline: `scripts/run_qgnn_v4_experiment.py`,
  `src/scm_dataset/modeling/quantum/` (angle encoding, matched-classical
  control).
- Quantum encoding extension: `src/scm_dataset/modeling/
  quantum_encoding/` (amplitude, basis encoding -- added this project
  phase, isolated from `quantum/`).
- Classical prediction heads: `quantum/heads.py::MatchedCapacityClassicalHead`.
- Quantum prediction heads: `quantum/heads.py::HybridQuantumHead` (angle),
  `quantum_encoding/heads.py::QuantumEncodingHead` (amplitude, basis).
- Training/eval functions: `qgnn_v2.py::train_v2_head`/`evaluate_v2`
  (shared, reused unmodified by every v4-family head regardless of
  encoding).
- Random seed initialization: `qgnn_v2.py::set_seed`, called
  immediately before model construction in every training script.
- Early stopping/checkpoint selection: `config.training.
  early_stopping_patience` (validation-PR-AUC-based, inside
  `train_v2_head`).
- Metrics/calibration: `scm_dataset.modeling.metrics`,
  `scm_dataset.modeling.calibration`.
- Circuit costing: `quantum_encoding/costing.py` (`qml.specs`-based).
- Transpilation: `quantum_encoding/transpilation.py` (Qiskit, additive
  dependency, costing/transpilation only).
- Experiment summary generation: `scripts/run_quantum_encoding_report.py`.
- Device execution infrastructure: `quantum_encoding/execution_matrix.py`.

## 2. Historical artifacts behind the master prompt's table

All 90 run directories below (6 groups x 3 encoders x 5 seeds) were
located, checksummed (SHA-256 of `config.yaml`, `metrics.json`,
`model.pt`, `predictions.csv`), and their test-split PR-AUC
re-extracted and compared against the master prompt's own table.
**All 15 group/encoder means matched the master prompt's reported
values exactly** (see `BASELINE_MANIFEST.json` for every file's
checksum and the script, `scripts/build_baseline_manifest.py`, that
produced it, rerunnable at any time to re-verify).

| Group | Encoder | Run-directory source | Recomputed mean PR-AUC | Master prompt's value |
|---|---|---|---:|---:|
| classical_full | GraphSAGE | `experiments/classical_gnn/202611*_hetero_graphsage_seed{42-46}` | 0.8070 | 0.8070 |
| classical_full | GAT | `experiments/classical_gnn/*_gat_seed{42-46}` | 0.8809 | 0.8809 |
| classical_full | GCN | `experiments/classical_gnn/*_gcn_seed{42-46}` | 0.8268 | 0.8268 |
| matched_classical | GraphSAGE | `experiments/qgnn_v4/20261116T*_primary_phase08_rerun_matched_classical_seed{42-46}` | 0.7959 | 0.7959 |
| matched_classical | GAT | `experiments/qgnn_v4/20261030T04*_gat_primary_gat_matched_classical_seed{42-46}` | 0.8828 | 0.8828 |
| matched_classical | GCN | `experiments/qgnn_v4/20261030T04*_gcn_primary_gcn_matched_classical_seed{42-46}` | 0.8182 | 0.8182 |
| angle_quantum | GraphSAGE | `experiments/qgnn_v4/20261116T*_primary_phase08_rerun_quantum_seed{42-46}` | 0.8328 | 0.8328 |
| angle_quantum | GAT | `experiments/qgnn_v4/20261030T04*_gat_primary_gat_quantum_seed{42-46}` | 0.9086 | 0.9086 |
| angle_quantum | GCN | `experiments/qgnn_v4/20261030T04*_gcn_primary_gcn_quantum_seed{42-46}` | 0.8174 | 0.8174 |
| amplitude_quantum | GraphSAGE | `experiments/quantum_encoding/results/*_primary_amplitude_seed{42-46}` | 0.8522 | 0.8522 |
| amplitude_quantum | GAT | `experiments/quantum_encoding/results/*_primary_gat_amplitude_seed{42-46}` | 0.9083 | 0.9083 |
| amplitude_quantum | GCN | `experiments/quantum_encoding/results/*_primary_gcn_amplitude_seed{42-46}` | 0.8639 | 0.8639 |
| basis_quantum | GraphSAGE | `experiments/quantum_encoding/results/*_primary_basis_seed{42-46}` | 0.3435 | 0.3435 |
| basis_quantum | GAT | `experiments/quantum_encoding/results/*_primary_gat_basis_seed{42-46}` | 0.5326 | 0.5326 |
| basis_quantum | GCN | `experiments/quantum_encoding/results/*_primary_gcn_basis_seed{42-46}` | 0.4510 | 0.4510 |

## 3. Per-seed artifacts inspected (not just aggregates)

For each of the 90 run directories: `config.yaml` (full training/model/
split/threshold config), `metrics.json` (per-split predictive metrics),
`model.pt` (trained weights), `predictions.csv` (row-level test
predictions) were all present and checksummed. No run directory was
found with a missing or truncated artifact.

## 4. Existing technical configuration -- audited, not assumed

| Item | Master prompt's claim | Audited finding |
|---|---|---|
| Primary dataset | `scm_v1_black_swan_seed43` | Confirmed, every config.yaml inspected |
| Primary split | temporal 70/15/15 | Confirmed, `strategy: temporal, train_frac: 0.7, val_frac: 0.15` in every config |
| Split sizes | 18,600 / 4,500 / 3,600 | Consistent with this project's prior, independently-verified split-size checks (Phases 00-15); not re-derived here, cited |
| Embedding dimension | 128 | Confirmed (`hidden_dim: 128` in every classical-encoder config; `extract_supplier_embeddings` output width) |
| Trainable reduction | `Linear(128, 6)` | Confirmed, `quantum/heads.py` and `quantum_encoding/heads.py` both use `N_REDUCED_FEATURES=6` |
| Angle encoding | PennyLane `AngleEmbedding`, Y rotations | Confirmed, `quantum/circuit.py::build_quantum_layer` |
| Amplitude encoding | 3 qubits, 8 slots, zero padding | Confirmed, `quantum_encoding/encodings.py::AMPLITUDE_ENCODING_N_QUBITS=3`, `pad_with=0.0` |
| Basis encoding | 6 qubits, sign-threshold | Confirmed, `BASIS_ENCODING_N_QUBITS=6`, `quantize_to_bits_for_basis_encoding` |
| Ansatz | strongly entangling | Confirmed in every config.yaml |
| Circuit depth | 2 layers | Confirmed, `n_layers: 2` |
| Simulator | PennyLane `default.qubit` | Confirmed, `device: default.qubit` in every config |
| Differentiation | backpropagation | Confirmed, `diff_method: backprop` |

No discrepancy found between the master prompt's assumed configuration
and the actual repository state.

## 5. Frozen-encoder checkpoint linkage, verified

Each quantum/matched-classical run's `encoder_checkpoint.json` was
cross-checked against the `classical_full` checkpoint it claims to
reuse:

| Encoder | Checkpoint (seed42) | Used by matched_classical/angle_quantum/amplitude_quantum/basis_quantum (seed42)? |
|---|---|---|
| GraphSAGE | `experiments/classical_gnn/20261107T035936Z_hetero_graphsage_seed42` | Yes, all four groups |
| GAT | `experiments/classical_gnn/20261030T035302Z_gat_seed42` | Yes, all four groups |
| GCN | `experiments/classical_gnn/20261030T040720Z_gcn_seed42` | Yes, all four groups |

(Spot-checked seed42 directly; `BASELINE_MANIFEST.json`'s checksums
make the full-seed-range check reproducible on demand.)

## 6. Two generations of GAT/GCN primary runs found -- already documented, not a new discovery

`experiments/qgnn_v4/` contains BOTH a `20261029T163*` and a
`20261030T04*` generation of GAT/GCN primary matched-classical/quantum
runs. This is **pre-existing, already-documented history**
(`docs/phases/GAT_GCN_EXTENSION_PLAN.md`, `docs/results/
PHASE_04_MULTIPLE_COMPARISONS_EXPERIMENT_REPORT.md`): the `20261029`
generation predates a determinism fix
(`torch.use_deterministic_algorithms(True)`) later applied to the
training pipeline; the `20261030T04*` generation is the
determinism-fix-verified rerun, and is the one Phase 04's own
statistical-significance report already cites and this master prompt's
table's values trace to (confirmed in Section 2 above). The pre-fix
`20261029` generation was never deleted (historical-artifact
preservation, consistent with this project's standing convention) but
is not used by any reported number.

## 7. Files created this stage

- `docs/results/qgnn_research_validation/BASELINE_INVENTORY.md` (this file)
- `docs/results/qgnn_research_validation/BASELINE_MANIFEST.json`
- `docs/results/qgnn_research_validation/EXPERIMENT_PROTOCOL.md`
- `docs/results/qgnn_research_validation/EXPERIMENTAL_INTEGRITY_REPORT.md`
- `scripts/build_baseline_manifest.py`
- `tests/test_qgnn_research_validation_namespace.py`

No existing file was modified. No new training was run in this stage.
