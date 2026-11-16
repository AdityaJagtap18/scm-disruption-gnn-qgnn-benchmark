# Phase Sign-off -- Phase 11 (Workstreams D and B)

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`. **This sign-off
covers Workstreams D and B only.** Workstream A (seed44 training) is
conditionally approved pending the pre-training validation listed in the
experiment report's "Next steps" and your explicit go-ahead to launch;
Workstream C remains deferred. Phase 11 as a whole is not yet closed.

## Phase ID

11 (Workstreams D, B)

## Phase Objective

Survey public supply-chain disruption datasets as a path toward external
validation (Workstream D), and recompute (not regenerate) seed43's
event/severity group counts at thresholds 2, 3, and 4 to assess whether
severity-threshold choice would change Phase 09's root-cause diagnosis
(Workstream B) -- then produce a decision on whether Workstream A
(seed44 training) is justified.

## Files Modified

- `prompts/RESEARCH_EXECUTION_STATUS.md`

## Files Created

- `tests/test_severity_threshold_sensitivity.py`
- `docs/results/PHASE_11_GENERALIZATION_REPORT.md`
- `docs/results/PHASE_11_TEST_REPORT.md`
- `docs/results/PHASE_11_SIGNOFF.md` (this file)

## Scripts Executed

No training scripts. Ad hoc read-only Python (not committed --
in-memory `severity_split()` reconstruction, no file writes to
`data/benchmark/`) plus:

```
pytest tests/ -q
```

Plus `WebSearch` queries for Workstream D (not a script; logged in the
experiment report's Sources).

## Tests Passed

3/3 new tests, plus 3/3 real-data checks (survey assessment,
seed44 event-composition inspection, orphaned-artifact check). Full
suite: 423 passed, 0 failed. See `docs/results/PHASE_11_TEST_REPORT.md`.

## Tests Failed

None in the final state. (One real-data check required a correction --
an initial miscount of seed44's severity distribution, caught before
finalizing the report, not a code defect.)

## Artifacts Generated

None beyond the documents and test file listed above. No on-disk
benchmark data (`events.csv`, any `*_split.csv`, any label) was
regenerated or modified, per instruction.

## Research Findings

- **No surveyed external dataset is a clean, free, graph-structured,
  real-world dataset with a native disruption label comparable to this
  project's setup.** SupplyGraph (real, graph-structured) lacks a native
  disruption label and is far smaller in scale; the closest thematic
  match (IEEE DataPort) is tiny and access-restricted; one apparent "risk
  assessment" candidate (Mendeley `gystn6d3r4`) is itself simulated, not
  real-world. A credible path forward (SupplyGraph as an informal,
  structurally-different sanity check, not a label-comparable
  replication) is identified, not a ready drop-in replacement.
- **Severity-threshold choice (2 vs. 3 vs. 4) produces a byte-identical
  train/test split for seed43** -- a direct, provable consequence of a
  severity gap in this dataset's 6 events (severities cluster at {1,2}
  and {5}; nothing at 3 or 4). Phase 09's root-cause diagnosis does not
  change across this range, **because the underlying split cannot
  change** across this range, not because the intervention was tested
  and found ineffective.
- **Workstream A (seed44 training) is judged justified**: seed44 already
  exists, fully packaged, with a materially different 9-event
  composition (including a `natural_disaster` event type absent from
  seed43) -- a genuine, zero-new-generation opportunity to test whether
  seed43's findings are dataset-specific.
- A prior, undocumented local artifact (`data/processed/dataco_graph*.pt`)
  was found and explicitly not treated as prior validation, for lack of
  any traceable provenance.

## Outstanding Risks

- Workstream A has not yet been launched -- it requires your explicit
  approval plus the pre-training validation (seed44 split-integrity
  check, config verification) named in the experiment report.
- Workstream C remains fully deferred; no structural dataset variant has
  been generated or even scoped in detail yet.
- The Workstream D survey's "potential candidates" (the Dryad dataset and
  others surfaced incidentally) were not individually assessed and would
  need their own pass if external validation work is approved later.

## Final Status

Workstreams D and B: `COMPLETE`. Phase 11 overall: **awaiting your
decision** on whether to launch Workstream A's 20 training runs.

## Approval to Proceed

`REQUIRED`

Your decision needed: approve Workstream A's launch (after the named
pre-training validation), decline it and close Phase 11 on Workstreams
D/B alone, or request changes to the proposed seed44 validation/training
plan.
