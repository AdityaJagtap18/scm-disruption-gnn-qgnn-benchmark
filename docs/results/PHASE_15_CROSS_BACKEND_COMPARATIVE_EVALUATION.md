# Phase 15: Cross-Backend Comparative Evaluation

Extended roadmap (Phases 08-15), Phase 15 -- the final phase of this
roadmap. No detailed phase-prompt file exists for Phase 15 in this
repository (unlike Phases 00-07); the user approved treating it as the
**consolidation phase for the Phase 13-14 GPU/quantum-simulation
investigation sub-arc**, the same role Phase 07 played for Phases
00-06, given Phase 15's one-line roadmap title ("cross-backend
comparative evaluation") and its position immediately after Phase 13
(PennyLane GPU) and Phase 14 (CUDA-Q). This scoping choice is stated
explicitly here since it is an inference, not a quoted prior
specification.

## 1. Objective

Consolidate Phase 13's and Phase 14's separately-gathered backend
findings into one cross-backend table, run one additional lightweight
numerical sanity check that was not needed by either phase individually
(CUDA-Q's own two targets agreeing with each other), and state one
unified final recommendation for this project's quantum-circuit backend
choice -- closing the Phase 13-15 investigation sub-arc.

## 2. Backends examined across Phases 13-15

| Backend | Differentiation | Measured in | What was measured |
|---|---|---|---|
| `default.qubit` | `backprop` | Phase 13 | forward+backward (real training step) |
| `lightning.qubit` (CPU) | `adjoint` | Phase 13 | forward+backward |
| `lightning.gpu` (GPU) | `adjoint` | Phase 13 | forward+backward |
| CUDA-Q `nvidia` (GPU, cuStateVec fp32) | n/a (no gradient bridge built) | Phase 14 | forward only |
| CUDA-Q `qpp-cpu` (CPU) | n/a (no gradient bridge built) | Phase 14 | forward only |

The PennyLane backends (row 1-3) were already fully apples-to-apples
with each other within Phase 13 (same circuit, same batch grid, real
forward+backward timing). CUDA-Q's two rows measure forward-only time,
since Phase 14 judged building a working, trainable gradient bridge for
CUDA-Q (no PyTorch-native gradient method exists for it) to be out of
scope for a technology-assessment phase. This report keeps that
distinction explicit throughout -- see Section 3's `measurement_type`
column -- rather than ever presenting a forward-only number next to a
forward+backward number as if they were the same kind of measurement.

## 3. Consolidated cross-backend table

`scripts/run_phase15_cross_backend_consolidation.py` reads both phases'
existing benchmark CSVs (no new heavy benchmark was run) and writes
`experiments/recalibration/phase15_cross_backend_table.csv` (105 rows:
45 from Phase 13, 30 measured + 30 restated-as-estimate from Phase 14).

**Measured forward+backward time (seconds), this project's circuit size
(6 qubits)**:

| batch_size | default.qubit | lightning.qubit | lightning.gpu |
|---:|---:|---:|---:|
| 1 | 0.0069 | 0.0090 | 0.0129 |
| 32 | 0.0076 | 0.0833 | 0.3819 |
| 256 | 0.0309 | 0.7472 | 2.9475 |

**Measured forward-only time (seconds), 6 qubits** (CUDA-Q; no
comparable PennyLane forward-only column is shown since Phase 13 only
measured combined forward+backward for PennyLane):

| batch_size | cudaq.nvidia | cudaq.qpp-cpu |
|---:|---:|---:|
| 1 | 0.00053 | 0.0480 |
| 32 | 0.0207 | 1.8580 |
| 256 | 0.1613 | 4.0963 |

**Estimated forward+backward time via parameter-shift (seconds), 6
qubits** -- restating Phase 14's own estimate, labeled as an estimate
throughout, never merged with the measured rows above:

| batch_size | cudaq.nvidia (estimated) | cudaq.qpp-cpu (estimated) |
|---:|---:|---:|
| 1 | 0.0451 | 4.0802 |
| 32 | 1.7579 | 157.9316 |
| 256 | 13.7145 | 348.1847 |

**Cross-backend ranking at this project's actual scale (batch=256, 6
qubits), fastest to slowest**: `default.qubit`+`backprop` (0.031s,
measured) < `lightning.qubit`+`adjoint` (0.747s, measured) <
`lightning.gpu`+`adjoint` (2.95s, measured) < CUDA-Q `nvidia`+
parameter-shift (13.71s, **estimated**) < CUDA-Q `qpp-cpu`+
parameter-shift (348.18s, **estimated**). `default.qubit`+`backprop` is
the fastest backend examined across both phases, by roughly two orders
of magnitude over the nearest GPU-backed alternative and nearly three
orders of magnitude over the CUDA-Q estimate.

## 4. CUDA-Q internal cross-target numerical check

`scripts/run_phase15_cudaq_cross_target_check.py` (run in the same
isolated, throwaway venv used throughout Phases 14-15, confirmed to be
the only relevant process running at the time -- the contamination
incident from Phase 14 was not repeated): 10 random parameter sets on
this project's 6-qubit circuit, observable `Z0+Z2+Z5`, comparing CUDA-Q's
`nvidia` (fp32 cuStateVec) and `qpp-cpu` (CPU) targets.

```
max |nvidia - qpp-cpu| expectation-value difference: 3.23e-07
all differences: ['6.96e-08', '1.00e-07', '2.75e-09', '3.23e-07', '8.82e-08',
                   '8.73e-08', '1.57e-07', '3.64e-08', '2.31e-07', '2.06e-08']
```

All differences are at or below ~3e-7, consistent with the expected
float32-vs-float64 precision gap between the `nvidia` target's
fp32-by-default `custatevec_fp32` simulator and `qpp-cpu`'s higher-
precision CPU simulation -- **CUDA-Q's own two targets are numerically
consistent with each other**, within the precision each is documented
to use. No full gate-for-gate numerical equivalence check against
PennyLane's circuits was attempted: it would require hand-building a
matching ansatz in CUDA-Q's kernel DSL (which has no built-in equivalent
to `qml.StronglyEntanglingLayers`) for no decision-relevant benefit,
since both PennyLane-Lightning-GPU and CUDA-Q are already rejected on
performance grounds regardless of whether their numerics would agree.

## 5. Unified recommendation

Consolidating Phases 13, 14, and this phase's own findings:

**Keep `default.qubit`+`backprop`** (`configs/qgnn_v4.yaml`'s existing,
unchanged setting) as this project's quantum-circuit simulation backend.
This is now confirmed, not merely assumed, across every backend examined
in this three-phase investigation:

- It is the fastest measured option at every qubit count (4-12) and
  batch size (1/32/256) tested in Phase 13, by 1.6x-340x over
  `lightning.gpu` depending on configuration.
- CUDA-Q, examined independently in Phase 14, does not change this
  conclusion: its lower per-call overhead does not survive its lack of
  an adjoint-equivalent gradient method, and its estimated full
  training-step cost is itself ~4-11x worse than the already-rejected
  `lightning.gpu` across the batch sizes checked here.
- No GPU-backed backend's "batching" feature (PennyLane's lack of
  native broadcasting for Lightning devices; CUDA-Q's multi-GPU-only
  batching) provides a path to closing the gap on this project's
  single-GPU machine.
- This project's circuit (6 qubits, 2-layer ansatz) is far below the
  scale (commonly cited past ~20-25 qubits for exact simulation, and
  requiring either multi-GPU resources or an as-yet-unbuilt efficient
  gradient method for CUDA-Q) where any GPU-backed alternative examined
  here would be expected to become competitive.

**This closes the Phase 13-15 investigation.** No further
GPU/quantum-simulator-backend work is recommended for this project
unless its circuit scale changes substantially (many more qubits) or a
new SDK/library emerges with both native input-batching and a
backprop/adjoint-equivalent gradient method compatible with this
project's PyTorch training loop -- neither of which exists in the
software examined here.

## 6. Limitations

- Phase 15 did not re-benchmark anything from Phase 13; the consolidated
  table (Section 3) is a read-only merge of both phases' existing CSVs.
- The CUDA-Q "forward+backward (estimated)" rows restate Phase 14's own
  parameter-shift projection; no additional estimation method or
  cross-check of that estimate was performed in this phase.
- The cross-target numerical check (Section 4) does not establish
  cross-SDK (CUDA-Q vs. PennyLane) numerical equivalence -- only
  CUDA-Q's internal self-consistency. This is a narrower, cheaper claim,
  judged sufficient given that neither SDK is being adopted either way.
- As in Phases 13-14, no claim is made about backend behavior at
  substantially larger qubit counts or multi-GPU configurations, since
  neither applies to this project's current or planned scope.

## 7. Research findings summary

1. `default.qubit`+`backprop` is confirmed the fastest backend across
   every PennyLane and CUDA-Q configuration examined across Phases
   13-15, by 1.6x to nearly three orders of magnitude depending on
   comparison.
2. CUDA-Q's own `nvidia` and `qpp-cpu` targets agree numerically with
   each other to ~3e-7, consistent with their documented fp32/fp64
   precision difference -- CUDA-Q is internally self-consistent, even
   though it is not being adopted.
3. The Phase 13-15 investigation closes with a single unified
   recommendation: keep the existing `default.qubit`+`backprop`
   configuration; no project file needs to change as a result.

## Sources

(Carried over from Phases 13-14; no new external sources were consulted
in this phase.)
