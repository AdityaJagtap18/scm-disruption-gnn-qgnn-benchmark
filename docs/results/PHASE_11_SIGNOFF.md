# Phase Sign-off -- Phase 11 (Final)

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`. Phase 11 is
closed by this sign-off. Workstreams D, B, and A are complete. **Workstream
C is permanently deferred** for this phase -- a documented decision, not
a silent omission (per the status tracker's own rules).

## Phase ID

11

## Phase Objective

Determine whether this extension's seed43-based conclusions are specific
to that one synthetic dataset instance: survey external datasets
(Workstream D), check severity-threshold sensitivity (Workstream B), and
-- if justified -- train GAT/GCN on an independently-composed second
dataset, seed44 (Workstream A), reporting both datasets' results
separately.

## Files Modified

- `docs/results/GAT_GCN_FINAL_RESULTS.md` (change log + Section 20)
- `prompts/RESEARCH_EXECUTION_STATUS.md`

## Files Created

- `tests/test_severity_threshold_sensitivity.py`
- `configs/gat_seed44.yaml`, `configs/gat_severity_seed44.yaml`,
  `configs/gcn_seed44.yaml`, `configs/gcn_severity_seed44.yaml`
- `docs/results/PHASE_11_GENERALIZATION_REPORT.md`
- `docs/results/PHASE_11_TEST_REPORT.md`
- `docs/results/PHASE_11_SIGNOFF.md` (this file)

## Scripts Executed

```
python scripts/run_graphsage_experiment.py --config configs/gat_seed44.yaml --all-seeds
python scripts/run_graphsage_experiment.py --config configs/gat_severity_seed44.yaml --all-seeds
python scripts/run_graphsage_experiment.py --config configs/gcn_seed44.yaml --all-seeds
python scripts/run_graphsage_experiment.py --config configs/gcn_severity_seed44.yaml --all-seeds
pytest tests/ -q
```

Plus ad hoc read-only Python (Workstream B's in-memory recomputation) and
`WebSearch` queries (Workstream D) -- neither modified any file.

## Tests Passed

3/3 new unit tests, plus 7 real-data checks (3 for Workstreams D/B, 4 for
Workstream A: pre-training split validation, config-diff, leakage,
artifact completeness). Full suite: 423 passed, 0 failed, both before and
after Workstream A's training. See `docs/results/PHASE_11_TEST_REPORT.md`.

## Tests Failed

None in the final state. (One real-data check in Workstream D required a
correction -- an initial miscount of seed44's severity distribution,
caught before finalizing the report, not a code defect.)

## Artifacts Generated

- 20 new run directories under `experiments/classical_gnn/` (2 encoders x
  2 splits x 5 seeds on seed44).
- 4 new `multiseed_summary_*.json` files.
- No existing artifact (seed43's runs, Phase 02's probe baseline, or any
  prior phase's output) was modified or overwritten.

## Research Findings

- **No external dataset survey candidate cleanly matches** this
  project's graph-structured, real-world, disruption-labeled setup
  (Workstream D) -- SupplyGraph is the closest structural candidate for a
  future, narrower sanity check, not a replacement.
- **Severity-threshold choice (2 vs. 3 vs. 4) does not and cannot change
  seed43's train/test split** (Workstream B), a direct consequence of a
  severity gap in its 6 events -- not evidence the intervention was tried
  and failed.
- **Absolute PR-AUC magnitude and the GAT-vs-GCN architecture ranking do
  NOT generalize from seed43 to seed44** (Workstream A): seed44's
  severity-split PR-AUC is roughly a third of seed43's, and GCN clearly
  exceeds GAT on both of seed44's splits -- the reverse of seed43, where
  GAT led on both.
- **The fresh-onset detection failure (Phase 09's core finding) DOES
  generalize to seed44**: fresh-onset recall is ~0 for both encoders on
  an independently-composed 9-event dataset with a different severity
  profile (including a severity-4 event seed43 never had).
- **A new, seed44-specific structural property was found**: its primary-
  split test window contains zero fresh-onset examples at all, making
  that split unusable for fresh-onset assessment on this dataset (only
  its severity split can be used for that purpose).

## Outstanding Risks

- Workstream C (graph-structure variation: supplier count, density,
  tiers) remains entirely unaddressed by this phase -- a genuine gap in
  "distinguishing benchmark-specific from generalizable findings" that
  only a structural variant could close. Documented as deferred, not
  resolved.
- Workstream D's "potential candidates" (named but not individually
  assessed) would need their own pass if external validation is pursued
  later.
- Only one additional dataset (seed44) was tested; two data points are
  not enough to establish a general trend in how much PR-AUC magnitude or
  encoder ranking varies across this benchmark family -- the finding is
  "these two specific instances differ substantially," not "generalization
  is now characterized."

## Final Status

`COMPLETE`

Workstreams D, B, and A were executed within approved scope; Workstream
C is a documented deferral, not a silent omission. seed43 and seed44
results are reported separately throughout, never blended. No existing
configuration or artifact was modified; no hyperparameter was tuned for
seed44. The phase's exit criteria (distinguish benchmark-specific from
generalizable findings) are met: PR-AUC magnitude and encoder ranking are
now known to be benchmark-specific; the fresh-onset failure is now known
to generalize across at least these two dataset instances.

## Approval to Proceed

`REQUIRED`

Phase 12 (calibration and risk prioritization) is next in the extended
roadmap and requires separate explicit approval before any work begins.
Workstream C remains available to revisit in a future phase if a
structural-variation study is wanted.
