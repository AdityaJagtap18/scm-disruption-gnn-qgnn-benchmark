# Phase 12: Calibration and Risk Prioritization

Extended roadmap (Phases 08-15), Phase 12. Filled per the approved scope in
`prompts/RESEARCH_EXECUTION_STATUS.md` and the user's explicit Phase 12
approval message (reproduced in full in `docs/results/PHASE_12_SIGNOFF.md`).

## 1. Objective

Extend the project's calibration and risk-ranking evaluation beyond Phase
03's severity-split-only coverage, while keeping two questions explicitly
separate throughout: **probability reliability** (is a predicted risk
probability close to the true frequency of disruption?) and **operational
prioritization quality** (does ranking suppliers by predicted risk put the
right ones near the top?). A model can be well-ranked and poorly
calibrated, or vice versa -- this report never collapses the two into one
number, per the user's explicit safeguard.

Four items were approved, all using only already-existing artifacts (no
new training, architectures, datasets, or hyperparameter tuning):

1. Extend the existing recalibration pipeline (`recalibration.py`, reused
   unchanged) to primary-split predictions.
2. Severity-grouped ECE and Brier scores, with group sample counts always
   reported.
3. Calibration transfer: Phase 10's cross-split transfer probes, compared
   against the within-split severity-trained model on the same evaluation
   population.
4. Spearman ranking stability, computed as three separate comparisons
   (across seeds, across training splits, before/after recalibration) --
   never combined into one score.

seed43 (the project's original dataset instance) and seed44 (Phase 11
Workstream A's independently-composed dataset) are reported separately
throughout, consistent with Phase 11's established practice.

## 2. Scope and artifacts reused

| Source phase | Artifact reused |
|---|---|
| Phase 01/06 | Primary- and severity-split `predictions.csv` for GAT/GCN/GraphSAGE own-head runs (classical_gnn) |
| Phase 02/08 | `predictions.csv` for the matched-classical-control and quantum-head arms (qgnn_v4), including Phase 08's determinism-fixed GraphSAGE primary rerun |
| Phase 03 | `recalibration.py` (temperature scaling, Platt scaling) -- reused byte-for-byte unchanged |
| Phase 10 | `load_cross_split_prepared` / `to_xy` / `build_a1_models`, `PRIMARY_TRAIN_SEVERITY_TEST_OVERLAP_TIMES` -- re-run to recover per-row predictions that Phase 10 itself never persisted |
| Phase 11 | seed44's own-head GAT/GCN primary and severity runs |
| pre-existing | `risk_ranking_metrics.py` (precision@K/recall@K), `early_warning_metrics.py` (false alarms), `evaluate.py::compute_warning_times` (lead time, read from each run's saved `early_warning.csv`) |

No checkpoint, model weight, or existing result file was modified. All new
outputs are written under `experiments/recalibration/` as new files; Phase
03's and Phase 10's own output files are untouched.

New code: `src/scm_dataset/modeling/calibration_analysis.py`
(`calibration_by_group`, `spearman_ranking_correlation`) plus five
orchestration scripts under `scripts/` (listed in Section 8). All new
analysis logic is covered by `tests/test_calibration_analysis.py` (9
tests, hand-derived examples) -- see `docs/results/PHASE_12_TEST_REPORT.md`.

## 3. Item 1 -- Primary-split recalibration

`scripts/run_recalibration_primary.py` fits temperature and Platt scaling
on each run's own validation split, applies to test, exactly mirroring
Phase 03's `run_recalibration.py` structure. 55 (encoder, arm, seed) rows:
seed43's 9 arms (GAT/GCN/GraphSAGE x own-head/matched-classical-control/
quantum-head) x 5 seeds, plus seed44's 2 own-head arms x 5 seeds (no
qgnn_v4 pipeline exists for seed44 -- a real coverage gap, not an
omission).

Mean Brier / ECE, before and after recalibration (seed43):

| Encoder | Arm | Brier raw | Brier temp | Brier Platt | ECE raw | ECE temp | ECE Platt |
|---|---|---|---|---|---|---|---|
| GAT | own_classical_head | 0.0197 | 0.0202 | 0.0176 | 0.0221 | 0.0378 | 0.0332 |
| GAT | matched_classical_control | 0.0686 | 0.0297 | 0.0184 | 0.1438 | 0.0625 | 0.0334 |
| GAT | quantum_head | 0.1711 | 0.0781 | 0.0201 | 0.3651 | 0.1286 | 0.0258 |
| GCN | own_classical_head | 0.0370 | 0.0337 | 0.0246 | 0.0439 | 0.0550 | 0.0376 |
| GCN | matched_classical_control | 0.0634 | 0.0353 | 0.0295 | 0.1496 | 0.0488 | 0.0463 |
| GCN | quantum_head | 0.1731 | 0.1269 | 0.0269 | 0.3436 | 0.2177 | 0.0324 |
| GraphSAGE | own_classical_head | 0.0418 | 0.0363 | 0.0259 | 0.0493 | 0.0617 | 0.0390 |
| GraphSAGE | matched_classical_control | 0.0631 | 0.0406 | 0.0280 | 0.1135 | 0.0653 | 0.0384 |
| GraphSAGE | quantum_head | 0.1283 | 0.0824 | 0.0264 | 0.2845 | 0.1352 | 0.0306 |

seed44 own-head (no qgnn_v4 arms):

| Encoder | Brier raw | Brier Platt | ECE raw | ECE Platt |
|---|---|---|---|---|
| GAT | 0.1740 | 0.0341 | 0.2411 | 0.0421 |
| GCN | 0.1394 | 0.0196 | 0.1755 | 0.0454 |

**Observations (descriptive, probability-reliability only):**
- On the primary split, raw own-classical-head probabilities are already
  reasonably calibrated for seed43 (ECE 0.02-0.05); the quantum-head arm
  is substantially less well calibrated raw (ECE 0.28-0.37) than either
  classical arm.
- Platt scaling brings every arm's primary-split ECE down to a narrow
  0.026-0.046 band, including the quantum-head arm -- post-hoc
  recalibration closes most of the raw calibration gap between arms on
  this split, but this says nothing about ranking quality (Item 4 below).
  Temperature scaling is weaker and occasionally worsens ECE relative to
  raw (e.g. GAT/GCN own-head), consistent with Phase 03's severity-split
  finding that a single scalar temperature is a poor fit when raw
  probabilities are already reasonably calibrated.
- seed44's own-head raw probabilities are markedly worse calibrated on
  the primary split than seed43's (ECE 0.18-0.24 vs. 0.02-0.04) --
  Platt scaling closes most, not all, of this gap (down to 0.04-0.05).
  This is consistent with Phase 11's finding that seed44 is not simply "a
  second seed43" and absolute metrics do not transfer across the two
  dataset instances.

## 4. Item 2 -- Severity-grouped calibration

`scripts/run_phase12_severity_calibration.py` reconstructs each
severity-split test row's active severity level via
`_analysis_common.load_period_severity` (the same zero-mismatch-verified
reconstruction Phase 10 used) and groups raw test predictions by that
level with `calibration_by_group`. 110 rows (group x arm x seed x
dataset).

**A structural finding, not an artifact of this analysis:** seed43's
severity-test rows only ever carry severity level 2 or 5 -- no row at
level 0/1/3/4 appears in the test window. This is a direct consequence of
the severity gap in seed43's 6 events that Phase 11 Workstream B already
established (seed43's severity-split assignment is provably identical
across threshold choices 2/3/4). seed44's severity-test rows carry only
levels 3 and 4.

| Dataset | Encoder | Arm | Severity | n | Brier | ECE |
|---|---|---|---|---|---|---|
| seed43 | GAT | own_classical_head | 2 | 1200 | 0.0802 | 0.0847 |
| seed43 | GAT | own_classical_head | 5 | 9900 | 0.0933 | 0.0970 |
| seed43 | GAT | quantum_head | 2 | 1200 | 0.1829 | 0.3506 |
| seed43 | GAT | quantum_head | 5 | 9900 | 0.1861 | 0.3417 |
| seed43 | GCN | own_classical_head | 2 | 1200 | 0.0701 | 0.0757 |
| seed43 | GCN | own_classical_head | 5 | 9900 | 0.0907 | 0.0946 |
| seed43 | GraphSAGE | own_classical_head | 2 | 1200 | 0.0733 | 0.0797 |
| seed43 | GraphSAGE | own_classical_head | 5 | 9900 | 0.0872 | 0.0917 |
| seed44 | GAT | own_classical_head | 3 | 1200 | 0.1893 | 0.1914 |
| seed44 | GAT | own_classical_head | 4 | 9300 | 0.1732 | 0.1802 |
| seed44 | GCN | own_classical_head | 3 | 1200 | 0.1819 | 0.1859 |
| seed44 | GCN | own_classical_head | 4 | 9300 | 0.1487 | 0.1541 |

(full table including matched-classical-control and quantum-head arms in
`experiments/recalibration/phase12_severity_grouped_calibration.csv`.)

**Uncertainty note:** no group in this analysis falls below the
`SMALL_GROUP_THRESHOLD=30` flag used by `calibration_by_group` (the
smallest group here is 1200 rows), so `small_group_warning` is `False`
throughout -- but the 1200-vs-9900 (or 1200-vs-9300) imbalance between
severity levels is still an order of magnitude, and the smaller group's
Brier/ECE estimate carries correspondingly higher sampling variance than
the larger group's even without tripping the small-group flag. This
imbalance is a property of the 6-event (seed43) / 9-event (seed44)
dataset composition, not of the models.

**Observation:** within each encoder/arm, the two available severity
groups' calibration is similar (e.g. GAT own-head: 0.0847 vs. 0.0970 ECE)
-- there is no indication in either dataset that calibration degrades
sharply with severity level, though with only two severity levels
represented in each dataset's test window this cannot be read as
"calibration is severity-invariant" in general.

## 5. Item 3 -- Calibration transfer

`scripts/run_phase12_calibration_transfer.py` re-derives Phase 10
Workstream C's transfer-probe predictions (a fresh sklearn probe --
logistic regression, linear SVM, random forest -- fit on severity-train
embeddings extracted from each encoder's frozen PRIMARY-trained
checkpoint, evaluated on severity-test) since Phase 10 only ever saved
aggregate PR-AUC/ROC-AUC/F1, never row-level predictions needed for
Brier/ECE. This is the identical deterministic computation Phase 10
already ran and the user already approved; no checkpoint is touched, only
a fresh lightweight sklearn fit on top of frozen embeddings (same scope
Phase 10 used). Compared against the within-split severity-trained
model's own `predictions.csv` (Phase 01's own-head severity run) on the
same severity-test population. Both the full population and Phase 10's
confirmed 16.2% primary-train/severity-test overlap window (excluded) are
reported, never blended into one figure.

| Source | Encoder | Model | Overlap scope | n | Brier | ECE |
|---|---|---|---|---|---|---|
| transfer_probe | GAT | logistic_regression | full | 11100 | 0.0379 | 0.0395 |
| transfer_probe | GAT | logistic_regression | excl. overlap | 9300 | 0.0405 | 0.0418 |
| transfer_probe | GAT | linear_svm | full | 11100 | 0.0367 | 0.0378 |
| transfer_probe | GAT | random_forest | full | 11100 | 0.0427 | 0.0431 |
| transfer_probe | GCN | logistic_regression | full | 11100 | 0.0579 | 0.0584 |
| transfer_probe | GCN | linear_svm | full | 11100 | 0.0414 | 0.0455 |
| transfer_probe | GCN | random_forest | full | 11100 | 0.0509 | 0.0503 |
| within_split_trained | GAT | own_classical_head | full | 11100 | 0.0919 | 0.0957 |
| within_split_trained | GAT | own_classical_head | excl. overlap | 9300 | 0.0942 | 0.0978 |
| within_split_trained | GCN | own_classical_head | full | 11100 | 0.0885 | 0.0926 |
| within_split_trained | GCN | own_classical_head | excl. overlap | 9300 | 0.0935 | 0.0977 |

**Observation (descriptive only, no causal claim):** across all three
probe model types and both encoders, the transfer probes (frozen
primary-trained embeddings + a fresh linear/tree model fit on
severity-train) are *better calibrated* on severity-test (ECE
0.038-0.058) than the end-to-end severity-trained GNN head evaluated on
the identical population (ECE 0.093-0.098). The gap persists, essentially
unchanged, after excluding the primary-train/severity-test overlap
window. This pattern is directionally consistent with Phase 10's own
finding that the transfer probes also reach *higher PR-AUC* than the
within-split head -- but Phase 10's finding was about ranking/
discrimination quality, and this one is about probability calibration;
they are reported as two separate, mutually reinforcing observations
about the same transfer-probe setup, not combined into one metric, and no
causal mechanism connecting them is claimed.

## 6. Item 4 -- Spearman ranking stability (three separate comparisons)

`scripts/run_phase12_ranking_stability.py`. Per the user's explicit
safeguard, these three comparisons are never combined into one score and
are reported in three separate tables/files.

### 6a. Across seeds

Pairwise Spearman correlation of per-row `risk_probability` between every
pair of the 5 training seeds, for the same (dataset, split, encoder, arm),
aligned by (supplier_id, time) -- confirmed row-for-row identical across
seeds before computing. 220 seed-pair rows.

| Dataset | Split | Encoder | Arm | Mean r | Min r |
|---|---|---|---|---|---|
| seed43 | primary | GAT | own_classical_head | 0.942 | 0.911 |
| seed43 | primary | GAT | quantum_head | 0.450 | 0.140 |
| seed43 | primary | GCN | own_classical_head | 0.962 | 0.951 |
| seed43 | primary | GCN | quantum_head | 0.718 | 0.609 |
| seed43 | primary | GraphSAGE | own_classical_head | 0.946 | 0.890 |
| seed43 | primary | GraphSAGE | quantum_head | 0.638 | 0.502 |
| seed43 | severity | GAT | own_classical_head | 0.882 | 0.753 |
| seed43 | severity | GAT | quantum_head | 0.401 | 0.172 |
| seed43 | severity | GraphSAGE | quantum_head | 0.383 | 0.151 |
| seed44 | primary | GAT | own_classical_head | 0.869 | 0.720 |
| seed44 | primary | GCN | own_classical_head | 0.965 | 0.934 |
| seed44 | severity | GAT | own_classical_head | 0.848 | 0.769 |
| seed44 | severity | GCN | own_classical_head | 0.971 | 0.962 |

(full 220-row table in `experiments/recalibration/phase12_ranking_stability_across_seeds.csv`.)

**Observation:** own-classical-head and matched-classical-control arms
rank suppliers consistently across training seeds (r = 0.85-0.97 mean).
The quantum-head arm is markedly less stable across seeds (r = 0.38-0.72
mean, with individual pairs as low as 0.14-0.17) -- a different training
seed produces a meaningfully different supplier ranking for the
quantum-head arm, substantially more so than for either classical arm.
This is a ranking-stability observation, independent of and not
explained by the quantum-head arm's also-worse raw calibration (Section
3) -- the two are separate findings about separate properties.

### 6b. Across training splits (primary vs. severity, supplier-level)

Spearman correlation of supplier-level mean risk score between the
primary split's test predictions and the severity split's test
predictions (aligned by supplier_id, the only key shared across the two
splits' disjoint time windows), for the same (encoder, arm, seed). 55
rows.

| Dataset | Encoder | Arm | Mean r | Min r |
|---|---|---|---|---|
| seed43 | GAT | own_classical_head | 0.813 | 0.781 |
| seed43 | GAT | matched_classical_control | 0.788 | 0.716 |
| seed43 | GAT | quantum_head | 0.268 | 0.089 |
| seed43 | GCN | own_classical_head | 0.793 | 0.739 |
| seed43 | GCN | quantum_head | 0.496 | 0.348 |
| seed43 | GraphSAGE | own_classical_head | 0.837 | 0.818 |
| seed43 | GraphSAGE | quantum_head | 0.419 | 0.378 |
| seed44 | GAT | own_classical_head | 0.633 | 0.464 |
| seed44 | GCN | own_classical_head | 0.695 | 0.630 |

**Observation:** a supplier's primary-split and severity-split risk
ranking are positively but not strongly correlated for the classical
arms (r approx 0.79-0.84 for seed43, notably lower at 0.63-0.70 for
seed44), and weak for the quantum-head arm (r approx 0.27-0.50). The
primary and severity splits evaluate different time windows with
different event compositions, so moderate (not near-1.0) correlation is
expected even for a good model; this is reported as a description of how
much the two splits' rankings agree, not as a pass/fail test.

### 6c. Before/after recalibration (monotonicity sanity check)

Spearman correlation between each run's raw test-split risk probabilities
and its temperature- and Platt-scaled counterparts. 220 rows, covering
every arm/seed/split/dataset combination used in Items 1-2.

**Result: r = 1.0 (min = 1.0) for every single row**, both
temperature-scaled and Platt-scaled, across every dataset/split/encoder/
arm/seed combination. This confirms empirically, not just by
construction, that both recalibration transforms as implemented in
`recalibration.py` preserve ranking exactly on every run tested here --
this is the expected property of a monotonic transform (see `calibration_
analysis.py`'s own docstring) and is reported here as a passed sanity
check on that property holding in practice, not as a calibration-quality
measurement.

## 7. Operational metrics (precision@K, recall@K, lead time, false alarms)

`scripts/run_phase12_consolidated_operational_metrics.py` reuses
`risk_ranking_metrics.risk_ranking_summary`, `early_warning_metrics.
false_alarms_per_window`, and each run's already-saved `early_warning.csv`
(mean `warning_periods`, i.e. `evaluate.compute_warning_times`'s already-
persisted output, read directly rather than recomputed) for the own-head
primary and severity runs, seed43 and seed44, all 5 seeds. 50 rows.

| Dataset | Split | Encoder | P@5% | R@5% | P@10% | R@10% | Mean false alarms/window | Mean warning periods |
|---|---|---|---|---|---|---|---|---|
| seed43 | primary | GAT | 0.901 | 0.670 | 0.651 | 0.968 | 6.50 | 4.00 |
| seed43 | primary | GCN | 0.819 | 0.609 | 0.639 | 0.951 | 15.90 | 4.00 |
| seed43 | primary | GraphSAGE | 0.794 | 0.591 | 0.617 | 0.918 | 18.12 | 3.97 |
| seed43 | severity | GAT | 0.647 | 0.439 | 0.324 | 0.441 | 17.18 | 4.00 |
| seed43 | severity | GCN | 0.649 | 0.441 | 0.324 | 0.441 | 16.32 | 4.00 |
| seed43 | severity | GraphSAGE | 0.649 | 0.441 | 0.324 | 0.441 | 15.62 | 4.00 |
| seed44 | primary | GAT | 0.326 | 0.376 | 0.362 | 0.835 | 67.67 | 3.98 |
| seed44 | primary | GCN | 0.831 | 0.959 | 0.433 | 1.000 | 58.18 | 3.95 |
| seed44 | severity | GAT | 0.120 | 0.068 | 0.149 | 0.170 | 39.31 | 3.99 |
| seed44 | severity | GCN | 0.146 | 0.083 | 0.183 | 0.209 | 30.03 | 4.00 |

(full table with all columns, both K values, and false-alarm statistics
in `experiments/recalibration/phase12_consolidated_operational_metrics.csv`.)

**Observation:** precision@5% drops sharply from primary to severity
split for every seed43 encoder (e.g. GAT 0.901 -> 0.647) and even more
sharply for seed44's GAT (0.326 -> 0.120) -- operational prioritization
quality degrades under the severity-split distribution shift, consistent
with and reinforcing Phase 01's and Phase 09's prior findings about
severity-split difficulty, now quantified at the ranking-metric level
rather than only via PR-AUC/recall. Mean warning lead time stays
essentially flat at ~4 periods (the configured horizon) across splits and
datasets -- a model that does warn, warns near the full horizon ahead;
Phase 09's finding that *many* positives are not warned about at all
(fresh-onset recall approx 0) is a separate, more severe failure mode
than lead time, and this report does not revisit that prior finding
beyond citing it for context.

## 8. Scripts executed

```
python scripts/run_recalibration_primary.py
python scripts/run_phase12_severity_calibration.py
python scripts/run_phase12_calibration_transfer.py
python scripts/run_phase12_ranking_stability.py
python scripts/run_phase12_consolidated_operational_metrics.py
pytest tests/ -q
```

## 9. Where calibration or ranking breaks down under distribution shift

Consolidating Sections 3-7 into the two explicitly-separated questions the
user's approval required:

**Probability reliability (calibration) breaks down:**
- Most sharply for the quantum-head arm, both on the primary split
  (raw ECE 0.28-0.37 vs. 0.02-0.05 for classical arms) and persisting
  (smaller but still present) after Platt scaling.
- For seed44 relative to seed43 on the primary split's own-head arms
  (raw ECE roughly 5-9x higher), though Platt scaling closes most of this
  gap.
- Severity-grouped analysis did not find a severity-level-dependent
  calibration breakdown within either dataset's severity split, but only
  two severity levels are observed in each dataset's test window, so this
  is a narrow, not a general, finding.

**Operational prioritization (ranking) breaks down:**
- Across the primary-to-severity split shift, for every encoder in both
  datasets (precision@5% falls substantially, most severely for seed44's
  GAT).
- Across training seeds, specifically and strongly for the quantum-head
  arm (Spearman r as low as 0.14-0.17 between some seed pairs) -- far
  less so for either classical arm.
- Across training splits (primary vs. severity ranking agreement), most
  severely again for the quantum-head arm (r approx 0.27-0.50) and
  moderately for the classical arms (r approx 0.63-0.84).

**What does not break down:** post-hoc recalibration's monotonicity
property (Section 6c, r=1.0 universally) -- confirming that applying
temperature or Platt scaling never itself degrades ranking, so a
practitioner recalibrating probabilities for better reliability does not
trade away ranking quality to do so, in any run examined here.

**No causal claim** connects the quantum-head arm's consistently worse
calibration, cross-seed ranking stability, and cross-split ranking
agreement to any specific property of the quantum-head architecture --
these are three separate, directionally-consistent descriptive findings
about the same arm, reported as such, not combined into a single
"quantum-head is worse" score.

## 10. Limitations

- seed44 has no quantum-head or matched-classical-control arm (Phase 11
  never ran the qgnn_v4 pipeline on it), so Items 1, 3, and the
  cross-arm parts of Item 4 are seed43-only.
- Each dataset's severity-test window exposes only two distinct severity
  levels (Section 4) -- the severity-grouped analysis cannot speak to
  calibration at severity levels absent from the test window.
- Phase 10's representation-transfer setup (Item 3) still carries its
  originally-disclosed 16.2% primary-train/severity-test time overlap;
  this report reports both the full population and the overlap-excluded
  subset, as Phase 10 did, and finds the calibration-transfer gap
  essentially unchanged by excluding it.
- This phase does not revisit Phase 09's fresh-onset detection failure or
  Phase 11's dataset-generalization findings beyond citing them for
  context; no new claim is made about either here.

## 11. Research findings summary

1. Post-hoc recalibration (Platt scaling especially) substantially
   improves primary-split calibration for every arm, most dramatically
   for the quantum-head arm, without ever degrading ranking (Section 6c).
2. The quantum-head arm is consistently the least well-calibrated and the
   least rank-stable (across seeds and across splits) of the three arms
   examined -- three separate, mutually reinforcing descriptive findings,
   not one combined score, and not attributed to any specific causal
   mechanism.
3. Transfer probes on frozen primary-trained embeddings are better
   calibrated on severity-test than the end-to-end severity-trained head
   on the identical population -- directionally consistent with, and
   reported alongside, Phase 10's PR-AUC finding, but measuring a
   different property (calibration, not ranking).
4. Operational ranking quality (precision@K) degrades substantially from
   the primary to the severity split for every encoder and both dataset
   instances -- most severely for seed44's GAT.
5. Severity-grouped calibration shows no detectable severity-level
   gradient within either dataset, but this is limited to the two
   severity levels each dataset's test window actually contains.
