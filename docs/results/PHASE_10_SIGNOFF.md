# Phase Sign-off -- Phase 10

Filled per `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`.

## Phase ID

10

## Phase Objective

Determine whether representation degradation or downstream prediction-
head limitations explain the severity/OOD failure, via embedding
analysis (Workstream A), the preserved existing probe baseline
(Workstream B), and a representation-transfer experiment using
primary-trained frozen encoders on severity-split examples (Workstream C).

## Files Modified

- `docs/results/GAT_GCN_FINAL_RESULTS.md` (change log + new section)
- `prompts/RESEARCH_EXECUTION_STATUS.md`

## Files Created

- `src/scm_dataset/modeling/representation_analysis.py`
- `tests/test_representation_analysis.py`
- `scripts/run_phase10_representation_analysis.py`
- `docs/results/PHASE_10_REPRESENTATION_ANALYSIS_REPORT.md`
- `docs/results/PHASE_10_TEST_REPORT.md`
- `docs/results/PHASE_10_SIGNOFF.md` (this file)

## Scripts Executed

```
python scripts/run_phase10_representation_analysis.py
pytest tests/ -q
```

No training scripts; only frozen-checkpoint embedding extraction and
sklearn probe fitting (severity-train only).

## Tests Passed

11/11 new unit/synthetic tests, plus 3/3 real-data checks (leakage
evidence, preprocessing-fit source, temporal-overlap quantification).
Full suite: 420 passed, 0 failed. See `docs/results/PHASE_10_TEST_REPORT.md`.

## Tests Failed

None in the final state. (One test's assumption about pandas's `None`-
to-`NaN` conversion was corrected during development -- documented as a
test-design fix, not a production-code defect.)

## Artifacts Generated

- `experiments/phase10/phase10_workstream_a_embedding_analysis.csv` (20 rows)
- `experiments/phase10/phase10_workstream_a_severity_grouped_separability.csv` (20 rows)
- `experiments/phase10/phase10_workstream_c_transfer_probes.csv` (30 rows)
- `experiments/phase10/phase10_workstream_c_leakage_evidence.csv` (10 rows)

Phase 02's `experiments/qgnn_v4/phase4_stage1_{gat,gcn}/representation_diagnostics.csv`
preserved exactly as-is -- not overwritten, not modified.

## Research Findings

- **Embedding-level class separability degrades substantially under
  severity/OOD (roughly 2.3-2.7x lower test vs. train) but not under the
  primary split (test and train separability close)**, for both GAT and
  GCN -- an observed pattern, named and measured with a new,
  independently-documented statistic (`normalized_centroid_distance`,
  explicitly not Cohen's d).
- **Train-test embedding distribution shift is roughly 2x larger under
  severity/OOD than under primary**, reported as a statistic separate
  from separability, per instruction.
- **A primary-trained frozen encoder's embeddings, probed fresh on
  severity-train only, achieve substantially higher severity-test PR-AUC
  than the severity-trained encoder's own embeddings** (Phase 02's
  baseline) -- roughly 1.3-1.7x higher, for both encoders.
- **A real, quantified complication was found and disclosed, not
  minimized**: primary-train and severity-test time windows overlap by
  16.2% of severity-test rows. The elevated-PR-AUC transfer finding
  persists (with only a small, ~0.02-0.03 PR-AUC reduction) after
  excluding this overlap, so it is not primarily an artifact of it --
  but the overlap means Workstream C's "transfer" is not perfectly
  clean at the encoder level for that subset.
- **No causal claim is made.** The three observed patterns (lower
  separability, larger shift, better transfer) are directionally
  consistent with each other and with Phase 02's existing probe-vs-head
  finding, but this report explicitly does not claim one causes another
  -- no controlled intervention isolating a causal mechanism was run.

## Outstanding Risks

- The severity-grouped-by-active-severity-at-`t` analysis uses a
  different severity measure than Phase 09's target-window event
  attribution; the two are not directly comparable row-for-row, and this
  is stated plainly rather than papered over.
- The primary-train/severity-test overlap window (16.2% of rows) is a
  property of this dataset's specific split boundaries; it should be
  re-examined if split boundaries change in any future phase reusing
  this dataset.

## Final Status

`COMPLETE`

All three workstreams were executed within the approved scope, reusing
existing frozen checkpoints with no new training. Safeguards were
followed: the separability statistic is independently documented and
unit-tested (including zero-variance and class-imbalance handling) and
is never called Cohen's d; distribution shift and separability are
reported as separate statistics; per-seed results with mean/std/median/
IQR are preserved; Workstream C's probes and preprocessing were fit
exclusively on severity-train, with leakage-check evidence confirming
this programmatically; Phase 02's results are preserved unmodified;
observed patterns are explicitly distinguished from causal claims
throughout. The report answers the three questions posed: primary-
trained representations do transfer useful severity-split signal (with
the overlap caveat disclosed); separability is lower at test-time under
severity/OOD than under primary, though its relationship to the
at-`t` severity level itself did not show the naively-expected
direction; and these observations co-occur with, but do not causally
explain, the existing probe-versus-head gap.

## Approval to Proceed

`REQUIRED`

Phase 11 (dataset and generalization robustness) is next in the extended
roadmap and requires separate explicit approval before any work begins.
