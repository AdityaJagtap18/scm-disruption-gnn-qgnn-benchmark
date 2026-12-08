# Phase Sign-off -- Phase 08

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`.

## Phase ID

08

## Phase Objective

Independently validate the observed GAT quantum-head advantage on the
primary temporal split: provenance audit, extended statistical validation
(median/IQR, outlier sensitivity), and an appropriately-qualified
encoder-head interaction analysis. Approved scope: Workstreams B and C,
plus a five-seed GraphSAGE primary rerun (Option B) using the existing
Phase 06 configuration. No new architectures, datasets, or hyperparameter
tuning.

## Files Modified

- `docs/results/GAT_GCN_FINAL_RESULTS.md` (change log appended -- see below)
- `prompts/RESEARCH_EXECUTION_STATUS.md`

## Files Created

- `src/scm_dataset/modeling/effect_size.py` (extended: `median_iqr`, `paired_median_iqr`, `jackknife_mean_diff_sensitivity`)
- `tests/test_effect_size.py` (extended: 6 new tests)
- `scripts/run_phase08_quantum_advantage_validation.py`
- `docs/results/PHASE_08_QUANTUM_ADVANTAGE_VALIDATION_REPORT.md`
- `docs/results/PHASE_08_TEST_REPORT.md`
- `docs/results/PHASE_08_SIGNOFF.md` (this file)

## Scripts Executed

```
python scripts/run_qgnn_v4_experiment.py --config configs/qgnn_v4.yaml --tag primary_phase08_rerun --seeds 42,43,44,45,46
python scripts/run_phase08_quantum_advantage_validation.py
pytest tests/ -q
```

## Tests Passed

6/6 new unit/synthetic tests, plus 3/3 real-data checks. Full suite: 399
passed, 0 failed. See `docs/results/PHASE_08_TEST_REPORT.md`.

## Tests Failed

None. No acceptance criterion failed during this phase.

## Artifacts Generated

- `experiments/qgnn_v4/202611*_primary_phase08_rerun_{matched_classical,quantum}_seed<N>/` (10 new run directories)
- `experiments/qgnn_v4/multiseed_summary_primary_phase08_rerun_temporal_seeds_42-43-44-45-46.json`
- `experiments/phase08/phase08_statistical_validation.csv`

## Research Findings

- **GraphSAGE's primary-split classical-vs-quantum pair, previously only
  historical, is now independently confirmed**: the Phase 08 rerun
  reproduces the 2026-09-14 batch exactly, seed for seed, both arms --
  unlike the severity-split batch from the same date, this pair was never
  actually affected by the non-determinism bug.
- **The n=30 GAT result remains the most robust finding in this
  extension**, now also confirmed stable under jackknife
  leave-one-out (no sign flip, smallest max deviation of any comparison
  tested).
- **GCN's and GraphSAGE's 5-seed primary comparisons are themselves
  unstable**: both flip sign when their single most influential seed is
  removed -- their already-non-significant p-values should not be read as
  stable null results.
- **No encoder-head interaction effect is established or claimed** -- the
  3x2 grid is reported as three independent pairwise comparisons, exactly
  as scoped.

## Outstanding Risks

- Phase 04's Family A correction was deliberately not retroactively
  modified to include the new GraphSAGE comparison -- a future phase
  would need to explicitly redeclare and recorrect a 3-member family if
  a joint GAT/GCN/GraphSAGE primary comparison is wanted. Flagged, not
  resolved here, per this phase's scope constraint.
- Jackknife at n=5 removes 20% of the sample per fold -- inherently
  coarse, consistent with Phase 05's own documented small-n limitations.

## Final Status

`COMPLETE`

All three workstreams (A audit, B statistical validation, C interaction
analysis) were executed within the approved scope. The GraphSAGE rerun
used the existing Phase 06 configuration unchanged. No new architectures,
datasets, or hyperparameter tuning were introduced. All existing artifacts
and configurations were preserved; nothing was overwritten. Per-seed
results are documented in full. The encoder-head findings are explicitly
qualified as non-causal and not interaction-tested, as directed. No
acceptance criterion failed.

## Approval to Proceed

`REQUIRED`

Phase 09 (early disruption detection) is next in the extended roadmap and
requires separate explicit approval before any work begins, per the
master prompt's phase-gating rules.
