# Phase Sign-off -- Phase 02

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`.

## Phase ID

02

## Phase Objective

Determine whether frozen GAT/GCN embeddings contain predictive information
their downstream heads don't fully exploit, replicating the GraphSAGE RQ3
linear-probe finding for the two new architectures.

## Files Modified

- `scripts/run_phase4_stage1_diagnostics.py` (added `--encoder`,
  `--encoder-num-heads`, `--tracks`; generalized `load_v4_prepared`)
- `docs/phases/GAT_GCN_EXTENSION_PLAN.md` (Phase 02 section appended)
- `prompts/RESEARCH_EXECUTION_STATUS.md`

## Files Created

- `docs/results/PHASE_02_LINEAR_PROBE_RQ3_EXPERIMENT_REPORT.md`
- `docs/results/PHASE_02_TEST_REPORT.md`
- `docs/results/PHASE_02_SIGNOFF.md` (this file)

## Scripts Executed

```
python scripts/run_phase4_stage1_diagnostics.py --encoder gat --tracks a1
python scripts/run_phase4_stage1_diagnostics.py --encoder gcn --tracks a1
pytest tests/ -q
```

Plus ad hoc verification scripts (not committed -- one-off checks): test-set
row-identity, label-alignment, and repeatability comparisons against Phase
01's artifacts.

## Tests Passed

7/8 checks PASS, 1 N/A by construction (no feature scaling is used, so no
scaling-leakage is possible). See `docs/results/PHASE_02_TEST_REPORT.md`.
Full regression suite: 352 passed, 0 failed.

## Tests Failed

None.

## Artifacts Generated

- `experiments/qgnn_v4/phase4_stage1_gat/representation_diagnostics.csv` (40 rows: 2 splits x 5 seeds x 4 models, test+validation)
- `experiments/qgnn_v4/phase4_stage1_gcn/representation_diagnostics.csv` (same shape)

## Research Findings

- For both GAT and GCN, under severity/OOD, every probe (linear and
  non-linear) on frozen embeddings beats the own classical head, the
  matched-classical control, and the quantum head -- replicating the
  GraphSAGE RQ3 pattern (`docs/results/QGNN_V4_PHASE4_RESULTS.md`) across
  two new architectures, not just confirming it stayed true for one.
- Linear SVM (both encoders) shows markedly tighter cross-seed std (GAT
  0.015, GCN 0.006) than any trained head (0.019-0.075) -- consistent with
  the original GraphSAGE finding's own "5-7x tighter std" observation.
- Under the primary/temporal split, the pattern reverses: the own
  end-to-end head is competitive with (GAT: 0.881 vs. best probe 0.877) or
  clearly beats (GCN: 0.827 vs. best probe 0.713) the best probe. This is a
  clean descriptive RQ3xRQ4 interaction: the probe advantage looks specific
  to the severity/OOD shift for these architectures, not general.
- No feature scaling is applied before fitting any probe -- an inherited
  property of the existing diagnostic script, not introduced here, and
  applied identically across both new encoders and the original GraphSAGE
  diagnostic, so the comparison stays apples-to-apples.

## Outstanding Risks

- The GraphSAGE RQ3 comparison numbers this phase's probes are informally
  compared against predate the Phase 4a-v1 determinism fix -- a fully
  rigorous three-way GraphSAGE/GAT/GCN RQ3 comparison would need those
  regenerated first (same caveat class Phase 06 resolved for the raw
  PR-AUC reference, not yet applied to the RQ3 diagnostic specifically).
- No significance testing applied to any probe-vs-head difference reported
  here -- Phase 04/05's job before any claim is treated as established.

## Final Status

`COMPLETE`

The required linear-probe comparison exists for both GAT and GCN, is
independently validated (frozen weights, no leakage, label-aligned,
row-identical test set, bit-identical repeatability), and the RQ3
interpretation is stated with appropriate caveats rather than overclaimed.

## Approval to Proceed

`REQUIRED`

Phases 03, 04, and 05 remain available to start next; 07 still needs all of
02-06 (06 already done) complete.
