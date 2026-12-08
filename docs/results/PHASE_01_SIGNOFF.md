# Phase Sign-off -- Phase 01

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`.

> **Addendum (Phase 06, 2026-11-07):** the GraphSAGE reproducibility
> question this sign-off listed under "Outstanding Risks" is now resolved
> -- see `docs/results/PHASE_06_SIGNOFF.md`. Both historical GraphSAGE
> batches named below have been confirmed (one correct, one a
> non-determinism artifact); this sign-off's own Final Status (`COMPLETE`)
> is unaffected and left as originally written.

## Phase ID

01

## Phase Objective

Evaluate GAT and GCN under severity/out-of-distribution conditions, with the
same classical and quantum configurations and evaluation protocol already
used on the primary split.

## Files Modified

- `docs/phases/GAT_GCN_EXTENSION_PLAN.md` (appended Phase 4b section)
- `prompts/RESEARCH_EXECUTION_STATUS.md` (Phase 01 status update)

## Files Created

- `tests/test_severity_split_verification.py`
- `docs/results/PHASE_01_SEVERITY_OOD_EXPERIMENT_REPORT.md`
- `docs/results/PHASE_01_TEST_REPORT.md`
- `docs/results/PHASE_01_SIGNOFF.md` (this file)

## Scripts Executed

```
python scripts/run_graphsage_experiment.py --config configs/gat_severity.yaml --all-seeds
python scripts/run_graphsage_experiment.py --config configs/gcn_severity.yaml --all-seeds
python scripts/run_qgnn_v4_experiment.py --config configs/qgnn_v4_severity.yaml --encoder gat --tag gat_severity --seeds 42,43,44,45,46
python scripts/run_qgnn_v4_experiment.py --config configs/qgnn_v4_severity.yaml --encoder gcn --tag gcn_severity --seeds 42,43,44,45,46
python scripts/run_graphsage_experiment.py --config configs/gat_severity.yaml --seeds 42   # reproducibility rerun
pytest tests/test_severity_split_verification.py -v
pytest tests/ -q
```

## Tests Passed

All -- see `docs/results/PHASE_01_TEST_REPORT.md` (3 new unit/data-validation
tests, 352/352 full suite, 7 ad hoc validation checks: 4 metric cross-checks,
1 leakage check, 1 threshold-selection code-path check, 1 reproducibility
rerun).

## Tests Failed

None.

## Artifacts Generated

- 10 new GAT/GCN severity run directories under `experiments/classical_gnn/`
  (5 seeds x 2 encoders) plus 1 reproducibility-rerun directory.
- 20 new run directories under `experiments/qgnn_v4/` (5 seeds x 2 encoders
  x {matched-classical, quantum}).
- 4 new multiseed summary JSON files (2 under `experiments/classical_gnn/`,
  2 under `experiments/qgnn_v4/`).
- Full list of paths in `docs/results/PHASE_01_SEVERITY_OOD_EXPERIMENT_REPORT.md`'s
  "Artifact References" section.

## Research Findings

- GAT and GCN both run successfully under severity/OOD with zero code
  changes needed. PR-AUC drops to roughly half the primary-split value for
  both (GAT 0.4338 +/- 0.0236, GCN 0.4310 +/- 0.0189), landing within noise
  of each other.
- Fresh-onset recall collapses to ~0 for both encoders under severity/OOD
  (GCN exactly 0 for every one of 5 seeds) -- a negative finding, preserved
  here rather than buried.
- Quantum heads show worse calibration (higher Brier/ECE) and higher
  cross-seed variance than their matched classical controls for both
  encoders, under severity/OOD -- descriptive only, no significance test
  applied.
- **Unplanned but significant finding**: two historical on-disk GraphSAGE
  severity batches disagree by nearly 2x in PR-AUC (0.4487 vs. 0.8478),
  reproducing the exact same pre-determinism-fix non-determinism bug this
  extension's Phase 4a-v1 already documented for the primary split. The
  higher-PR-AUC batch must not be used for any comparison; the
  lower/internally-consistent batch is informative context only, not a
  validated reference. This is now the central unresolved input Phase 06
  must address before any GraphSAGE-vs-GAT-vs-GCN severity/OOD claim can be
  made (RQ4).

## Outstanding Risks

- No GraphSAGE severity reference is confirmed under the determinism fix --
  Phase 06 is required before Phase 07 can write any three-way comparison
  for the severity split.
- No significance testing, multiple-comparisons correction, or effect-size
  estimation has been applied to any difference reported here -- Phases
  04/05 must run before any "X beats Y" claim from this phase's numbers is
  treated as established.
- Fresh-onset recall numbers rest on a small subsample (n=84 test examples)
  -- worth a wider check if this becomes a headline claim later.

## Final Status

`COMPLETE`

All of Phase 01's own required configurations executed successfully, all
listed tests passed and were actually run, results were independently
validated per Step E of the execution protocol, and the unplanned
historical-GraphSAGE-non-determinism finding has been documented rather
than silently set aside. The GraphSAGE reproducibility question it surfaced
is explicitly Phase 06's scope, not a blocker on Phase 01 itself.

## Approval to Proceed

`REQUIRED`

The next phases (02 linear-probe RQ3, 03 calibration/recalibration) may now
proceed since they depend only on this phase's GAT/GCN checkpoints and test
predictions, which exist and are validated. The user should decide whether
to prioritize those next, or Phase 06 (GraphSAGE reproducibility), given the
finding above.
