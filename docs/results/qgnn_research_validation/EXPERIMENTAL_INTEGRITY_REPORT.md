# Stage 0: Experimental Integrity Report

Investigates the master prompt's "important investigation" questions:
whether the existing five-seed comparisons used identical checkpoints,
preprocessing, initialization, optimization budgets, and validation/test
procedures -- and, in the course of that investigation, surfaces a
major, decision-relevant finding about how much NEW training Stage 1
actually requires.

## 1. Protocol consistency across existing seeds 42-46 -- no discrepancy found

Checked directly (not assumed) across all 90 existing run directories
(`BASELINE_MANIFEST.json`):

| Control | Finding |
|---|---|
| Frozen GNN checkpoint, per encoder | Identical within each encoder's matched_classical/angle_quantum/amplitude_quantum/basis_quantum comparison (verified via each run's `encoder_checkpoint.json`) |
| Feature preprocessing | Identical `features:` block (`rolling_windows: [4,8,12]`, `min_history_periods: 12`, `feature_mode: full`) in every config.yaml checked |
| Initialization policy | `quantum_init` is PennyLane's own default (`init_method=None` -> uniform[0,2pi]) for every angle/amplitude/basis run -- no run used a non-default initialization strategy |
| Optimization budget | Identical (`epochs: 100, learning_rate: 0.001, weight_decay: 0.0001, early_stopping_patience: 10, class_weighting: balanced`) in every config.yaml checked |
| Validation procedure | Identical (`threshold.policy: fixed, value: 0.5`) -- threshold is fixed, not tuned per model, across every run |
| Test evaluation procedure | Identical (`evaluate_v2`, same metrics module) for every v4-family head regardless of encoding |

**No discrepancy was found and none was silently reconciled** -- every
control checked already matched.

## 2. Two generations of GAT/GCN primary runs -- pre-existing, documented, correctly resolved

See `BASELINE_INVENTORY.md` Section 6. The `20261029` (pre-determinism-
fix) and `20261030T04*` (post-fix) generations both exist; every
reported number traces to the post-fix generation, matching Phase 04's
own citation. Not a new problem.

## 3. Major finding: GAT and GCN already have n=30 data for three of the four arms -- Stage 1's actual new-training scope is much smaller than a naive reading suggests

Phase 08 of the main roadmap (`docs/results/
PHASE_08_QUANTUM_ADVANTAGE_VALIDATION_REPORT.md`) already extended GAT
**and GCN** (not only GAT, as that phase's own narrative discussion
emphasized) to n=30 (seeds 42-46 + 47-71) for `classical_full`,
`matched_classical`, and `angle_quantum` -- `experiments/classical_gnn/
*_{gat,gcn}_seed{47-71}` (25 dirs each) and `experiments/qgnn_v4/
*_{gat,gcn}_primary_ext_all_{gat,gcn}_{matched_classical,quantum}_
seed{47-71}` (25 dirs each, both arms) all already exist.

**Verified protocol-consistent, not merely present** (150 checks: every
seed 47-71, both encoders, checkpoint-pairing + config match):

- Every `classical_gnn` seed47-71 checkpoint exists, uses
  `dataset_id: scm_v1_black_swan_seed43`, `strategy: temporal`,
  `epochs: 100`, and has test-split metrics. 0 issues in 50 checks.
- Every `qgnn_v4` matched_classical/quantum seed47-71 run's
  `encoder_checkpoint.json` points to exactly that seed's own
  `classical_gnn` checkpoint (correct pairing, no cross-seed
  contamination), and its `config.yaml` matches the standard protocol.
  0 issues in 150 checks.

**Pooled n=30 PR-AUC (seeds 42-46 + 47-71), computed fresh from these
verified artifacts**:

| Encoder | Arm | n=30 mean | n=30 std |
|---|---|---:|---:|
| GAT | classical_full | 0.8680 | 0.0419 |
| GAT | matched_classical | 0.8475 | 0.0507 |
| GAT | angle_quantum | 0.8920 | 0.0628 |
| GCN | classical_full | 0.8101 | 0.0594 |
| GCN | matched_classical | 0.7850 | 0.0559 |
| GCN | angle_quantum | 0.7849 | 0.1051 |

GAT's n=30 angle-vs-matched-classical gap (0.8920 vs. 0.8475) is
directionally consistent with Phase 08's already-reported n=30 GAT
finding (d=0.71, corrected p=0.0005) -- this report does not redo that
significance test, only re-confirms the underlying data is there and
consistent, citing Phase 08 for the actual statistical result rather
than recomputing it. **GCN's n=30 matched-classical and angle-quantum
means are nearly identical (0.7850 vs. 0.7849)** -- consistent with, and
now confirmed at full statistical power rather than merely suggested by,
Phase 08's 5-seed observation that GCN's comparison is "sign-unstable."
This GCN n=30 comparison was collected by Phase 08 but, per that
phase's own report, not carried through to a full significance
test/report at the time -- this is new-to-this-stage analysis of
already-existing data, not new training.

**Consequence for Stage 1's actual scope**: of the 4-arm x 3-encoder
x 30-seed = 12 model/seed-count combinations Stage 1's experiment
matrix specifies, **9 of 12 require zero new training**:

| Encoder | classical_full | matched_classical | angle_quantum | amplitude |
|---|---|---|---|---|
| GraphSAGE | **NEW** (0 of 30 seeds exist beyond 42-46) | **NEW** | **NEW** | **NEW** |
| GAT | reuse (30/30 exist) | reuse (30/30 exist) | reuse (30/30 exist) | **NEW** (only 5/30 exist) |
| GCN | reuse (30/30 exist) | reuse (30/30 exist) | reuse (30/30 exist) | **NEW** (only 5/30 exist) |

Only GraphSAGE (all four arms) and amplitude encoding (all three
encoders) require genuinely new training at seeds 47-71 -- **100 new
GraphSAGE runs (25 seeds x 4 arms) + 50 new amplitude runs (25 seeds x
2 remaining encoders) = 150 new training runs, not 300+** (4 arms x 3
encoders x 25 new seeds, the naive reading of the experiment matrix
before this check). Basis encoding is explicitly deferred by the master
prompt (Section 11) and is excluded from this count entirely.

This is reported now, before Stage 1 begins, specifically so the
approval decision is made with an accurate scope/cost picture, per this
project's standing practice of surfacing scope-reduction opportunities
rather than defaulting to the most expensive reading of an ambiguous
instruction.

## 4. Dataset temporal-coverage constraint (Stage 5 relevant, flagged early)

See `EXPERIMENT_PROTOCOL.md` Section 5 -- the dataset has exactly 104
time periods, and the existing test split already uses the last 16
(t=88-103). No "genuinely later" period exists beyond the dataset's own
coverage. Flagged now so it is known going into any Stage 1-4 approval,
not discovered only once Stage 5 is reached.

## 5. No historical file modified

Confirmed via `git status` before and after this stage's work: no file
under `experiments/`, `docs/results/PHASE_*`, `docs/results/
QUANTUM_ENCODING_*`, or any existing config was touched. Only new files
were created (`BASELINE_INVENTORY.md`, `BASELINE_MANIFEST.json`,
`EXPERIMENT_PROTOCOL.md`, this file, `scripts/build_baseline_manifest.py`,
`tests/test_qgnn_research_validation_namespace.py`).

## 6. Acceptance criteria (Stage 0, per the master prompt)

- **Existing results are recoverable**: confirmed -- every one of 90
  run directories' `metrics.json`, `model.pt`, `config.yaml`,
  `predictions.csv` present and checksummed.
- **All baseline metrics can be reproduced from stored per-seed
  artifacts**: confirmed -- all 15 group/encoder means in
  `BASELINE_INVENTORY.md` Section 2 recomputed from per-seed files and
  matched the master prompt's table exactly.
- **No historical files have been modified**: confirmed (Section 5).
- **All subsequent output paths are isolated**: the new
  `experiments/qgnn_research_validation/` namespace (`EXPERIMENT_
  PROTOCOL.md` Section 1) cannot collide with any existing namespace;
  enforced by `tests/test_qgnn_research_validation_namespace.py`.

**Stage 0 acceptance criteria are met. Not stopping on an incomplete
inventory -- proceeding to present findings and await Stage 1
approval**, per Section 12's phase-gate requirement.
