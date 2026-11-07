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
| 04 | Multiple-comparisons correction | PENDING | Required | — |
| 05 | Effect sizes & confidence intervals | PENDING | Required | — |
| 06 | GraphSAGE historical reproducibility | COMPLETE | Required | `docs/results/PHASE_06_SIGNOFF.md` |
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

Phases 00, 01, 02, 03, and 06 are `COMPLETE`. Phase 06 confirmed, by
bit-identical reproduction across all 5 seeds on both splits, that
GraphSAGE's historical reference is genuinely reproducible under the
determinism fix. Phase 02 confirmed the GraphSAGE RQ3 "probe beats head"
pattern replicates for both GAT and GCN under severity/OOD, and reverses
under the primary split. Phase 03 found that Platt scaling (not
temperature scaling) nearly closes the entire classical-vs-quantum
calibration gap under severity/OOD for all three encoders, though the
fitted correction is itself unstable across seeds for the quantum heads
(see `docs/results/PHASE_03_SIGNOFF.md`). Phases 04 and 05 are the only
phases still pending before Phase 07 can start — the user should decide
which to prioritize next. No phase may be marked `IN_PROGRESS` or
`COMPLETE` without a corresponding sign-off document.
