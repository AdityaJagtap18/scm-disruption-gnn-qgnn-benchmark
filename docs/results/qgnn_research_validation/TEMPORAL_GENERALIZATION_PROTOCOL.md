# Stage 5: Temporal Generalization Protocol

Defines the rolling-origin methodology before results are reported (see
`TEMPORAL_GENERALIZATION_REPORT.md` for findings).

## Why rolling-origin, not true held-out future data

This dataset has exactly 104 time periods (t=0-103); the existing
primary split's test window already uses the last 16 (t=88-103) -- no
data exists beyond t=103. A genuinely later evaluation period, in the
literal sense, cannot be constructed without inventing data the master
prompt explicitly forbids ("do not invent dates or assume additional
history exists"). Rolling-origin evaluation (moving the train/
validation/test origin EARLIER within the existing range) is the
standard alternative for exactly this situation: each rolling split's
test window is still genuinely unseen relative to THAT split's own
training cutoff, even though it is not later than the dataset's overall
coverage.

## Split construction mechanism

Reuses `src/scm_dataset/benchmark/splits.py::temporal_split(horizon_
periods, train_frac, val_frac)` completely unchanged -- the SAME
function and the SAME `train_frac=0.7, val_frac=0.15` the primary split
already uses, called with a smaller `horizon_periods` to produce an
earlier-cutoff split. Periods at or beyond that smaller horizon are
labeled `"excluded"` in an in-memory copy of the benchmark's split
assignment (never written to any file; the dataset's own saved
`temporal_split.csv` is never read for this purpose and is confirmed
byte-identical before and after, `tests/test_stage5_rolling_split.py::
test_primary_split_file_on_disk_is_never_modified`). Every existing
training/evaluation function (`train.py`/`evaluate.py`) filters by exact
string equality against `"train"`/`"validation"`/`"test"`, so
`"excluded"` periods are silently never selected -- confirmed directly,
not assumed, and covered by a dedicated regression test.

## Leakage prevention, Section 8.2

For each rolling split, a FRESH encoder (GraphSAGE/GAT/GCN) is trained
from scratch using ONLY that split's own training period -- the
existing primary-split checkpoints are never reused, since they were
trained with data through t=72, later than both rolling splits' test
windows. Every head (matched_classical, angle_quantum, amplitude_
quantum) is trained on embeddings extracted from that SAME freshly-
trained encoder, in the same process, never reloaded from an old
checkpoint.

## Seed count: 5, not 30 -- an explicit, approved scope decision

See `TEMPORAL_GENERALIZATION_REPORT.md` Section 3 for the full
justification (GAT's prohibitive estimated compute cost at 30 seeds,
resolved by explicit user choice before training began).

## Deliverables

- `TEMPORAL_SPLIT_MANIFEST.json` -- exact period boundaries, test
  positive rates, and run-directory listing for both rolling splits.
- `TEMPORAL_GENERALIZATION_RESULTS.csv` -- PR-AUC by (encoder, arm,
  split), including the primary split's own matching 5-seed figures for
  a fair side-by-side comparison.
- `TEMPORAL_GENERALIZATION_STATISTICAL_TESTS.csv` -- the full test
  battery (permutation, Wilcoxon, t-test, effect size), Holm-corrected
  over its own family of 12.
- `TEMPORAL_GENERALIZATION_REPORT.md` -- findings and interpretation.
