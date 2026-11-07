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

Phases 00-06 are all now `COMPLETE`. Phase 05 computed an effect size and
seed-level 95% CI for every one of Phase 04's 15 comparisons, reusing its
exact family definitions and pairing judgments and pulling (not
recomputing) its corrected p-values. Headline: several severity-split
comparisons show large nominal effect sizes that do not survive
correction, and the only comparison with both a substantial effect size
and significance surviving correction is the separately-powered n=30
extension (see `docs/results/PHASE_05_SIGNOFF.md`). **Phase 07 (final
results consolidation) is now unblocked** — it needs all of 01-06
complete, which they now are. No phase may be marked `IN_PROGRESS` or
`COMPLETE` without a corresponding sign-off document.
