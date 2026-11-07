# Research Execution Status

> Single source of truth for which phase is active. Updated only on evidence
> from an actual phase sign-off document (`docs/results/PHASE_<NN>_SIGNOFF.md`),
> never updated preemptively. Allowed statuses: `PENDING`, `IN_PROGRESS`,
> `BLOCKED`, `COMPLETE`.

| Phase | Task | Status | Approval to Proceed | Sign-off Document |
|---|---|---|---|---|
| 00 | Repository audit | PENDING | Required | — |
| 01 | GAT/GCN severity & OOD evaluation | PENDING | Required | — |
| 02 | Linear-probe RQ3 for GAT/GCN | PENDING | Required | — |
| 03 | Calibration & post-hoc recalibration | PENDING | Required | — |
| 04 | Multiple-comparisons correction | PENDING | Required | — |
| 05 | Effect sizes & confidence intervals | PENDING | Required | — |
| 06 | GraphSAGE historical reproducibility | PENDING | Required | — |
| 07 | Final results consolidation | PENDING | Required | — |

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

Phase **00 — Repository audit** is the only phase authorized to begin work.
No other phase may start until 00 is `COMPLETE` and the user has approved
proceeding.
