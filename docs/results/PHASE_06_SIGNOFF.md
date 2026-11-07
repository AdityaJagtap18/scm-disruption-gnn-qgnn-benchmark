# Phase Sign-off -- Phase 06

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`.

## Phase ID

06

## Phase Objective

Re-establish the historical GraphSAGE reference (primary and, per Phase
01's follow-up request, severity splits) under the corrected deterministic
experimental setup, without forcing a match to the historical figure.

## Files Modified

- `docs/phases/GAT_GCN_EXTENSION_PLAN.md` (Phase 06 section appended;
  Phase 4b's open caveat marked resolved)
- `docs/results/PHASE_01_SEVERITY_OOD_EXPERIMENT_REPORT.md` (addendum)
- `docs/results/PHASE_01_SIGNOFF.md` (addendum)
- `prompts/RESEARCH_EXECUTION_STATUS.md`

## Files Created

- `docs/results/PHASE_06_GRAPHSAGE_REPRODUCIBILITY_EXPERIMENT_REPORT.md`
- `docs/results/PHASE_06_TEST_REPORT.md`
- `docs/results/PHASE_06_SIGNOFF.md` (this file)

## Scripts Executed

```
python scripts/run_graphsage_experiment.py --config configs/graphsage.yaml --all-seeds
python scripts/run_graphsage_experiment.py --config configs/graphsage_severity.yaml --all-seeds
```

Plus ad hoc Python scripts (not committed -- one-off reproducibility
comparisons, not reusable assertions) for: locating the exact historical
source run directories by matching per-seed PR-AUC, comparing `model.pt`
md5 checksums, and diffing configs.

## Tests Passed

All 10 -- see `docs/results/PHASE_06_TEST_REPORT.md`.

## Tests Failed

None.

## Artifacts Generated

- 5 new primary-split run directories (`experiments/classical_gnn/202611*_hetero_graphsage_seed{42..46}/`).
- 5 new severity-split run directories (`experiments/classical_gnn/202611*_hetero_graphsage_severity_seed{42..46}/`).
- Updated `multiseed_summary_seeds_42-43-44-45-46.json` and
  `multiseed_summary_severity_seeds_42-43-44-45-46.json`.

## Research Findings

- GraphSAGE's historical reference reproduces **bit-identically** under
  the determinism fix on both the primary split (PR-AUC 0.8070 +/- 0.0655)
  and the severity split (PR-AUC 0.4487 +/- 0.0131) -- every one of 10
  seed/split combinations matches its historical counterpart's `model.pt`
  checksum exactly, not just its reported metric.
- This confirms the determinism fix (Phase 4a-v1) works as intended and
  that the historical GraphSAGE figures were not an artifact of a lucky
  non-deterministic run -- they are genuinely reproducible under the fix.
- The 0.8478-PR-AUC severity batch Phase 01 flagged as suspect is now
  **confirmed** (not merely suspected) to be a non-determinism artifact
  from before the fix. It must not be cited in any future report.
- The three-way GraphSAGE/GAT/GCN comparison can now proceed on confirmed
  footing for both splits: GAT (0.8809 +/- 0.0216) and GCN (0.8268 +/-
  0.0474) both exceed GraphSAGE's confirmed primary reference (0.8070 +/-
  0.0655); all three land within a similar band on severity/OOD (0.43-0.45
  PR-AUC), with GraphSAGE descriptively highest but no significance test
  applied yet.

## Outstanding Risks

- This phase resolves the specific "GraphSAGE-Full" reference used
  throughout this extension. It does not address the separate, still-open
  discrepancy between the 0.7352/0.9808/0.7216/0.9647 figures the original
  prompt-library task quoted and the different "GraphSAGE-Hybrid-Control"
  figures in `docs/results/QGNN_V2_DEPTH_BENCHMARK.md` -- those come from a
  different, older experiment lineage and remain unverified. Phase 07
  should not conflate the two.
- No significance testing has been applied to the GraphSAGE-vs-GAT-vs-GCN
  comparison table above -- that is Phase 04/05's job before any "X beats
  Y" claim is treated as established.

## Final Status

`COMPLETE`

Both splits reproduced bit-identically across all 5 seeds each, the
historical-reference source was unambiguously traced rather than guessed,
and the config/architecture consistency with the historical runs was
verified rather than assumed.

## Approval to Proceed

`REQUIRED`

Phase 07 (consolidation) still needs Phases 02, 03, 04, and 05 complete
before it can run. Phases 02 and 03 remain available to start next.
