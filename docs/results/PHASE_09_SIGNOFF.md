# Phase Sign-off -- Phase 09 (Workstreams A and D)

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`. **This sign-off
covers only the approved sub-scope (Workstreams A and D) of Phase 09.**
Workstreams B and C were explicitly deferred pending this report's
recommendation and your separate approval -- Phase 09 as a whole is not
yet closed.

## Phase ID

09 (Workstreams A, D)

## Phase Objective

Establish the fresh-onset/severity-OOD detection failure's causes using
existing artifacts (Workstream A) and implement/apply new evaluation
metrics without changing existing evaluation behavior (Workstream D),
then produce an evidence-based recommendation for Workstreams B/C before
any new training is launched.

## Files Modified

None in `src/` outside the new module below. `evaluate.py` is untouched,
as required.

## Files Created

- `src/scm_dataset/modeling/early_warning_metrics.py`
- `tests/test_early_warning_metrics.py`
- `docs/results/PHASE_09_EARLY_WARNING_REPORT.md`
- `docs/results/PHASE_09_TEST_REPORT.md`
- `docs/results/PHASE_09_SIGNOFF.md` (this file)

## Scripts Executed

No training scripts. Ad hoc read-only analysis scripts (not committed --
one-off correlation/aggregation over existing artifacts) plus:

```
pytest tests/ -q
```

## Tests Passed

10/10 new unit tests (1 required correcting the test's own assumption,
not a production-code bug -- documented in the test report). Full suite:
409 passed, 0 failed.

## Tests Failed

None in the final state.

## Artifacts Generated

None beyond the documents and module listed above -- this sub-scope
deliberately produced no new experiment run directories.

## Research Findings

- **The fresh-onset/severity-OOD failure is driven by zero training-
  distribution exposure to the specific severity/event-type regime**
  behind the missed examples -- evidenced by confidently-near-zero
  (~1e-6 median), not merely uncertain, risk probabilities with zero
  overlap against the caught examples' distribution (~0.9997 median).
- **The "360 caught already-ongoing examples" are not a generalization
  success**: they trace to a single training-range-severity event
  (geopolitical, severity 2, started during training) whose long
  recovery tail happens to extend through the entire test window --
  recognition of an already-familiar pattern, not detection under
  distribution shift.
- **This dataset has only 6 total generating events**; the entire
  severity-split test-period outcome (both successes and failures)
  traces to 3 of them. This is a critical, explicitly-flagged limitation
  on how far any finding in this report generalizes.
- **Workstream D's new metrics confirm the diagnosis operationally**:
  recall @ 50% precision is exactly 0.0 for every seed and both
  encoders; precision @ 10% recall is barely above the base rate; the
  average-warning-lead-time statistic rests on only 11/46 dataset-wide
  onsets with no partial lead times observed.
- **Recommendation: neither Workstream B (horizon variation) nor
  Workstream C (loss-function variation) is evidence-supported as a fix**,
  given the root cause is an absence of any relevant training signal, not
  a lag or class-imbalance problem. Recommend not launching the proposed
  training runs; offered a minimal 5-run confirmatory option if wanted
  for completeness.

## Outstanding Risks

- Phase 09's full exit criteria ("evaluate whether controlled
  interventions improve early-warning performance") are not yet met --
  that requires either an explicit decision to skip B/C based on this
  report's reasoning, or the minimal confirmatory run, both of which need
  your approval.
- The small-N event-count caveat applies to every finding in this report
  and should be carried forward into any later phase (especially Phase
  11, dataset/generalization robustness) that touches this dataset.

## Final Status

Workstreams A and D: `COMPLETE`. Phase 09 overall: **awaiting your
decision on B/C** before it can be closed.

## Approval to Proceed

`REQUIRED`

Your decision needed: (a) accept the recommendation and close Phase 09
with the negative/explanatory finding as its deliverable, (b) approve the
minimal 5-run confirmatory check, or (c) approve the originally-scoped
full 50-run B/C sweep despite the evidence against it.
