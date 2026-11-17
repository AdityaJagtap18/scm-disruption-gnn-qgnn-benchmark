# Phase Sign-off -- Phase 12 (Final)

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`.

## Phase ID

12

## Phase Objective

Extend calibration and risk-prioritization evaluation beyond Phase 03's
severity-split-only coverage, keeping probability reliability and
operational prioritization quality explicitly separate throughout.

## Approval (verbatim, as given by the user)

> Approved. Proceed with the proposed calibration and risk-prioritization
> analysis. Reuse existing artifacts from Phases 01, 02, 03, 06, 10 and
> 11, including both seed43 and seed44 where available. No new training
> or checkpoint modifications. Implement the following: 1. Extend the
> existing recalibration pipeline to primary-split predictions, reusing
> recalibration.py unchanged. 2. Compute severity-grouped ECE and Brier
> scores, always reporting group sample counts. 3. Evaluate calibration
> transfer using Phase 10 cross-split transfer-probe predictions,
> comparing against the within-split severity-trained model on the same
> evaluation population wherever possible. 4. Compute Spearman ranking
> stability separately across seeds, across training splits, and
> before/after recalibration. Additional safeguards: * Distinguish
> probability calibration from ranking quality. Monotonic calibration
> transformations generally preserve ranking. * Report uncertainty and
> limitations for small severity groups. * Do not combine different
> ranking comparisons into one score. * Preserve all historical results
> and artifacts. * Validate new analysis functions against hand-derived
> unit-test examples. * Include existing precision@K, recall@K, lead-time
> and false-alarm metrics in the consolidated analysis. Deliver
> PHASE_12_CALIBRATION_AND_RISK_PRIORITIZATION.md, analysis scripts, unit
> tests, evidence, updated consolidated results and sign-off. The report
> must distinguish probability reliability from operational
> prioritization quality and explicitly document where calibration or
> ranking breaks down under distribution shift. No new training,
> architectures, datasets or hyperparameter tuning. No scope expansion.

## Files Modified

- `docs/results/GAT_GCN_FINAL_RESULTS.md` (change log + new section)
- `prompts/RESEARCH_EXECUTION_STATUS.md`

## Files Created

- `src/scm_dataset/modeling/calibration_analysis.py`
- `tests/test_calibration_analysis.py`
- `scripts/run_recalibration_primary.py`
- `scripts/run_phase12_severity_calibration.py`
- `scripts/run_phase12_calibration_transfer.py`
- `scripts/run_phase12_ranking_stability.py`
- `scripts/run_phase12_consolidated_operational_metrics.py`
- `docs/results/PHASE_12_CALIBRATION_AND_RISK_PRIORITIZATION.md`
- `docs/results/PHASE_12_TEST_REPORT.md`
- `docs/results/PHASE_12_SIGNOFF.md` (this file)

## Scripts Executed

```
python scripts/run_recalibration_primary.py
python scripts/run_phase12_severity_calibration.py
python scripts/run_phase12_calibration_transfer.py
python scripts/run_phase12_ranking_stability.py
python scripts/run_phase12_consolidated_operational_metrics.py
pytest tests/ -q
```

## Tests Passed

9/9 new unit tests (hand-derived examples), plus 5 real-data validation
checks (row counts, row-set alignment, monotonicity, calibration/ranking
separation). Full suite: 432 passed, 0 failed (423 pre-existing + 9 new).
See `docs/results/PHASE_12_TEST_REPORT.md`.

## Tests Failed

None in the final state. One test-code fix during development (numpy
bool identity comparison), not a production-code defect.

## Artifacts Generated

- 7 new CSV files under `experiments/recalibration/` (55 + 110 + 80 + 220
  + 55 + 220 + 50 = 790 analysis rows total).
- No existing artifact (any prior phase's run directory, Phase 03's or
  Phase 10's own output files) was modified or overwritten.
- No model checkpoint was created, modified, or retrained. Item 3's
  re-derivation of Phase 10's transfer probes fits fresh, lightweight
  sklearn models on frozen, already-existing embeddings -- the identical
  computation Phase 10 already ran and the user already approved; no
  encoder weight was touched.

## Research Findings

- Post-hoc recalibration (Platt scaling especially) substantially
  improves primary-split calibration for every arm without ever
  degrading ranking (empirically confirmed, Spearman r=1.0 universally
  across 220 before/after-recalibration comparisons).
- The quantum-head arm is consistently the least well-calibrated and the
  least rank-stable (across seeds and across splits) of the three arms
  examined on seed43 -- three separate descriptive findings, not one
  combined score, and no causal mechanism is claimed.
- Transfer probes on frozen primary-trained embeddings are better
  calibrated on severity-test than the end-to-end severity-trained head
  on the identical population -- directionally consistent with, but
  reported separately from, Phase 10's PR-AUC finding (a ranking-quality
  measurement, not a calibration one).
- Operational ranking quality (precision@K) degrades substantially from
  the primary to the severity split for every encoder in both dataset
  instances, most severely for seed44's GAT (precision@5%: 0.326 ->
  0.120).
- Severity-grouped calibration shows no detectable severity-level
  gradient within either dataset's severity-test window, but each
  window contains only two distinct severity levels, so this is a
  narrow finding, not a general one.
- seed44 has no quantum-head or matched-classical-control arm (no qgnn_v4
  pipeline was ever run on it in Phase 11), so several of this phase's
  cross-arm comparisons are seed43-only -- a documented coverage gap, not
  an omission.

## Outstanding Risks

- seed44's qgnn_v4-arm coverage gap (above) means the quantum-head
  calibration/ranking-stability findings in this report are
  seed43-specific and have not been checked against a second dataset
  instance.
- Each dataset's severity-test window exposes only two severity levels;
  the severity-grouped calibration finding cannot speak to levels absent
  from that window.
- Phase 10's representation-transfer setup still carries its originally-
  disclosed 16.2% primary-train/severity-test time overlap; this report
  reports both the full population and the overlap-excluded subset and
  finds the calibration-transfer gap essentially unchanged by excluding
  it, but the overlap itself remains a property of this dataset's split
  construction, not resolved by this phase.
- No causal claim connects the quantum-head arm's calibration and
  ranking-stability weaknesses to any specific architectural property --
  this would require a dedicated follow-up phase, not undertaken here.

## Final Status

`COMPLETE`

All four approved items were implemented using only already-existing
artifacts; no new training, architecture, dataset, or hyperparameter
tuning was introduced. Probability calibration and ranking quality are
reported in entirely separate tables/files throughout, per the explicit
safeguard. Small-group uncertainty is reported (no group fell below the
30-example threshold in this phase's data, and this is stated rather than
silently omitted). The three ranking-stability comparisons (seeds,
splits, before/after recalibration) are never combined into one score.
All historical artifacts and results were preserved untouched. New
analysis functions are validated against hand-derived unit tests. Existing
precision@K/recall@K/lead-time/false-alarm metrics are included in the
consolidated analysis (Section 7 of the experiment report). The report
explicitly documents where calibration and where ranking break down under
distribution shift (Section 9), keeping the two separate as required.

## Approval to Proceed

`REQUIRED`

Phase 13 (PennyLane NVIDIA GPU implementation) is next in the extended
roadmap and requires separate explicit approval before any work begins.
