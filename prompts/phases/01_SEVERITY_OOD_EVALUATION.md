# Phase 01 — GAT/GCN Severity and OOD Evaluation

**Depends on:** Phase 00 (`prompts/00_REPOSITORY_AUDIT.md`) — read it first.
**Blocks:** Phase 02 (needs this phase's GAT/GCN checkpoints), Phase 03
(needs this phase's test-split predictions), Phase 07.
**Protocol:** follow `prompts/EXECUTION_PROTOCOL.md` exactly. Do not skip
Step B's approval gate.

## Purpose

Evaluate GAT and GCN under severity/OOD conditions. Per the audit, this is
the highest-priority experimental gap: `configs/gat_severity.yaml` and
`configs/gcn_severity.yaml` exist, but zero matching run directories exist
under `experiments/classical_gnn/` or `experiments/qgnn_v4/`.

## Scope

1. Before any new code: confirm with the user whether to commit the current
   uncommitted GAT/GCN extension state first (audit §9 risk 1). Running new
   experiments on top of uncommitted baseline code with no safety net is a
   real risk — raise it, don't silently proceed either way.
2. Re-verify, independently, that the severity split is not accidentally
   equivalent to the temporal split for the dataset(s) you will use. The
   audit (§3) cites a prior "zero-mismatch" check in
   `docs/results/QGNN_V4_PHASE2B_EXTENDED_METRICS.md` using
   `_analysis_common.py::load_period_severity`. Re-run an equivalent check
   yourself and record it as a test (do not just cite the prior doc).
3. Evaluate GAT and GCN with both the existing classical and quantum
   configurations:
   - `configs/gat_severity.yaml`, `configs/gcn_severity.yaml` (classical)
   - `configs/qgnn_v4_severity.yaml` with `--encoder gat` and `--encoder gcn`
     (hybrid quantum heads on frozen GAT/GCN embeddings)
4. Use the exact same evaluation protocol across architectures — same seeds,
   same split files, same metric functions, same threshold-selection
   discipline (validation-only, via `metrics.py::select_threshold`).
5. Metrics: PR-AUC, ROC-AUC, precision, recall, F1, and calibration metrics
   (Brier, ECE) via `calibration.py::compute_calibration` — these are
   already saved automatically as `calibration.json` by the existing run
   scripts, do not reimplement.
6. Run multiple seeds (minimum 5, matching the `--seeds 42,43,44,45,46`
   convention already used elsewhere in this repo). Preserve every seed's
   raw predictions and labels (`predictions.csv`), not just aggregates.
7. Report mean and standard deviation per architecture/config combination.

## Reference commands (starting point — confirm in your Step B plan, do not treat as pre-approved)

```bash
python scripts/run_graphsage_experiment.py --config configs/gat_severity.yaml --all-seeds
python scripts/run_graphsage_experiment.py --config configs/gcn_severity.yaml --all-seeds
python scripts/run_qgnn_v4_experiment.py --config configs/qgnn_v4_severity.yaml --encoder gat --tag gat_severity --seeds 42,43,44,45,46
python scripts/run_qgnn_v4_experiment.py --config configs/qgnn_v4_severity.yaml --encoder gcn --tag gcn_severity --seeds 42,43,44,45,46
```

## Non-negotiables for this phase

- Do not change `src/scm_dataset/benchmark/splits.py` split logic.
- Do not tune GAT and GCN differently from each other or from how GraphSAGE
  was tuned — same hidden_dim/num_layers/dropout defaults unless the audit's
  architecture notes (residual term for GAT, `lin_root` for GCN) already
  account for the difference; those two additions are structural
  requirements, not hyperparameter tuning, and should not be revisited here.
- Do not use test-split data for threshold selection, model selection, or
  any other decision. `select_threshold` must only ever see validation
  arrays in this phase.
- Do not overwrite any existing run directory. New runs get new timestamped
  directories following the existing convention.

## Testing requirements

- Unit-test split construction: confirm severity split sample counts and
  non-overlap with train, independent of any prior doc's claim.
- Leakage check: confirm no supplier/period appearing in the severity test
  set also appears in train, for the dataset(s) used.
- Verify severity distributions: train max severity vs. test (OOD) severity
  windows actually differ as `severity_split` intends.
- Verify OOD separation is real: spot-check a handful of test-split periods
  against raw `events.csv` severity values.
- Verify prediction-label alignment (row order, node ID, no silent reindex).
- Verify metric calculations against an independently calculated reference
  (e.g., recompute PR-AUC for one seed with `sklearn.metrics.average_precision_score`
  directly on the saved `predictions.csv` and compare to the saved
  `metrics.json`).
- Verify repeatability: rerun one seed and confirm bit-identical or
  statistically indistinguishable output under the determinism fix.
- Verify test data was not used during training or any selection step — grep
  the run script's code path for where test data is first touched and
  confirm it is only inside the final evaluation call.

## Deliverables

- Reproducible evaluation run directories for GAT and GCN, classical and
  quantum, under severity/OOD, with per-seed `predictions.csv`,
  `metrics.json`, `calibration.json`.
- Aggregated metrics table (mean ± std per architecture/config).
- Severity/OOD comparison table across GraphSAGE (if already available from
  a prior primary-split run — note if GraphSAGE severity numbers don't yet
  exist, that's fine, just say so) / GAT / GCN, classical vs. quantum.
- Experiment report using `prompts/templates/EXPERIMENT_REPORT_TEMPLATE.md`.
- Test report using `prompts/templates/TEST_REPORT_TEMPLATE.md`.
- Updated `docs/phases/GAT_GCN_EXTENSION_PLAN.md` reflecting this phase's
  actual outcome (append, don't rewrite its history).

## Exit criteria

All configurations listed above execute successfully, all tests in the
Testing section pass and were actually run (not assumed), results are
independently validated per Step E, and a phase sign-off document
(`prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`) exists with Final Status
`COMPLETE` or a named `BLOCKED` reason.

**Do not proceed to Phase 02 automatically.** Update
`prompts/RESEARCH_EXECUTION_STATUS.md` and stop for explicit user approval.
