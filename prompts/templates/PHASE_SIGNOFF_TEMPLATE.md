# Phase Sign-off

> One of these per phase, saved alongside the phase's experiment report(s), e.g.
> `docs/results/PHASE_01_SIGNOFF.md`. This is the single source of truth for
> whether a phase is allowed to be considered finished. Update
> `prompts/RESEARCH_EXECUTION_STATUS.md` to match this document's Final Status —
> never the other way around.

## Phase ID
<!-- e.g. 01 -->

## Phase Objective
<!-- One or two sentences, copied from the phase prompt. -->

## Files Modified
<!-- Exact paths. -->

## Files Created
<!-- Exact paths. -->

## Scripts Executed
<!-- Exact commands, in the order run. -->

## Tests Passed
<!-- List test names. Link to TEST_REPORT_TEMPLATE.md instance. -->

## Tests Failed
<!-- List test names and whether they were later fixed and re-run, or remain failing. -->

## Artifacts Generated
<!-- Exact paths to every new result file: metrics, predictions, plots, reports. -->

## Research Findings
<!-- Plain-language summary of what was learned, including negative or null results.
     No overclaiming. -->

## Outstanding Risks
<!-- Anything unresolved that the next phase, or the final consolidation, must account for. -->

## Final Status
`COMPLETE` / `BLOCKED`

<!-- COMPLETE requires: all mandatory tests pass, all required outputs exist,
     all validation checks pass, results are documented, no unresolved critical issues.
     If any of these is not true, this must say BLOCKED, with the specific blocker named. -->

## Approval to Proceed
`REQUIRED` / `NOT REQUIRED`

<!-- If REQUIRED, the master controller must not start the next phase until the
     user (not the agent) has explicitly approved in chat. -->
