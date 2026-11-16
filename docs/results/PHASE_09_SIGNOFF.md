# Phase Sign-off -- Phase 09 (Final)

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`. Phase 09 is
closed by this sign-off. Workstreams B and C were not run and are not
planned; the negative/explanatory finding from Workstreams A and D is the
phase's final deliverable, per instruction.

## Phase ID

09

## Phase Objective

Diagnose the fresh-onset/severity-OOD detection failure using existing
artifacts (Workstream A) and new, independently-tested evaluation metrics
applied without changing existing evaluation behavior (Workstream D), and
decide whether Workstreams B/C (horizon and loss-function variation) are
justified by the evidence before running them.

## Files Modified

None in `src/` outside the new module below. `evaluate.py` is untouched.

## Files Created

- `src/scm_dataset/modeling/early_warning_metrics.py`
- `tests/test_early_warning_metrics.py`
- `docs/results/PHASE_09_EARLY_WARNING_REPORT.md`
- `docs/results/PHASE_09_TEST_REPORT.md`
- `docs/results/PHASE_09_SIGNOFF.md` (this file)

## Scripts Executed

No training scripts. Ad hoc read-only analysis (not committed -- one-off
correlation/aggregation over existing artifacts) plus:

```
pytest tests/ -q
```

## Tests Passed

10/10 new unit tests. Full suite: 409 passed, 0 failed. See
`docs/results/PHASE_09_TEST_REPORT.md`.

## Tests Failed

None in the final state. (One test's own assumption was corrected during
development -- documented in the test report as a test-design fix, not a
production-code defect.)

## Artifacts Generated

None beyond the documents and module listed above -- no new experiment
run directories were produced, by design.

## Research Findings

- The test-period failure traces to this dataset's 6-event composition:
  the 360 caught positives are entirely attributable to one
  training-range-severity event (`event_2`) whose recovery tail persists
  into the test window; the 457 missed positives (including all 84
  fresh-onset examples) are entirely attributable to the two events
  (`event_3`, `event_4`) whose severity band has no training-split
  representation.
- The caught/missed probability distributions have zero overlap (caught
  median 0.9997, missed median 1.52e-6) -- a confidently-wrong, not
  borderline, pattern.
- Workstream D's new operational metrics corroborate this: recall @ 50%
  precision is exactly 0.0 in every seed, both encoders.
- The evidence gathered does not justify running Workstream B (horizon
  variation) or C (loss-function variation) at this time. **This finding
  does not claim either intervention would fail if run** -- no horizon or
  loss variant was tested, and this report makes no claim about their
  actual effect. The claim is narrower: the diagnostic evidence points to
  a training-data event-coverage gap as the explanation consistent with
  what was observed, and that is not the kind of gap either intervention
  was designed to target.
- This dataset's small event count (6 total, 3 driving the entire
  severity-split test-period outcome) is a critical limitation on how far
  any finding here generalizes, with a direct implication for future
  dataset design (more independent events per held-out severity band
  would be needed to properly test an intervention's effect).

## Outstanding Risks

- No risk is being carried forward for Workstreams B/C as "unresolved" --
  this sign-off closes the phase on the explanatory finding, per
  instruction, not on an unfinished investigation.
- The event-coverage limitation applies to any future phase that reuses
  this dataset for severity/OOD evaluation (notably Phase 11, if and when
  approved) and should be re-stated there rather than assumed resolved.

## Final Status

`COMPLETE`

Workstreams A and D were executed within approved scope, with no new
training. The recommendation against Workstreams B/C is evidence-based
and explicitly does not overclaim what was or was not tested. All seven
required report sections (dataset composition/attribution, caught-vs-
missed analysis, fresh-onset failure, confidence/probability analysis,
Workstream D metrics, justification for not running B/C, limitations and
dataset-design implications) are present in
`docs/results/PHASE_09_EARLY_WARNING_REPORT.md`.

## Approval to Proceed

`NOT REQUIRED`

Phase 09 is closed. Phase 10 (representation robustness) is next in the
extended roadmap and requires separate explicit approval before any work
begins, per the roadmap's phase-gating rules.
