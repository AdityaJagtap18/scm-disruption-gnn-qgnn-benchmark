# QGNN Research Validation, Statistical Robustness, Quantum Representation Analysis & Temporal Generalization — Master Summary

One self-contained, end-to-end narrative of the entire master prompt
(Stages 0-6), from first audit to final conclusions. Every stage's own
detailed report, statistics CSV, and sign-off remain the authoritative
source and are linked inline; this document exists so the whole
journey can be read in one place without opening six separate files.

**Status: COMPLETE.** All six stages executed, each individually
approved before work began, no scope expansion beyond what was
approved at each gate.

---

## 0. Why this master prompt existed

The preceding "Quantum Encoding, Circuit Costing & Transpilation"
extension had already shown amplitude encoding reaching comparable or
slightly higher PR-AUC than angle encoding, at only 5 seeds per arm —
not enough statistical power to trust as a real effect, no
parameter-matched classical control, no analysis of *why* amplitude's
representations might differ, no check on whether its resource
efficiency was a general property or an artifact of its smaller native
qubit count, and no check on whether any of it would hold up on a
different time window. This master prompt's six stages exist to close
each of those five gaps, in order, never skipping a gate.

---

## Stage 0 — Baseline inventory and integrity audit

**Goal:** before planning any new training, establish exactly what
already-existing, already-verified data could be reused, and audit it
for protocol consistency.

**What was done:** every one of the 90 pre-existing run directories
relevant to this effort (from the earlier Phases 00-15 roadmap and the
Quantum Encoding extension) was checksummed (SHA-256,
`BASELINE_MANIFEST.json`) and its protocol parameters compared against
this master prompt's own namespace/naming scheme
(`EXPERIMENT_PROTOCOL.md`).

**Key finding:** GAT and GCN already had verified n=30 data for three
of the nine comparisons Stage 1 was about to plan from scratch
(`classical_full`/`matched_classical`/`angle_quantum`, inherited from
Phase 08). A fresh GCN n=30 pooled comparison was computed on the spot
from this existing data: `matched_classical` 0.7850 vs. `angle_quantum`
0.7849 — essentially tied. This single audit step **cut Stage 1's
actual new-training scope roughly in half** before any new training
began.

**Also flagged here, resolved only partially by Stage 5:** this
dataset has exactly 104 time periods, and the primary split's test
window already uses the last 16 — there is no genuinely later period
available for a future temporal-generalization test. This limitation
was documented up front, not discovered mid-stream.

Full detail: `BASELINE_INVENTORY.md`, `BASELINE_MANIFEST.json`,
`EXPERIMENT_PROTOCOL.md`, `EXPERIMENTAL_INTEGRITY_REPORT.md`.

---

## Stage 1 — Statistical validation at n=30

**Goal:** settle, with real statistical power, whether amplitude
encoding actually outperforms angle encoding, full-capacity classical
controls, and matched-capacity classical controls.

**What was done:** 150 new training runs at seeds 47-76 (100 for
GraphSAGE across all four arms; 50 for GAT/GCN, amplitude only, since
Stage 0 had already secured the other three arms). A new statistical
primitive — `paired_permutation_test` (sign-flip, validated against a
hand-derived n=2 exhaustive-permutation example before being trusted on
real data) — was added alongside the project's existing paired
t-test/Wilcoxon/Holm-Bonferroni/effect-size machinery.

**Key findings** (Holm-corrected within a 9-comparison family):
- **Amplitude beats matched_classical for all three encoders** —
  GraphSAGE d=0.843 (p=0.0016), GAT d=0.874 (p=0.0009), GCN d=0.570
  (p=0.023). The one unambiguous result of this stage.
- Amplitude beats classical_full for GraphSAGE (d=0.643, p=0.011) and
  GAT (d=0.543, p=0.034), **not** for GCN (d=0.234, p=0.42).
- **Amplitude does NOT beat angle encoding for any encoder** —
  GraphSAGE p=0.24, GAT p=0.77 (point estimate actually negative,
  d=-0.055), GCN p=0.084 (closest, still short).

Full detail: `STATISTICAL_VALIDATION_REPORT.md`,
`STATISTICAL_RESULTS.csv`, `PAIRED_SEED_DIFFERENCES.csv`,
`CONFIDENCE_INTERVALS.csv`.

---

## Stage 2 — Parameter-matched nonlinear classical control

**Goal:** `matched_classical` (781 params, `relu_no_params` core — a
capacity *floor*, not a parameter-matched control) is not a fair enough
comparison on its own. Build a genuinely parameter-matched *nonlinear*
classical control and test against it too.

**What was done:** since amplitude's 796 and angle's 817 total
trainable parameters cannot be hit exactly by an integer-hidden-dim
MLP, both of the two closest-achievable configs for amplitude
(`nonlinear3_h1`=791, `nonlinear3_h2`=801) were trained and tested
rather than arbitrarily picking one, plus the closest config for angle
(`nonlinear6_h2`=813). 270 new runs (3 configs × 3 encoders × 30
seeds).

**Key findings:**
- Amplitude beats both nonlinear configs for GraphSAGE (d=0.824/0.881,
  both p<0.002) and GAT (d=0.778/0.845, both p<0.002).
- For GCN, significant only at the closer config `nonlinear3_h1`
  (d=0.635, p=0.006), not at `nonlinear3_h2` (d=0.368, p=0.156).
- Angle beats its own nonlinear control (`nonlinear6_h2`) only for GAT
  (d=0.522, p=0.030) — not for GraphSAGE (p=0.156) or GCN, where the
  point estimate is slightly *negative* (d=-0.199).

Full detail: `CLASSICAL_CONTROL_ARCHITECTURES.md`,
`FAIR_COMPARISON_AUDIT.md`, `CLASSICAL_VS_QUANTUM_REPORT.md`/`.csv`,
`PARAMETER_COUNT_REPORT.csv`.

---

## Stage 3 — Quantum representation analysis

**Goal:** Stage 1-2 settled *whether* amplitude helps; this stage asks
*why*, by looking directly at what the quantum circuits actually
produce, not just the final prediction.

**What was done:** read-only against Stage 1's already-trained models
(no retraining) — extracted each model's raw quantum expectation values
for 180 combinations (3 encoders × 2 arms × 30 seeds), verified the
extraction reproduces the real forward pass exactly (max diff 3e-8
against a saved run's own predictions). Measured silhouette score
(dimensionality-agnostic class separability, unlike raw centroid
distance which isn't comparable across differing qubit counts), a
linear-probe classifier trained directly on the expectation values, and
sensitivity to small (eps=0.01) input perturbations.

**Key findings** (all three encoders, consistently):
- Amplitude's representations are far more separable: silhouette
  0.778-0.857 vs. angle's 0.611-0.661, **and** far more stable across
  seeds (3-4x lower variance).
- Amplitude's representations are **less** sensitive to small input
  perturbations (0.0051-0.0063 vs. angle's 0.0077-0.0091) — more
  robust, not just more separable.
- A linear probe on the raw expectation values nearly matches the final
  trained head's own test ROC-AUC (gap 0.0008-0.017 for every
  combination) — most of the discriminative signal is already present
  before the final layer.
- Amplitude's state vector has L2-norm exactly 1.0 (discards all input
  magnitude information) vs. angle's ~4.4-5.0 (keeps some) — a
  structural difference, not incidental.
- No evidence amplitude helps GCN disproportionately more than
  GAT/GraphSAGE (the silhouette gap is comparable: +0.167/+0.196/+0.166).

Full detail: `QUANTUM_REPRESENTATION_ANALYSIS.md`,
`QUANTUM_REPRESENTATION_STATISTICS.csv`,
`REPRESENTATION_FEATURE_STATISTICS.csv`,
`REPRESENTATION_PROBE_RESULTS.csv`,
`REPRESENTATION_PERTURBATION_SENSITIVITY.csv`,
`QUANTUM_EXPECTATION_VALUES/`.

---

## Stage 4 — Controlled qubit-budget experiment

**Goal:** amplitude (3 native qubits) has consistently looked cheaper
than angle (6 native qubits) throughout this project. Is that because
amplitude encoding is inherently more resource-efficient, or simply
because it happens to use fewer qubits here? This is the one question
in the whole effort that a genuinely novel controlled experiment was
needed to answer.

**What was done:** 90 new training runs (3 encoders × 30 seeds) using
amplitude encoding forced to pad out to 6 qubits — the same budget as
angle — via `AmplitudeEncodingHeadAtNQubits`. Circuit costs were
measured both with PennyLane's own `qml.specs` and with Qiskit
transpilation (`CouplingMap.from_line`, linear nearest-neighbor
connectivity) for real, measured gate counts rather than PennyLane's
opaque amplitude-encoding primitive.

**Key finding — the single most decisive result of the entire
validation effort:**

| Configuration | Qubits | Transpiled 2-qubit gates | Depth | Total gates |
|---|---:|---:|---:|---:|
| Native angle | 6 | 38 | 47 | 98 |
| Native amplitude | 3 | 20 | 38 | 63 |
| **Controlled amplitude @ 6 qubits** | 6 | **217** | **392** | **501** |

Padding amplitude out to 6 qubits costs **5-8x more** on every axis
than either native configuration — with **no PR-AUC benefit** over
native 3-qubit amplitude (GraphSAGE 0.851 vs. 0.860; GAT 0.882 vs.
0.889; GCN 0.820 vs. 0.827 — flat or marginally worse). This proves
amplitude's resource efficiency throughout this project has been a
consequence of its smaller **native** qubit count (consistent with
theoretical O(2^n) state-preparation scaling) — not a general property
of amplitude encoding as a strategy.

Full detail: `QUANTUM_RESOURCE_COMPARISON.md`,
`CIRCUIT_COST_BREAKDOWN.csv`, `TRANSPILATION_RESULTS.csv`.

---

## Stage 5 — Temporal generalization

**Goal:** does the amplitude advantage (Stages 1-4) hold up outside the
one time window it was found on?

**What was done:** since no genuinely later period exists beyond this
dataset's own 104 time periods (flagged already in Stage 0), two
rolling-origin windows were built entirely within the existing range —
reusing the existing, unmodified `temporal_split()` function at smaller
horizons, with an `"excluded"` label (verified, not assumed, to never
touch the saved split file on disk) for periods beyond each window's
own cutoff:

| Split | Train | Validation | Test | Test positive rate |
|---|---|---|---|---:|
| Primary (existing) | t=0-72 | t=73-87 | t=88-103 | — |
| Rolling1 (new) | t=0-41 | t=42-50 | t=51-59 | 3.3% |
| Rolling2 (new) | t=0-55 | t=56-67 | t=68-79 | 7.0% |

A **fresh encoder was trained from scratch for every rolling split**
(the primary split's checkpoints had already seen data later than
either rolling window's test cutoff — reusing them would leak future
information). 120 new runs (2 splits × 3 encoders × 5 seeds × 4 arms).
**5 seeds, not 30** — an explicit, user-approved scope decision given
GAT's estimated ~22min/seed cost at the time (in the event, rolling-
split GAT training ran far faster, ~35-58s/seed, since smaller windows
need less per-epoch compute — documented as a correction, not silently
re-run at a larger seed count after the fact).

**Key finding:** PR-AUC moves in **near-lockstep for all four arms**
across the three windows (primary ~0.8-0.9, Rolling1 ~0.02-0.09,
Rolling2 ~0.51-0.55) — a 10-20x swing driven by training-data
availability, not encoding choice. Amplitude's relative ranking versus
matched-classical and angle is inconsistent across windows and
encoders (clearly highest for GraphSAGE in the most data-starved
window, but behind angle for GAT and GCN in that same window). **None
of the 12 within-window statistical comparisons survive Holm
correction** (all Holm-adjusted p ≥ 0.75) — expected at n=5, and read
as "not detected at this sample size," not as evidence against
generalization. **Honest verdict: inconclusive, not resolved either
way** — the two rolling windows confound "different time period" with
"much less training data," a confound Stage 0 had already flagged as a
risk.

Full detail: `TEMPORAL_GENERALIZATION_PROTOCOL.md`,
`TEMPORAL_GENERALIZATION_REPORT.md`,
`TEMPORAL_GENERALIZATION_RESULTS.csv`,
`TEMPORAL_GENERALIZATION_STATISTICAL_TESTS.csv`,
`TEMPORAL_SPLIT_MANIFEST.json`.

---

## Stage 6 — Final consolidation

**Goal:** synthesize everything above into the master prompt's required
answer set — no new training or computation, pure synthesis.

**What was produced:**
- All 12 of the master prompt's explicit research questions, answered
  directly, each tagged with a four-tier evidence classification
  (Strongly supported / Supported but requiring further validation /
  Inconclusive / Not supported) — see
  `QGNN_FINAL_RESEARCH_VALIDATION_REPORT.md`.
- Six separate comparative tables (never compressed into one score):
  predictive performance, significance/effect size, representation
  quality, circuit resources, execution cost, temporal generalization —
  see that same report, or the clean publication-ready version in
  `QGNN_PAPER_RESULTS_TABLES.md`.
- `QGNN_RESEARCH_RESULTS.csv` — every numeric result from Stages 1-5 in
  one tidy long-format file.
- `QGNN_RESEARCH_LIMITATIONS.md` — every limitation flagged across all
  six stages, organized by theme.
- `QGNN_RESEARCH_REPRODUCIBILITY.md` — the exact command sequence to
  regenerate every number above, stage by stage, with the full
  dependency chain between stages made explicit.

---

## The whole project's answer, in one paragraph

Amplitude encoding (3 native qubits) delivers a real, statistically
robust predictive advantage over matched-capacity and (mostly)
parameter-matched classical controls, and produces genuinely more
separable and more perturbation-robust quantum representations, for
all three GNN encoders tested. It does **not** reliably outperform
angle encoding (6 native qubits) on raw predictive performance for any
encoder. Its resource-efficiency advantage over angle encoding is real
at native configuration but is a direct consequence of using fewer
qubits — not a general property of the amplitude-encoding strategy — a
controlled experiment padding it to the same qubit budget as angle
makes it 5-8x *more* expensive with no performance gain. Whether any of
this generalizes beyond the one time window it was measured on remains
genuinely unresolved: the only two additional windows available in this
single-instance dataset are both more data-starved than the original,
confounding "different period" with "less data," and the resulting
tests are underpowered at n=5. No quantum computational-advantage claim
is made or implied anywhere in this work — every circuit is a classical
simulation on tiny qubit counts, and GPU/CUDA-Q backends were
independently benchmarked (the separate, earlier Phases 13-15) and
found slower or infeasible for every workload tried.

---

## Index of every file this master prompt produced

All under `docs/results/qgnn_research_validation/` unless noted.

| Stage | Reports | Data |
|---|---|---|
| 0 | `BASELINE_INVENTORY.md`, `EXPERIMENT_PROTOCOL.md`, `EXPERIMENTAL_INTEGRITY_REPORT.md` | `BASELINE_MANIFEST.json` |
| 1 | `STATISTICAL_VALIDATION_REPORT.md` | `STATISTICAL_RESULTS.csv`, `PAIRED_SEED_DIFFERENCES.csv`, `CONFIDENCE_INTERVALS.csv`, `.../stage1_statistical_validation/per_seed_metrics.csv` |
| 2 | `CLASSICAL_CONTROL_ARCHITECTURES.md`, `FAIR_COMPARISON_AUDIT.md` | `CLASSICAL_VS_QUANTUM_REPORT.csv`, `PARAMETER_COUNT_REPORT.csv` |
| 3 | `QUANTUM_REPRESENTATION_ANALYSIS.md` | `QUANTUM_REPRESENTATION_STATISTICS.csv`, `REPRESENTATION_FEATURE_STATISTICS.csv`, `REPRESENTATION_PROBE_RESULTS.csv`, `REPRESENTATION_PERTURBATION_SENSITIVITY.csv`, `QUANTUM_EXPECTATION_VALUES/` |
| 4 | `QUANTUM_RESOURCE_COMPARISON.md` | `CIRCUIT_COST_BREAKDOWN.csv`, `TRANSPILATION_RESULTS.csv` |
| 5 | `TEMPORAL_GENERALIZATION_PROTOCOL.md`, `TEMPORAL_GENERALIZATION_REPORT.md` | `TEMPORAL_GENERALIZATION_RESULTS.csv`, `TEMPORAL_GENERALIZATION_STATISTICAL_TESTS.csv`, `TEMPORAL_SPLIT_MANIFEST.json` |
| 6 | `QGNN_FINAL_RESEARCH_VALIDATION_REPORT.md`, `QGNN_RESEARCH_LIMITATIONS.md`, `QGNN_PAPER_RESULTS_TABLES.md`, `QGNN_RESEARCH_REPRODUCIBILITY.md`, **this document** | `QGNN_RESEARCH_RESULTS.csv` |

Code: `src/scm_dataset/modeling/qgnn_research_validation/` (statistics,
nonlinear controls, representation extraction, controlled qubit
budget), `scripts/run_stage{1..6}_*.py`,
`tests/test_qgnn_research_validation_*.py`,
`tests/test_stage5_rolling_split.py`.

Tracking: `prompts/RESEARCH_EXECUTION_STATUS.md` and
`docs/results/GAT_GCN_FINAL_RESULTS.md` (Section 26) both carry a
pointer entry for this master prompt.
