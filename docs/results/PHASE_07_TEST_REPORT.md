# Test Report -- Phase 07: Results Consolidation

Filled per `prompts/templates/TEST_REPORT_TEMPLATE.md`. Per
`prompts/phases/07_RESULTS_CONSOLIDATION.md`, this phase's "testing"
applies to the consolidated document's claims, not to code.

| Test Name | Category | Expected Behavior | Actual Behavior | Status | Log Reference |
|---|---|---|---|---|---|
| Section 3 (GraphSAGE reference) matches Phase 06 report | cross-reference | 0.8070+/-0.0655 / 0.4487+/-0.0131 match `PHASE_06_GRAPHSAGE_REPRODUCIBILITY_EXPERIMENT_REPORT.md` | Exact match, re-grepped | PASS |
| Section 4/7 (GAT) matches Phase 01 report | cross-reference | 0.4338+/-0.0236 / 0.6972+/-0.0306 etc. match `PHASE_01_SEVERITY_OOD_EXPERIMENT_REPORT.md` | Exact match, re-grepped | PASS |
| Section 5/7 (GCN) matches Phase 01 report | cross-reference | 0.4310+/-0.0189 etc. match | Exact match | PASS |
| Section 8 (RQ3 probes) matches Phase 02 report | cross-reference | Full 7-row severity table and primary-split context table match | Exact match, re-grepped | PASS |
| Section 9 (calibration) matches Phase 03 report | cross-reference | ECE-gap table (0.246/0.216/0.254 raw; 0.001/0.002/0.006 Platt-scaled) matches | Exact match | PASS |
| Section 10 (significance) matches Phase 04 CSV | cross-reference | 6 spot-checked (comparison, metric) pairs' raw/Holm-adjusted p-values match `experiments/significance/phase04_significance_tests.csv` exactly | 6/6 exact match (programmatic check, this session) | PASS |
| Section 11 (effect sizes) matches Phase 05 CSV | cross-reference | 5 spot-checked (comparison, metric) pairs' effect-size values match `experiments/effect_sizes/phase05_effect_sizes.csv` exactly | 5/5 exact match (programmatic check, this session) | PASS |
| Section 12 figures match Section 10/11 (internal consistency) | internal-consistency | Every number restated in Section 12's summary table matches its originating section exactly, not a rounded or re-derived variant | Confirmed by direct comparison | PASS |
| File-path references resolve | cross-reference | Every `backtick`-quoted path in the document either exists on disk or is a documented glob pattern / forward reference to this phase's own deliverable | 26 unique path-like references checked programmatically; 5 flagged for manual review, all confirmed to be intentional prose shorthand (already given in full elsewhere) or a same-phase forward reference, not broken links | PASS |
| Banned historical figures (0.7352/0.9808/0.7216/0.9647) not cited as results | correctness | These figures appear only inside the explicit discrepancy discussion (Section 3), never in a results table or as a citation | Confirmed by `grep`; occurrences are prose describing the discrepancy, not data | PASS |
| GraphSAGE-historical severity batch (0.8478 PR-AUC) not cited as a reference | correctness | Document explicitly labels this batch discredited and says it must not be cited | Confirmed present and correctly worded (Section 3) | PASS |
| Historical vs. reproduced labeling | correctness | Every value is labeled **[reproduced]** or **[historical, ...]** at the section level | Confirmed for all of Sections 3-11 | PASS |
| Negative findings preserved | correctness | Fresh-onset recall collapse (Section 7) and the large-effect-but-not-significant pattern (Section 11) are stated as prominently as positive findings | Confirmed -- both appear as their own called-out paragraphs, not buried | PASS |
| No quantum/classical superiority overclaim | correctness | Section 13/16 explicitly scope the only significant result to one narrow comparison and state no general claim is supported | Confirmed | PASS |
| Full regression suite still passes | regression | No code was touched this phase; suite should be unchanged from Phase 05's end state | 393 passed, 0 failed | PASS |

## Cross-reference check detail

Performed by directly re-opening each cited phase's committed experiment
report and running `grep`/pandas checks against the phase's own CSV
artifact, not by trusting this session's memory of earlier phases:

- Phase 01/02/03/04/05/06 reports: re-read via `sed`/`grep` for their key
  tables (this session), compared character-for-character against what
  was transcribed into `GAT_GCN_FINAL_RESULTS.md`.
- Phase 04 CSV (`experiments/significance/phase04_significance_tests.csv`):
  6 (comparison, metric) pairs spot-checked programmatically -- 6/6 exact.
- Phase 05 CSV (`experiments/effect_sizes/phase05_effect_sizes.csv`): 5
  pairs spot-checked programmatically -- 5/5 exact.
- One wording issue was found and fixed during this check: Section 3's
  original draft said "None of the 0.7352/.../0.9647 figures appear
  anywhere in this document" immediately after quoting them for
  discussion -- a self-referential inaccuracy (they clearly do appear, as
  a quotation). Reworded to state plainly that the reference pair is
  "not used as a result or citation anywhere in this document," which is
  the actually-intended and accurate claim.

## Summary

- Cross-reference checks: 12 -- all passed (1 required a wording fix,
  applied before this report was written).
- Regression suite: 393 passed, 0 failed (unchanged from Phase 05).
- Blocked / not run: 0.
