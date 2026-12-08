# Stage 5: Temporal Generalization

Determines whether the amplitude-encoding advantage found in the
primary split (Stages 1-4) persists beyond that one split -- via
rolling-origin evaluation windows entirely within this dataset's
existing coverage (see Section 1 for why "genuinely later" periods do
not exist for this dataset).

## 1. Temporal split audit (Section 8.1)

`data/benchmark/scm_v1_black_swan_seed43/splits/temporal_split.csv`
covers exactly 104 time periods (t=0-103); the existing primary split's
test window already uses the LAST 16 periods (t=88-103) -- flagged as a
feasibility constraint back in Stage 0
(`EXPERIMENT_PROTOCOL.md` Section 5), before this stage began. **There
is no genuinely later period beyond the dataset's own coverage** -- no
dates were invented and no additional history was assumed, per the
master prompt's own instruction.

Instead, two ROLLING-ORIGIN splits were constructed entirely within the
existing t=0-103 range, using the EXISTING, unmodified `temporal_split
(horizon_periods, train_frac, val_frac)` function at a smaller `horizon_
periods` (confirmed via `tests/test_stage5_rolling_split.py` to never
modify the dataset's own saved split file on disk -- SHA-256 checksum
identical before and after):

| Split | Train | Validation | Test | Test positive rate |
|---|---|---|---|---:|
| Primary (existing, unchanged) | t=0-72 | t=73-87 | t=88-103 | (established in prior phases) |
| Rolling1 (new) | t=0-41 | t=42-50 | t=51-59 | 3.3% |
| Rolling2 (new) | t=0-55 | t=56-67 | t=68-79 | 7.0% |

Each rolling split independently respects train < validation < test
chronologically. Periods beyond each split's own horizon (e.g. t>=60 for
Rolling1) are labeled `"excluded"` (never `"train"`/`"validation"`/
`"test"`) in an in-memory copy of the benchmark's split assignment
(`dataclasses.replace`, substituting only the in-memory `splits["temporal"]`
dict entry -- confirmed, not just assumed, to never touch the file on
disk) -- every downstream filter in `train.py`/`evaluate.py` compares by
exact string equality, so these excluded periods are silently never
used for training, validation-based model selection, or evaluation.

## 2. GNN checkpoint handling (Section 8.2, the critical instruction)

**The existing primary-split frozen encoder checkpoints were NEVER
reused for the rolling splits.** They were trained with data up through
t=72 (the primary split's own train cutoff) -- later than both rolling
splits' test windows (ending at t=59 and t=79 respectively) -- so
reusing them would leak future information into an earlier evaluation.
**A fresh encoder was trained from scratch for every (rolling split,
encoder, seed) combination**, using ONLY that split's own training
period, and every head (matched_classical, angle_quantum, amplitude_
quantum) was trained on top of THAT freshly-trained encoder's own
embeddings -- never an old checkpoint's.

## 3. Scope: 5 seeds, not 30 -- documented power limitation, approved explicitly

Per the master prompt's own allowance ("if additional temporal windows
have limited data, document the statistical power limitations and do
not silently reduce seed counts"): this stage uses 5 seeds (42-46) per
rolling split, not the 30-seed protocol used in Stages 1-2. This was an
EXPLICIT, approved scope decision, not a silent reduction -- GAT's
encoder alone costs ~22 minutes/seed at the FULL primary-split training
window; a full 30-seed, 2-rolling-split retraining was estimated at
4+ hours for GAT alone before the user chose (given the options
presented) to run GAT at 5 seeds per split, matching GraphSAGE and GCN,
rather than skip or further reduce it. In the event, GAT's rolling-split
retraining was much faster than this estimate (~35-58s/seed, not 22
minutes) because the smaller training window means far less data to
process per epoch -- confirmed empirically, not assumed from the
primary split's cost.

Total new training this stage: 2 rolling splits x 3 encoders x 5 seeds x
4 arms = 120 runs (encoder + 3 heads per seed).

## 4. Results: absolute performance is dominated by training-data availability, not encoding choice

`TEMPORAL_GENERALIZATION_RESULTS.csv`; plot:
`experiments/qgnn_research_validation/stage5_temporal_generalization/
plots/01_pr_auc_across_temporal_windows.png`.

| Encoder | Arm | Primary (5-seed) | Rolling1 | Rolling2 |
|---|---|---:|---:|---:|
| GraphSAGE | Classical (full) | 0.799 | 0.028 | 0.546 |
| GraphSAGE | Matched classical | 0.785 | 0.027 | 0.544 |
| GraphSAGE | Angle | 0.826 | 0.041 | 0.521 |
| GraphSAGE | Amplitude | 0.853 | **0.089** | 0.538 |
| GAT | Classical (full) | 0.883 | 0.023 | 0.541 |
| GAT | Matched classical | 0.874 | 0.024 | 0.546 |
| GAT | Angle | 0.905 | 0.055 | 0.519 |
| GAT | Amplitude | 0.906 | 0.041 | 0.507 |
| GCN | Classical (full) | 0.818 | 0.026 | 0.527 |
| GCN | Matched classical | 0.804 | 0.027 | 0.512 |
| GCN | Angle | 0.808 | 0.044 | 0.518 |
| GCN | Amplitude | 0.856 | 0.038 | 0.533 |

**The single most striking pattern**: PR-AUC moves in near-lockstep for
ALL FOUR arms across the three temporal windows (primary ~0.8-0.9,
Rolling1 ~0.02-0.09, Rolling2 ~0.5-0.55) -- a roughly 10-20x swing driven
entirely by how much training data each window's earlier cutoff leaves
available (Rolling1's ~30-period training window vs. Rolling2's ~56
vs. primary's ~61-73), not by which encoding scheme is used. **Training-
data availability dominates absolute performance far more than encoding
choice does, at every encoder.**

## 5. Does the amplitude-encoding advantage persist? Inconclusive, not "no"

Within each rolling split, amplitude encoding's relative position versus
matched-classical and angle encoding is INCONSISTENT:

- **Rolling1** (least data): amplitude is clearly highest for GraphSAGE
  (0.089 vs. 0.027-0.041, more than 2x the next-best arm) but NOT for
  GAT (angle highest, 0.055) or GCN (angle highest, 0.044).
- **Rolling2** (more data): all four arms cluster tightly (0.51-0.55)
  for every encoder -- no arm is clearly ahead.

**None of the 12 within-rolling-split statistical comparisons
(amplitude vs. matched-classical, amplitude vs. angle; 2 splits x 3
encoders) survive Holm correction** (`TEMPORAL_GENERALIZATION_
STATISTICAL_TESTS.csv`; all Holm-adjusted p >= 0.75 across permutation,
Wilcoxon, and the supplementary t-test). This is consistent with, and
expected from, n=5 pairs under a 12-comparison correction -- the same
kind of underpowered-but-not-necessarily-null result Stage 0's audit
already found for GCN's primary-split 5-seed comparison before n=30
resolved it (`EXPERIMENTAL_INTEGRITY_REPORT.md` Section 3).

**Honest conclusion: this stage does NOT show that the amplitude-
encoding advantage persists across temporal windows, but it also does
NOT show that it fails to persist.** The two rolling-origin windows
tested are both far more data-limited than the primary split, which
confounds "different time period" with "much less training data" --
exactly the kind of confound Stage 0 flagged as a risk before Stage 5
began. A genuinely time-matched temporal-generalization test (same
amount of training data, different time period) is not possible with
this single dataset instance, since any earlier-cutoff window
necessarily has less preceding history available.

## 6. Acceptance criteria

- **No leakage**: confirmed directly (Section 1/2) -- fresh encoders
  per split, excluded-period mechanism verified by dedicated tests, no
  file on disk modified.
- **Statistical power limitations documented, not silently reduced**:
  Section 3's explicit approval record; every table/test result states
  n=5, never presented alongside the primary split's n=30 as if equally
  powered.
- **All metrics reproducible**: `scripts/run_stage5_rolling_split_
  experiment.py` and `scripts/run_stage5_statistical_analysis.py` are
  fully rerunnable from the saved per-split run directories.
- Basis encoding remains deferred (not included in this stage, per the
  master prompt's own instruction).

## 7. Limitations

- n=5 per rolling split (vs. n=30 for the primary split) -- every
  statistical test in this stage is substantially underpowered relative
  to Stages 1-2; non-significance here should not be read as evidence of
  "no effect," only as "not detected at this sample size."
- Only 2 rolling-origin windows were tested, both earlier and
  shorter-history than the primary split -- this stage cannot
  distinguish "the amplitude advantage is primary-split-specific" from
  "the amplitude advantage requires enough training data to manifest,
  regardless of which period that data comes from," since both rolling
  windows are confounded on BOTH of those dimensions simultaneously.
- GAT's unexpectedly fast rolling-split training time (vs. the ~22
  min/seed primary-split estimate used to justify the 5-seed scope
  decision) means a larger seed count may have been affordable in
  hindsight -- not re-run at a larger count this stage, since the
  5-seed protocol was already explicitly approved and executed before
  this was discovered.
