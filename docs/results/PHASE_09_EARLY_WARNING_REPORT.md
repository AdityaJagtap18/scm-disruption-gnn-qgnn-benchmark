# Experiment Report -- Phase 09: Early Disruption Detection (Final)

Filled per `prompts/templates/EXPERIMENT_REPORT_TEMPLATE.md`. **Phase 09
is closed on this report.** Approved scope: Workstreams A and D only. No
new training runs were launched, and none are planned -- the negative/
explanatory finding below is the phase's final deliverable, per
instruction.

## Experiment ID

PHASE09-EARLY-WARNING-FINAL

## Research Hypothesis

None pre-registered -- diagnostic phase, using only already-saved
artifacts from Phase 01 (GAT/GCN severity runs), new independently-tested
metric code (Workstream D), and new read-only correlation analysis
(Workstream A). No model was trained, retrained, or modified.

## 1. Six-event dataset composition and event-level attribution

`scm_v1_black_swan_seed43` contains exactly **6 generating events** in
total:

| Event | Type | Severity | Start | Duration | Recovery delay | Recovery periods | End |
|---|---|---:|---:|---:|---:|---:|---:|
| event_0 | logistics | -- | -- | -- | -- | 3 | 16 |
| event_1 | supplier_failure | 1 | -- | -- | -- | 1 | 21 |
| event_2 | geopolitical | 2 | 46 | -- | 1 | 39 | 100 |
| event_3 | logistics | 5 | 67 | -- | 1 | 25 | 109 |
| event_4 | cyberattack | -- | -- | -- | -- | 1 | 88 |
| event_5 | logistics | -- | -- | -- | -- | 1 | 88 |

The severity/OOD split trains on periods where the maximum active
severity is <=3 and tests on periods where it exceeds 3 (confirmed
independently in Phase 01, `tests/test_severity_split_verification.py`).
Only `event_3` (severity 5) exceeds that threshold; `event_4`'s severity
was not isolated as part of this attribution but it, together with
`event_3`, is the event pair whose active windows overlap the test period
(t=63-99) at severity >3.

Tracing each test-split positive example to the event(s) active in its
`Y(t)` target window `(t, t+4]`, via each event's
`[start_time, start_time+duration+recovery_delay+recovery_periods)` window
and `affected_suppliers` list:

| Group | n | Driving event(s) |
|---|---:|---|
| All 360 "caught" positives | 360 | `event_2` only (geopolitical, severity 2) |
| 373 of 457 "missed" (already-ongoing) | 373 | `event_3` (logistics, 372) / `event_4` (cyberattack, 1) |
| All 84 "missed" (fresh-onset) | 84 | `event_3` (logistics, 80) / `event_4` (cyberattack, 4) |

`event_2` starts at t=46 -- **during the training period** -- with a
39-period recovery tail extending to t=100, which covers the entire
severity-split test window. `event_3` and `event_4` are the only events
whose active windows reach severity >3, the band the severity split holds
out entirely from training.

## 2. Caught vs. missed example analysis

| | Count |
|---|---:|
| Total test examples | 11,100 |
| Total positive (`actual_disruption=1`) | 817 |
| Fresh-onset positives | 84 |
| Already-ongoing positives | 733 |
| Caught (`predicted_disruption=1`) | 360 (all already-ongoing) |
| Missed (`predicted_disruption=0`) | 457 (373 already-ongoing + 84 fresh-onset) |

This exact 360/733/84 split is identical across both encoders (GAT, GCN)
and 10 of 11 severity-run seeds examined (one GAT seed catches 2 of 84
fresh-onset examples instead of 0) -- the pattern is a structural property
of the data/model/event interaction, not seed-to-seed noise.

**Preserving the distinction the instruction calls for**: the 360 caught
examples are attributable entirely to `event_2`, whose onset and initial
recognition happened during training -- what is being observed in the
test window is the model continuing to recognize that same event's
already-learned recovery-tail signature, not detecting a disruption it
has not encountered a similar instance of before. The 457 missed examples
are attributable entirely to `event_3`/`event_4`, whose severity band was
never present in the training split at all. These are two different
situations -- recognizing a familiar, already-trained-on pattern that
happens to persist into the test window, versus facing a pattern with no
counterpart anywhere in training -- and this report does not treat them as
the same kind of "generalization."

## 3. Fresh-onset detection failure (all 84 missed)

All 84 fresh-onset positives in the test split are missed, for both
encoders, in every seed examined. Every one of the 84 is attributable to
`event_3` (80 examples) or `event_4` (4 examples) -- the two events whose
severity band has no training-split counterpart. There is no fresh-onset
example in this test split that is *not* attributable to one of these two
events, because the severity split's holdout construction makes `event_3`/
`event_4` the only severity->3 sources available to produce one.

## 4. Confidence/probability analysis

Risk-probability distributions for the 817 test-split positive examples
(GAT seed 42, representative of the pattern seen across seeds/encoders):

| | n | Mean | Median | Min | Max |
|---|---:|---:|---:|---:|---:|
| Caught (`event_2`) | 360 | 0.9976 | 0.9997 | 0.8292 | 1.0000 |
| Missed (`event_3`/`event_4`) | 457 | 2.86e-5 | 1.52e-6 | 1.43e-12 | 1.77e-3 |

**Zero overlap** between the two distributions (max of missed =
0.00177, min of caught = 0.829) -- a gap of roughly five orders of
magnitude in probability mass, not a borderline or near-threshold
pattern. The model is not expressing uncertainty about the 457 missed
examples; it assigns them probability indistinguishable from a
confidently-true-negative example. No threshold adjustment within any
operationally reasonable range changes this outcome.

## 5. Operational metrics from Workstream D

New module `src/scm_dataset/modeling/early_warning_metrics.py`:
`precision_at_recall`, `recall_at_precision` (via
`sklearn.metrics.precision_recall_curve`, validated against a
hand-derived, sklearn-cross-checked reference) and `false_alarms_per_window`.
`evaluate.py::compute_warning_times` (average warning lead time) already
existed and was reused unmodified -- **no existing evaluation behavior was
changed**, as required.

Applied to the existing GAT/GCN severity runs (5 seeds each, no new
training):

| Metric | GAT (range across seeds) | GCN (range across seeds) |
|---|---|---|
| Precision @ 10% recall (fresh-onset vs. negatives) | 0.0089-0.0106 | 0.0081-0.0091 |
| Recall @ 50% precision (fresh-onset vs. negatives) | 0.0, every seed | 0.0, every seed |
| False alarms per prediction window (mean) | 8.1-33.4 | 10.0-20.4 |
| Average warning lead time (dataset-wide, all 46 raw onsets) | 4.0 periods, but only 11/46 onsets (24%) produced any warning at all; no partial lead times observed | (same underlying onset set) |

Precision @ 10% recall (~1%) sits barely above the fresh-onset-vs-negative
base rate (0.81%). Recall @ 50% precision is exactly 0.0 in every seed
examined, both encoders. These operational figures are consistent with,
and corroborate, the probability-separation finding in Section 4; they do
not establish any additional, independent cause.

## 6. Justification for not running the horizon and loss experiments

**The current evidence does not justify running Workstreams B (horizon
variation: 1/3/5 periods ahead) or C (loss-function variation) at this
time.** The reasoning:

- Sections 1-4 establish that the test-period failures trace to two
  specific events (`event_3`, `event_4`) whose severity band has zero
  representation anywhere in the training split, and that the model's
  output on those examples is confidently near-zero rather than
  borderline or miscalibrated.
- Workstream B would vary how far into the future the prediction target
  `Y(t)` looks. Nothing in the evidence gathered here speaks to whether a
  different look-ahead window would change what the model has been
  exposed to during training -- that is an empirical question Workstreams
  A/D were not designed to answer, and no run was performed to test it.
- Workstream C would vary the training loss function. Phase 01's existing
  `balanced` (pos_weight) runs, already analyzed above, show the same
  near-zero-probability pattern on the missed examples; per instruction,
  this is treated as the class-balanced baseline, and its comparability
  was verified (`configs/{gat,gcn}_severity.yaml` both already specify
  `class_weighting: balanced`, and both encoders' severity runs analyzed
  in Sections 2-5 used it). A different loss function was not run, so
  this report cannot and does not state that focal loss or any other
  reweighting scheme would fail -- only that nothing in the evidence
  gathered here points to the training objective, rather than the
  training data's event coverage, as the locus of the failure, which is
  why launching that experiment now is not supported by what has been
  measured.
- **This report does not claim horizon variation or focal loss are
  proven ineffective.** It states that the diagnostic evidence gathered
  in Workstreams A and D points to a training-data coverage gap as the
  explanation consistent with what was observed, and that no experiment
  was run that would let this report make a claim one way or the other
  about those two interventions' actual effect. Testing them would
  require running them, which this phase was scoped not to do.

## 7. Limitations and implications for future dataset design

- **Extremely small effective event sample**: the entire severity-split
  test-period outcome (both the 360 caught and 457 missed examples) is
  attributable to 3 of this dataset's 6 total events. The 817 positive
  test examples are repeated (supplier, time) snapshots of a handful of
  ongoing events, not 817 independent disruption instances. Every finding
  in this report characterizes this specific benchmark's small event set;
  it is not a general claim about "severity 4-5 disruptions" as a broad
  class.
- **Implication for future dataset design** (relevant to Phase 11,
  dataset/generalization robustness, if and when approved): a dataset
  with only one event per severity band above the training threshold
  cannot distinguish "the model cannot generalize to higher severity"
  from "this one particular event happened to be hard." Future dataset
  generation intended to support severity-OOD evaluation would need
  multiple independent event instances per held-out severity band (and
  per event type) before a horizon- or loss-function intervention could
  be tested against a sample large enough to attribute an effect to the
  intervention rather than to which specific event happened to be held
  out.
- **Relationship to prior work**: this sharpens, rather than contradicts,
  `docs/results/QGNN_V4_CLASSICAL_BASELINE.md`'s earlier finding (for
  GraphSAGE) that "no genuine leading indicator of a fresh onset exists
  in the dynamic features at the prediction horizon used." This report
  adds a specific, event-level mechanism consistent with that finding for
  GAT and GCN: the absence of indicator is attributable to the training
  split never containing an event of comparable severity/type, not to a
  horizon-length or loss-weighting artifact -- though, as stated in
  Section 6, that specific causal attribution has not been tested against
  an alternative horizon or loss configuration.
- Workstream D's warning-lead-time statistic rests on only 11 of 46
  dataset-wide raw onsets producing any warning at all, with no partial
  lead times observed -- too small a sample to treat as a precise
  operational figure beyond the binary pattern it shows.

## Findings labeling

- Class distribution, confusion structure, risk-probability separation:
  **reproduced** (extracted from existing Phase 01 artifacts).
- Event-level attribution (`event_2`/`event_3`/`event_4` analysis):
  **newly generated**, this phase.
- Workstream D metrics and their application to existing runs: **newly
  generated**, this phase.
- Relationship to the prior GraphSAGE "no leading indicator" finding:
  **historical** (cited, sharpened, not restated as new).
- Effect of horizon variation or alternative loss functions: **not
  tested** -- no claim made in either direction.

## Artifact References

- `experiments/classical_gnn/202611*_{gat,gcn}_severity_seed<N>/predictions.csv` (Phase 01, reused)
- `data/benchmark/scm_v1_black_swan_seed43/events/events.csv`, `event_impact.csv`
- `data/benchmark/scm_v1_black_swan_seed43/labels/supplier_labels.csv`
- `configs/gat_severity.yaml`, `configs/gcn_severity.yaml` (class_weighting verification)
- `src/scm_dataset/modeling/early_warning_metrics.py`
- `docs/results/QGNN_V4_CLASSICAL_BASELINE.md` (prior related finding, cited)
