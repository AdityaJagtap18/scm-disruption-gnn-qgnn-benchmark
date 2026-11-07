# Phase 04 — Multiple-Comparisons Correction

**Depends on:** at least one of Phases 01-03 COMPLETE, producing raw p-values
to correct. Per the audit (§4), **no statistical-significance testing module
exists anywhere in the repository** — this phase must build the testing
module itself, not just the correction on top of an existing one.
**Blocks:** Phase 05 (shares the same per-seed raw metrics; may run in
parallel with 05 once this phase's testing module exists), Phase 07.
**Protocol:** follow `prompts/EXECUTION_PROTOCOL.md` exactly.

## Purpose

Correct the statistical significance analysis for multiple hypothesis
testing across the architectures/metrics/splits produced by Phases 01-03.

## Critical traceability issue to resolve first

`docs/phases/GAT_GCN_EXTENSION_PLAN.md` already reports a paired t-test
(p=0.0005) and Wilcoxon test (p=0.0004) for an n=30 GAT classical-vs-quantum
comparison, despite the audit finding no committed script that produces
these numbers (confirmed by grep for `wilcoxon|ttest_rel|ttest_ind|bootstrap|holm|bonferroni|cohen`
across `scripts/` and `src/`: zero hits). Before building anything new:

1. Search harder for the script that produced those two numbers (it may be
   in an untracked file, a notebook, or shell history) — if found, read it
   and either commit it or recreate its logic in the new module.
2. If genuinely not found, state this explicitly in your experiment report
   as an unresolved provenance gap, and recompute the n=30 comparison from
   raw per-seed artifacts using the new module instead of restating the
   original p-values. Do not carry forward a number you cannot reproduce.

## Scope

1. Audit every existing hypothesis test across Phases 01-03's outputs (and
   the n=30 GAT comparison above): identify the exact test used or needed
   (paired t-test, Wilcoxon signed-rank, or another, depending on whether
   runs are seed-paired — see Phase 05's pairing-verification requirement,
   which this phase shares), what metric, what architectures, what split.
2. Identify the comparison family: decide explicitly which tests belong in
   the same family for correction purposes (e.g., "all classical-vs-quantum
   comparisons across {GraphSAGE, GAT, GCN} × {PR-AUC, ROC-AUC, F1} on the
   primary split" is one family; severity/OOD comparisons may be a separate
   family — document the rationale, don't just lump everything together or
   split everything apart without justification).
3. Verify which comparisons are confirmatory (pre-specified before Phase
   01-03 ran) versus exploratory (noticed after the fact, e.g. "probe beats
   head" from Phase 02) — exploratory comparisons get flagged as such in the
   report and are not entitled to the same confidence-of-claim as
   confirmatory ones, correction or not.
4. Implement Holm-Bonferroni correction as the primary method.
5. Include conventional Bonferroni correction as a reference point alongside
   it (not a replacement).
6. Preserve every original unadjusted p-value next to its adjusted
   counterpart — never overwrite.
7. Report the significance threshold used (conventionally α=0.05, but state
   it explicitly and let the user confirm if a different threshold is
   intended).
8. Document the statistical rationale for how the comparison families were
   chosen.

## Non-negotiables

- Never report an adjusted p-value without its corresponding raw p-value
  alongside it.
- Never silently fold confirmatory and exploratory comparisons into one
  family without saying so.
- Do not retrofit a comparison family after seeing which correction makes
  the result "look better" — decide the family structure from the research
  questions in Phases 01-03, before computing corrections, and record that
  decision before running the correction.

## Testing requirements

- Validate adjusted p-values against an independently calculated reference
  (e.g. `statsmodels.stats.multitest.multipletests` with `method='holm'`,
  cross-checked against a hand implementation or a second library).
- Verify adjusted p-values are never smaller than their corresponding
  unadjusted values (a basic Holm-Bonferroni invariant) — assert this in
  code, not just by eye.
- Verify family size matches the documented count exactly (no silently
  dropped or duplicated comparisons).
- Test edge cases: a family of size 1 (correction should be a no-op), a
  family where all p-values are identical, a family where one p-value is
  exactly at the threshold.
- Confirm the correct comparisons are grouped together by re-deriving the
  family list from the Phase 01-03 artifacts programmatically, not by
  hand-typing it twice (hand-typing invites a mismatch between what was
  tested and what was corrected).

## Deliverables

- New statistical-testing + correction module (e.g.
  `src/scm_dataset/modeling/statistics.py` or `scripts/_analysis_common.py`
  extension — decide based on where it's most reusable).
- Raw and adjusted p-value tables, one row per comparison, with family
  membership labeled.
- Significance interpretation section: which comparisons remain significant
  after correction, which don't, and what that changes about claims made in
  earlier phases' reports (if any claim needs to be walked back, say so
  explicitly).
- Updated statistical methodology section for the eventual consolidated
  results document (Phase 07 will pull this in, don't write Phase 07's
  document here).

## Exit criteria

Every reported significance claim from Phases 01-03 has a traceable test, a
documented comparison family, and a correction method applied. Experiment
report + phase sign-off produced. Update
`prompts/RESEARCH_EXECUTION_STATUS.md` and stop for explicit user approval.
