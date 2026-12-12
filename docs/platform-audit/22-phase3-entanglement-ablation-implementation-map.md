# 22 — Phase 3A: Entanglement Ablation Implementation Map

Read-only audit, no production code changed. Covers the quantum
prediction-head/circuit implementation, existing ansatz/entanglement
options, existing experiment configs, and what Phase 3 (entanglement
contribution study) genuinely needs built vs. can reuse unmodified.

## Existing circuit implementation (as found, not assumed)

| Component | File | What it does |
|---|---|---|
| Data encodings (angle/amplitude/basis) | `src/scm_dataset/modeling/quantum_encoding/encodings.py` | `amplitude_embedding`, `basis_embedding`, `l2_normalize_for_amplitude_encoding`, `quantize_to_bits_for_basis_encoding`. `N_REDUCED_FEATURES=6`; amplitude uses `AMPLITUDE_ENCODING_N_QUBITS = ceil(log2(6)) = 3` qubits; angle/basis use 6 qubits. |
| Production circuit+ansatz builder | `src/scm_dataset/modeling/quantum_encoding/circuit_builder.py` (`build_encoding_quantum_layer`) | Composes an encoding with an ansatz from `quantum.circuit.ANSATZ_BUILDERS` only: `{"strongly_entangling": qml.StronglyEntanglingLayers, "basic_entangler": qml.BasicEntanglerLayers}`. Raises `ValueError` for anything else. |
| Production head | `src/scm_dataset/modeling/quantum_encoding/heads.py` (`QuantumEncodingHead`) | `Linear(in_dim, 6) -> encode -> quantum circuit -> Linear(n_qubits, 1)`. Used by every `experiments/quantum_encoding/results/` run (the real `amplitude_quantum` arm) and by the `angle_quantum` production runs under `experiments/qgnn_v4/` (same head, same default config). |
| Older, separate circuit module | `src/scm_dataset/modeling/quantum/circuit.py` (`build_quantum_layer`) | Angle-encoding-only (hardcoded `AngleEmbedding`). Four ansatz branches: `strongly_entangling`, `basic_entangler` (both `ANSATZ_BUILDERS`), plus two hand-built `CUSTOM_ANSATZE` — `hardware_efficient_ring` (RY+RZ per qubit, CNOT **ring**) and `reduced_entanglement` (RY per qubit, CNOT **chain**, no wraparound). Not reachable from `circuit_builder.py` (that module's own docstring states this explicitly: "out of scope here"). |
| Classical nonlinear matched control | `src/scm_dataset/modeling/qgnn_research_validation/nonlinear_control.py` (`NonlinearClassicalControl`, `CANDIDATE_CONFIGS`) | `Linear(128,6) -> Linear(6,hidden_dim) -> GELU -> Linear(hidden_dim,output_dim) -> Linear(output_dim,1)`. `nonlinear3_h1`/`nonlinear3_h2` (`output_dim=3`, matching amplitude's 3 qubits, target ~796 params) are the existing **C1 candidate** — already built, already trained. |
| Circuit costing | `src/scm_dataset/modeling/quantum_encoding/costing.py` (`circuit_metrics`) | `qml.specs(level="device")`-based gate/depth counter for `QuantumEncodingHead`. Hardcoded to that class and to `ANSATZ_BUILDERS`-only ansatze — cannot introspect a circuit with a non-`ANSATZ_BUILDERS` entanglement strategy. |
| Training/eval pipeline | `scripts/run_quantum_encoding_experiment.py`, `run_stage2_nonlinear_control_experiment.py`, `scripts/_analysis_common.py`, `scm_dataset.modeling.{graph_embedding_reduction,qgnn_v2,quantum.model}` | The established "freeze encoder checkpoint → extract embeddings → `build_v4_prepared` → `train_v2_head` → `evaluate_v2` → save run dir + multiseed-summary JSON" pattern every prior phase's quantum/classical-control experiments already use. |

## Existing entanglement strategies, and the gap

| Strategy | Entangling gate pattern | Where |
|---|---|---|
| `strongly_entangling` | `StronglyEntanglingLayers`'s own range-parameterized CNOT/CRot-style entangler | `circuit_builder.py`, `quantum/circuit.py` — **this IS the existing `amplitude_quantum`/`angle_quantum` production configuration** |
| `basic_entangler` | Ring CNOT (wraparound) | `circuit_builder.py`, `quantum/circuit.py` |
| `hardware_efficient_ring` | Ring CNOT (wraparound) | `quantum/circuit.py` only — angle-encoding-hardcoded, not usable with amplitude encoding |
| `reduced_entanglement` | Chain CNOT (no wraparound) | `quantum/circuit.py` only — angle-encoding-hardcoded |
| **No entanglement (zero two-qubit gates)** | — | **Does not exist anywhere in this repository.** Confirmed by reading every ansatz branch in both files: every one of the five existing options applies CNOT (or an equivalent entangling op) unconditionally. |

**Phase 3's Q1 experiment (amplitude encoding, no entangling gates) has
no existing code path.** This is the one genuinely new capability this
phase requires; everything else below is reuse.

## Mapping Phase 3's five configurations to what already exists

| Config | Requirement | Status |
|---|---|---|
| **Q1** — amplitude, no entanglement | New ansatz with zero 2-qubit gates | **New code required** (added: `quantum_encoding/ablation.py`, see below). **New 30-seed training required** for GraphSAGE/GCN (primary), GAT (secondary). |
| **Q2** — amplitude, ring entanglement | Ring CNOT at matched qubit count/depth | **No new code** — `basic_entangler` already is a ring entangler. **New 30-seed training required** (the existing `amplitude_quantum` production runs all use `strongly_entangling`, confirmed from every sampled `config.yaml`'s `quantum_encoding.ansatz: strongly_entangling`; no existing `basic_entangler` + amplitude run exists). |
| **Q3** — amplitude, strongly entangling | Same qubit count/depth as Q1/Q2 | **Already exists, exactly.** This is the production `amplitude_quantum` arm (`experiments/quantum_encoding/results/`, 30 seeds, all 3 encoders, confirmed in Phase 1/2's audits). **No new training.** |
| **Q4** — angle, strongly entangling | Match circuit resources where feasible | **Already exists, exactly.** This is the production `angle_quantum` arm (`experiments/qgnn_v4/`, 30 seeds, all 3 encoders). **No new training.** |
| **C1** — classical nonlinear matched control | Match trainable param count | **Already exists.** `nonlinear3_h1`/`nonlinear3_h2` (`experiments/qgnn_research_validation/stage2_classical_controls/`), confirmed present for all 3 encoders at 30 seeds each (31 run dirs per combination — one is a duplicate/rerun of the same seed, deduped by the existing "latest match wins" convention, same as every other phase). **No new training.** |

So of five required configurations, **only Q1 and Q2 require new
training**; Q3, Q4, and C1 are reused as-is from already-completed,
already-audited production runs. This materially reduces Phase 3's
compute budget relative to a naive full-matrix rerun.

## Parameter-count audit of the three entanglement strategies (amplitude encoding, n_qubits=3, n_layers=2)

Measured directly via `qml.specs` (not estimated), using the new
`ablation.py` module (next section):

| Entanglement | Trainable quantum params | Two-qubit gates | Total gates | Depth |
|---|---|---|---|---|
| none | 18 (3/qubit/layer, `Rot`) | 0 | 7 | 3 |
| ring | 6 (1/qubit/layer, `RX`) | 6 | 13 | 9 |
| strongly_entangling | 18 (3/qubit/layer, `Rot`) | 6 | 13 | 9 |

**Important limitation, stated now rather than discovered after
training:** Q1 (none) and Q3 (strongly_entangling) are parameter-matched
(18 trainable quantum params each) — the Q1-vs-Q3 comparison genuinely
isolates "entanglement, holding per-qubit expressivity fixed." **Q2
(ring) has only 6 trainable quantum parameters, a 3x reduction from
Q1/Q3** — because `BasicEntanglerLayers` uses a single rotation gate per
qubit per layer where `StronglyEntanglingLayers`/`NoEntanglementLayers`
use three (`Rot`). Any Q1-vs-Q2 or Q2-vs-Q3 difference is therefore
confounded by parameter count as well as by entanglement topology, and
Phase 3's report must say so explicitly rather than attribute such a
difference to "ring vs. none/strongly-entangling" alone.

## New code added (additive only — no existing file modified)

`src/scm_dataset/modeling/quantum_encoding/ablation.py`:
- `NoEntanglementLayers` — a PennyLane-template-duck-typed class (`.shape(n_layers, n_qubits)` + `__call__(weights, wires)`) applying `qml.Rot` per qubit per layer and nothing else.
- `build_ablation_quantum_layer(encoding_type, entanglement, ...)` — same `(torch_layer, n_qubits)` contract as `circuit_builder.build_encoding_quantum_layer`, parametrized by `entanglement` ∈ {none, ring, strongly_entangling}.
- `AblationQuantumEncodingHead` — `QuantumEncodingHead`-equivalent interface (`encode`/`forward`/`quantum_resource_summary`), so it drops into the existing `train_v2_head`/`evaluate_v2` pipeline unchanged.
- `ablation_circuit_metrics(...)` — `costing.circuit_metrics`-equivalent for the ablation head.

Nothing in `circuit_builder.py`, `heads.py`, `costing.py`, `quantum/circuit.py`, or any production script was edited.

## Potential implementation limitations (stated now, not discovered later)

1. **Ring vs. none/strongly-entangling parameter-count confound** (above) — reported as a limitation of the Q2 comparisons specifically, in every table where Q2 appears.
2. **Basis encoding is out of scope for Phase 3** (the task's configs only name angle/amplitude) — `ablation.py` supports it for completeness/future use but no basis-encoding ablation runs are planned.
3. **GAT/GCN checkpoint reuse**: Phase 3's new Q1/Q2 training reuses the SAME frozen GraphSAGE/GAT/GCN encoder checkpoints Phase 1/2 already used (via `find_latest_encoder_checkpoint`), so the graph encoder architecture and weights are provably unchanged — this is enforced structurally (the training script asserts `all(not p.requires_grad for p in encoder.parameters())`, identical to every prior phase's script), not just claimed.
4. **`default.qubit` CPU simulation only** — consistent with every prior phase's own settled choice (Phases 13-15's device-matrix investigation, cited in `QGNN_PAPER_RESULTS_TABLES.md` Table E); Phase 3 does not re-open that question and makes no quantum-hardware claims.
5. **Entanglement entropy / state-level diagnostics (Phase 3F)**: `default.qubit` can return `qml.density_matrix`, so a real reduced-density-matrix entanglement-entropy measurement is possible for small qubit counts (3 for amplitude, 6 for angle) and is computed directly from the statevector — not approximated from measured PauliZ expectation values, which do NOT by themselves certify entanglement (stated explicitly per the task's own terminology caution).
6. **Discovered while testing, not before (`tests/test_phase3_entanglement_ablation.py::test_amplitude_encoding_itself_can_be_entangled_even_with_no_ansatz_entanglement`): amplitude encoding's own state preparation can be entangled even under the "none" ansatz.** `AmplitudeEmbedding` maps an arbitrary normalized `2**n_qubits`-dimensional vector directly to a statevector; for `n_qubits=3` that is a generic 3-qubit state, which is generically entangled with zero ansatz contribution. Verified directly: a random L2-normalized 8-dim input produces nonzero reduced-subsystem entropy under the "none" ansatz. **This means Q1 ("no entanglement") is only guaranteed entanglement-free in its ANSATZ** — amplitude encoding's state preparation itself may already entangle qubits, so Q1 is not a true "zero entanglement anywhere in the circuit" control for amplitude encoding specifically. (Angle encoding's "none" configuration IS fully product-state, confirmed to float64 precision — `test_no_entanglement_circuit_has_zero_entanglement_entropy_for_angle_encoding`.) Phase 3's report states this explicitly rather than claiming Q1 isolates "zero entanglement" for the amplitude arm.
