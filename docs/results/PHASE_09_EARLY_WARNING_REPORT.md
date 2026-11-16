# Experiment Report -- Phase 09: Early Disruption Detection (Workstreams A & D)

Filled per `prompts/templates/EXPERIMENT_REPORT_TEMPLATE.md`. Scope
approved: Workstreams A and D only. No new training runs were launched.
Workstreams B and C's go/no-go decision is the deliverable at the end of
this report, per instruction.

## Experiment ID

PHASE09-EARLY-WARNING-WORKSTREAMS-A-D

## Research Hypothesis

None pre-registered -- this is a diagnostic phase, using only already-
saved artifacts from Phase 01 (GAT/GCN severity runs) plus new,
independently-tested metric code (Workstream D) and new read-only
correlation analysis (Workstream A). No model was trained or modified.

## Workstream A: Failure profile

### Class distribution and confusion structure (severity split, test, both encoders, every seed)

| | Count |
|---|---:|
| Total test examples | 11,100 |
| Total positive (actual_disruption=1) | 817 |
| Fresh-onset positives | 84 |
| Already-ongoing positives | 733 |
| **Caught** (predicted=1) | 360 (all already-ongoing; 0-2 fresh-onset, seed-dependent) |
| **Missed** (predicted=0) | 457 (373 already-ongoing + 84 fresh-onset) |

This exact 360/733/84 split is **identical across both encoders and
10 of 11 seeds examined** (one GAT seed catches 2/84 fresh-onset instead
of 0) -- confirming this is a structural property of the data/model
interaction, not seed noise.

### The caught/missed boundary is not a calibration issue

Risk-probability distributions for the test split's 817 positive examples
(GAT seed 42, representative):

| | n | Mean | Median | Min | Max |
|---|---:|---:|---:|---:|---:|
| Caught (predicted=1) | 360 | 0.9976 | 0.9997 | 0.8292 | 1.0000 |
| Missed (predicted=0) | 457 | 2.86e-5 | 1.52e-6 | 1.43e-12 | 1.77e-3 |

**Zero overlap** between the two distributions (max of missed = 0.00177,
min of caught = 0.829). The model is not uncertain about the 457 missed
examples -- it is confidently wrong. No threshold adjustment within any
reasonable range would change this; the gap between "missed" and
"caught" probability mass is roughly five orders of magnitude.

### Root cause: training-distribution exposure, not onset-type or horizon

This dataset (`scm_v1_black_swan_seed43`) contains exactly **6 generating
events total**. Tracing which event drives each positive example (via
each event's `[start_time, start_time+duration+recovery_delay+recovery_periods)`
window and `affected_suppliers` list):

| Group | n | Driving event(s) | Severity | Event start | Train-range severity? |
|---|---:|---|---:|---:|---|
| Caught (all already-ongoing) | 360 | `event_2` only (geopolitical) | 2 | t=46 (**during train**) | Yes |
| Missed already-ongoing | 373 | `event_3` (logistics, 372) / `event_4` (cyberattack, 1) | 5 / (event_4's) | t=67 / later | No |
| Missed fresh-onset | 84 | `event_3` (logistics, 80) / `event_4` (cyberattack, 4) | 5 / (event_4's) | t=67 / later | No |

`event_2` (geopolitical, severity 2 -- within the training severity range
of <=3) starts at t=46, **during the training period**, with a 39-period
recovery tail extending to t=100 -- covering the entire severity-split
test window (t=63-99). **The 360 "caught" examples are not evidence of
generalization at all: they are the model recognizing the same
already-familiar, already-trained-on disruption signature as it
persists into the test window**, not detecting anything new or
out-of-distribution.

`event_3` (logistics, severity 5) and `event_4` (cyberattack) are the
**only** severity->3 events in the dataset, and they drive essentially
all 457 missed positives (both fresh-onset and already-ongoing). These
are genuinely novel severity/event-type combinations the model never saw
anything resembling during training (train severity capped at <=3) --
consistent with, and sharpening, the prior finding in
`docs/results/QGNN_V4_CLASSICAL_BASELINE.md` ("no genuine leading
indicator of a fresh onset exists in the dynamic features at the
prediction horizon used") for GraphSAGE: here, for GAT/GCN, the issue is
not merely "no leading indicator" in general, but specifically **zero
training exposure to this severity/event-type regime**, evidenced by
confidently-near-zero (not merely low or uncertain) probabilities.

**This reframes the fresh-onset/already-ongoing distinction itself**:
the real divide is not "is the disruption already visible" vs. "is it
new" -- it is "does this example trace to an event type/severity the
model saw during training" vs. "does it trace to one it never saw at
all." Already-ongoing examples driven by the novel-severity events
(`event_3`/`event_4`) are missed just as completely as fresh-onset ones.

### Critical limitation: extremely small effective event sample

**The entire severity-split test-period outcome (both the 360 "successes"
and the 457 "failures") is attributable to literally 3 individual event
instances** (`event_2`, `event_3`, `event_4`) out of 6 total events in
the dataset. The 817 positive test examples are not 817 independent
observations of distinct disruption instances -- they are repeated
(supplier, time) snapshots of a handful of ongoing events. **Every
finding in this report characterizes this specific benchmark's small
event set, not a general claim about "severity 4-5 disruptions."** Any
future work (Phase 11, dataset/generalization robustness) that generates
additional independent datasets would materially change the sample size
available for this kind of analysis.

## Workstream D: new metrics, implemented, tested, and applied

New module `src/scm_dataset/modeling/early_warning_metrics.py`:
`precision_at_recall`, `recall_at_precision` (both via
`sklearn.metrics.precision_recall_curve`, independently validated against
a hand-derived, sklearn-cross-checked reference example), and
`false_alarms_per_window`. `evaluate.py::compute_warning_times` (average
warning lead time) already existed and was reused unmodified, not
reimplemented -- **no existing evaluation behavior was changed**.

Applied to the existing GAT/GCN severity runs (5 seeds each, no new
training):

| Metric | GAT (range across seeds) | GCN (range across seeds) |
|---|---|---|
| Precision @ 10% recall (fresh-onset vs. negatives) | 0.0089-0.0106 | 0.0081-0.0091 |
| Recall @ 50% precision (fresh-onset vs. negatives) | **0.0 every seed** | **0.0 every seed** |
| False alarms per prediction window (mean) | 8.1-33.4 | 10.0-20.4 |
| Average warning lead time (dataset-wide, all 46 raw onsets) | 4.0 periods, but only 11/46 onsets (24%) ever warned at all; **no partial lead times observed -- every warned onset got exactly the maximum possible 4-period lead, nothing in between** | (same split/labels; model-independent for this specific stat's underlying onset set) |

**Precision @ 10% recall (~1%) is barely above the fresh-onset-vs-negative
base rate (0.81%)** -- there is effectively no useful ranking signal to
trade off, consistent with Workstream A's probability-separation finding.
**Recall @ 50% precision is exactly 0.0 for every single seed and both
encoders** -- the model cannot catch a single fresh onset while
maintaining even moderate precision, at any seed. The warning-lead-time
statistic's binary (all-or-nothing, n=11 onsets dataset-wide) pattern is
itself additional evidence for the small-sample caveat above.

## Recommendation for Workstreams B and C

**Root cause established**: the failure is driven by **zero training-
distribution exposure** to the specific severity/event-type regime behind
the missed examples (confidently-near-zero, not uncertain, predictions) --
not a horizon-lag issue, and not a class-imbalance/loss-weighting issue.

**Workstream B (horizon 1/3/5)**: **not evidence-supported.** Changing
the look-ahead window changes how far into the future `Y(t)` looks, not
whether the model has ever seen feature patterns resembling a severity-5
logistics event or the specific cyberattack event. Since the dataset's
test-period failures trace to exactly 2 event instances regardless of
look-ahead length, no horizon choice gives the model access to a feature
regime it never saw during training. **Recommend not launching the
30-run sweep.**

**Workstream C (loss function)**: per your instruction, `balanced`
(pos_weight) is the class-balanced baseline -- comparability verified:
Phase 01's severity runs for both GAT and GCN already used
`class_weighting: balanced` (confirmed in `configs/{gat,gcn}_severity.yaml`),
and this is the data already analyzed above. **This baseline already
shows the failure** -- reweighting a loss function cannot manufacture a
feature signal that is confidently absent from the input (the missed
examples' probabilities are ~1e-6, not borderline-near-threshold the way
a class-imbalance problem typically presents). **Not evidence-supported
as a fix; no further loss-function experiments recommended.**

**Overall recommendation: do not launch new training runs for Phase 09.**
The diagnosis is complete and the negative result (neither intervention
is expected to help, for a specific, evidenced mechanistic reason) is
itself the phase's deliverable, consistent with "negative results are
acceptable" and "test only evidence-supported interventions." If a
minimal confirmatory run is wanted for completeness (e.g., for the thesis
to demonstrate the interventions were tested, not merely reasoned about),
the cheapest option would be a single horizon variant (horizon=1, GAT
only, 5 seeds = 5 runs, ~15 minutes) rather than the full 50-run grid --
offered as an option, not proposed as necessary.

## Findings labeling

- Class distribution, confusion structure, risk-probability separation:
  **reproduced** (extracted from existing Phase 01 artifacts).
- Event-level root-cause tracing (event_2/event_3/event_4 analysis):
  **newly generated**, this phase.
- Workstream D metrics and their application to existing runs: **newly
  generated**, this phase.
- Relationship to the prior GraphSAGE "no leading indicator" finding:
  **historical** (cited, sharpened, not restated as new).

## Artifact References

- `experiments/classical_gnn/202611*_{gat,gcn}_severity_seed<N>/predictions.csv` (Phase 01, reused)
- `data/benchmark/scm_v1_black_swan_seed43/events/events.csv`, `event_impact.csv`
- `data/benchmark/scm_v1_black_swan_seed43/labels/supplier_labels.csv`
- `src/scm_dataset/modeling/early_warning_metrics.py`
- `docs/results/QGNN_V4_CLASSICAL_BASELINE.md` (prior related finding, cited)
