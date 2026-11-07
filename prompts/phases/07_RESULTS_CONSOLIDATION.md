# Phase 07 — Final Results Consolidation

**Depends on:** Phases 01, 02, 03, 04, 05, 06 all COMPLETE. Do not begin
this phase while any of those six is `PENDING`, `IN_PROGRESS`, or `BLOCKED`
in `prompts/RESEARCH_EXECUTION_STATUS.md`.
**Protocol:** follow `prompts/EXECUTION_PROTOCOL.md` exactly — note that for
this phase, "Implement" means writing documentation, not code; the testing
and validation steps still apply, to the document's claims.

## Purpose

Consolidate all validated results from Phases 00-06 into the research
documentation and prepare a paper-ready results structure.

## Scope

1. Update `docs/phases/GAT_GCN_EXTENSION_PLAN.md` to reflect final status —
   append, do not rewrite its history of decisions made along the way.
2. Create (or update, if one already exists for this purpose) a dedicated
   consolidated results document, e.g.
   `docs/results/GAT_GCN_FINAL_RESULTS.md`, with these required sections:
   1. Experimental methodology
   2. Dataset and split definitions
   3. GraphSAGE reference (from Phase 06, with its verified-comparable or
      not-comparable status stated)
   4. GAT results
   5. GCN results
   6. Primary/temporal split results
   7. Severity/OOD results (Phase 01)
   8. Linear-probe RQ3 results (Phase 02)
   9. Calibration and recalibration (Phase 03)
   10. Multiple-comparisons correction (Phase 04)
   11. Effect sizes and confidence intervals (Phase 05)
   12. Statistical significance (pulling the corrected, not raw, figures
       from Phase 04 as the primary reported numbers — raw figures appear
       alongside for transparency, never in place of corrected ones)
   13. Comparative discussion
   14. Limitations
   15. Threats to validity
   16. Final conclusions

## Non-negotiables

- Every number in this document must be traceable to a specific artifact
  file from Phases 01-06 (a `metrics.json`, a specific experiment report, a
  specific table in a phase sign-off document). If you cannot point to the
  source file for a number, do not include the number — go back and find
  or regenerate it instead of approximating.
- Do not manually invent, round favorably, or "reasonably estimate" any
  value.
- Clearly label every value as either **historical** (predates this
  extension, e.g. anything from Phase 06's historical-reference discussion)
  or **reproduced** (generated during Phases 01-06) — never blend the two
  without the label.
- Preserve negative findings with the same visibility as positive ones — if
  Phase 02 found the "probe beats head" pattern does not replicate for GAT
  or GCN, or Phase 04's correction wipes out a significance claim, that goes
  in the document as prominently as a positive result would.
- Do not claim quantum superiority, or classical superiority, beyond what
  the corrected statistical results (Phase 04) and effect sizes (Phase 05)
  actually support. If results are mixed or inconclusive, say so plainly —
  that is a defensible scientific conclusion, not a weak one.
- Research conclusions must be proportional to the evidence: a single
  dataset's result is not a general claim about "QGNNs vs GNNs" — scope
  every conclusion to what was actually tested (this dataset, this synthetic
  benchmark, these architectures, these seeds).

## Testing requirements (applied to the document, not code)

- Cross-check every table in the new document against its cited source
  artifact — re-open the source file and confirm the number matches exactly
  (not approximately) what's written here.
- Verify every cross-reference (link or path) to another phase's report or
  artifact actually resolves to an existing file.
- Verify the document does not contain any of the originally-quoted,
  never-verified historical figures (0.7352/0.9808/0.7216/0.9647) unless
  Phase 06 specifically confirmed one of them as the correct historical
  target and labeled it as such.
- Verify internal consistency: a number quoted in the Discussion section
  must match the identical number quoted in its originating results
  section — no silent drift between sections.

## Deliverables

- Updated `docs/phases/GAT_GCN_EXTENSION_PLAN.md`.
- New or updated `docs/results/GAT_GCN_FINAL_RESULTS.md` (or equivalent
  name — confirm naming with the user in Step B if a conflicting document
  already exists) covering all 16 required sections.
- A final cross-reference check report listing every number in the document
  and its source artifact path, confirming each was checked per the Testing
  section above.

## Exit criteria

All seven research tasks (00-06) have documented evidence, and every
paper-facing claim in the consolidated document can be traced to a
validated result. Phase sign-off produced via
`prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`. Update
`prompts/RESEARCH_EXECUTION_STATUS.md` to mark Phase 07 `COMPLETE`. This is
the last phase — there is no "proceed to the next phase" after this one;
the master controller should report the full pipeline's final state to the
user and stop.
