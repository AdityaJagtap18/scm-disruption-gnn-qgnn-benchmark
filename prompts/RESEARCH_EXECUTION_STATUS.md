# Research Execution Status

> Single source of truth for which phase is active. Updated only on evidence
> from an actual phase sign-off document (`docs/results/PHASE_<NN>_SIGNOFF.md`),
> never updated preemptively. Allowed statuses: `PENDING`, `IN_PROGRESS`,
> `BLOCKED`, `COMPLETE`.

| Phase | Task | Status | Approval to Proceed | Sign-off Document |
|---|---|---|---|---|
| 00 | Repository audit | COMPLETE | Required | `prompts/00_REPOSITORY_AUDIT.md` |
| 01 | GAT/GCN severity & OOD evaluation | COMPLETE | Required | `docs/results/PHASE_01_SIGNOFF.md` |
| 02 | Linear-probe RQ3 for GAT/GCN | COMPLETE | Required | `docs/results/PHASE_02_SIGNOFF.md` |
| 03 | Calibration & post-hoc recalibration | COMPLETE | Required | `docs/results/PHASE_03_SIGNOFF.md` |
| 04 | Multiple-comparisons correction | COMPLETE | Required | `docs/results/PHASE_04_SIGNOFF.md` |
| 05 | Effect sizes & confidence intervals | COMPLETE | Required | `docs/results/PHASE_05_SIGNOFF.md` |
| 06 | GraphSAGE historical reproducibility | COMPLETE | Required | `docs/results/PHASE_06_SIGNOFF.md` |
| 07 | Final results consolidation | COMPLETE | Not required (last phase) | `docs/results/PHASE_07_SIGNOFF.md` |

## Rules for updating this file

1. Only the user, or an agent acting on the user's explicit instruction after
   reviewing a phase sign-off document, may change a status.
2. A phase moves to `IN_PROGRESS` only when work on it actually begins.
3. A phase moves to `COMPLETE` only when its sign-off document's
   `Final Status` field says `COMPLETE`.
4. A phase moves to `BLOCKED` when its sign-off document says `BLOCKED`. Name
   the blocker in the "Sign-off Document" column's linked file — do not
   describe it here.
5. No phase may be marked `IN_PROGRESS` or `COMPLETE` while an earlier phase
   it depends on (see the dependency map in `00_REPOSITORY_AUDIT.md`) is not
   `COMPLETE`, unless the audit phase explicitly documents why the dependency
   doesn't apply.
6. Never skip a phase. If a phase is judged unnecessary, it must still be
   marked with a status and a documented justification, not silently
   omitted from this table.

## Current phase

**All eight phases (00-07) are now `COMPLETE`.** This research validation
pipeline has reached its end state. The consolidated, paper-ready results
document is `docs/results/GAT_GCN_FINAL_RESULTS.md` — every number in it
traces to a specific artifact from Phases 01-06, independently re-matched
during Phase 07's cross-reference check
(`docs/results/PHASE_07_TEST_REPORT.md`). Headline conclusion: the only
classical-vs-quantum comparison in this entire extension with both a
substantial effect size and statistical significance surviving
multiple-comparisons correction is a single, narrow, GAT-specific,
n=30-seed, primary-split result — no general quantum- or
classical-superiority claim is supported.

Any further work (e.g. extending this to new datasets, new architectures,
or the still-separately-unresolved QGNN-v2-era historical figure
discrepancy noted in `prompts/00_REPOSITORY_AUDIT.md` Section 8) is new
scope, not a continuation of this table — it would need its own phase
added here with a documented justification (Rule 6 above), not a silent
reopening of 00-07.
