# Stage 0: Experiment Protocol

Defines the namespace, naming scheme, and controls that Stages 1-6 (once
each is separately approved) will follow -- written now, before any new
training, so collision-safety and identifier conventions are fixed in
advance rather than improvised stage-by-stage.

## 1. Dedicated namespace

All new training from Stage 1 onward writes to
`experiments/qgnn_research_validation/`, never to `experiments/
classical_gnn/`, `experiments/qgnn_v4/`, or `experiments/
quantum_encoding/` (the three existing namespaces this stage's inventory
covers). Subdirectories per stage:

- `experiments/qgnn_research_validation/stage1_statistical_validation/`
- `experiments/qgnn_research_validation/stage2_classical_controls/`
- `experiments/qgnn_research_validation/stage3_representation_analysis/`
- `experiments/qgnn_research_validation/stage4_resource_comparison/`
- `experiments/qgnn_research_validation/stage5_temporal_generalization/`

## 2. Run-directory naming scheme

Per the master prompt's own instruction, every new run directory is
named:

```
{timestamp}_{encoder}_{encoding}_{split}_{device}_seed{seed}
```

e.g. `20261201T120000Z_gat_amplitude_primary_cpu_seed47`. The leading
timestamp (this project's existing `new_run_dir` convention) guarantees
uniqueness even if two runs would otherwise share every other
identifier (e.g. a rerun after a crash); `{encoder}_{encoding}_{split}_
{device}_seed{seed}` makes every identifier the master prompt requires
explicit and greppable without needing to open `config.yaml`.

`{split}` values: `primary` (the existing temporal split) and, once
Stage 5 is approved, a specific rolling-origin split identifier (e.g.
`rolling1`, `rolling2`, ...) -- never a bare `temporal`, which would be
ambiguous once more than one temporal split exists.

`{device}` values: `cpu` (the only practical option per Phases 13-15 and
this project's own device-matrix spot check) or, only if a future stage
explicitly re-justifies it, `gpu`.

## 3. Multiseed summary naming

```
multiseed_summary_{encoder}_{encoding}_{split}_{device}_seeds_{seed_list}.json
```

Always includes encoder, encoding, and split explicitly (Section 9's bug
in the prior `quantum_encoding` work -- a missing encoder tag briefly
caused one encoder's summary to overwrite another's -- is the direct
reason this is now a hard requirement, not a style preference; see
`EXPERIMENTAL_INTEGRITY_REPORT.md` and
`tests/test_qgnn_research_validation_namespace.py` for the regression
test enforcing it).

## 4. Seed set

`42-71` (30 seeds), per the master prompt. Seeds 42-46 are retained
read-only from their existing, checksummed run directories (Section 2
of `BASELINE_INVENTORY.md`) -- never rerun. Seeds 47-71 are new.
Multiseed aggregates are computed over the pooled 30 seeds only after
confirming (Section 4 of `EXPERIMENTAL_INTEGRITY_REPORT.md`) that the
existing seeds 42-46 runs used an identical protocol to what seeds 47-71
will use -- confirmed for every control checked in this stage (training
config, split, threshold policy, feature config, checkpoint linkage);
any future control found to differ will be reported separately, per the
master prompt's "if historical configurations differ, report them
separately" instruction, not silently pooled.

## 5. Dataset temporal coverage -- a Stage 5 feasibility constraint, flagged now

`data/benchmark/scm_v1_black_swan_seed43/splits/temporal_split.csv`
covers exactly 104 time periods (t=0-103): train t=0-72 (73 periods),
validation t=73-87 (15 periods), **test t=88-103 (16 periods) -- already
the last periods in the dataset.** There is no data beyond t=103 for a
"genuinely later" held-out test period in the sense Stage 5 describes.
Flagged now, before Stage 5 is reached, so this is a known constraint
going in, not a surprise discovered mid-stage: a rolling-origin design
for this dataset can only move the train/validation/test windows EARLIER
within the existing t=0-103 range (e.g. treating some earlier period as
a "test" window and everything after it as unseen-to-the-encoder
future, relative to that earlier origin) -- it cannot extend into real,
not-yet-generated future periods, since none exist. This does not block
Stages 1-4; it is recorded here so Stage 5's own planning (when
reached) starts from an accurate picture of what's actually possible
with this dataset, per the master prompt's own "do not invent dates or
assume additional history exists" instruction.

## 6. Controls carried into Stage 1 (summary; full detail in each
   stage's own report once executed)

- Identical frozen encoder checkpoint within each encoder's comparison
  (verified for seeds 42-46 in `BASELINE_INVENTORY.md` Section 5; the
  same `find_latest_encoder_checkpoint` mechanism will resolve seeds
  47-71 against the SAME already-existing classical_gnn checkpoints --
  no new classical-encoder training is implied by Stage 1, since those
  encoders are already frozen and reused, not retrained per seed-set).
- Identical training config (epochs=100, lr=0.001, weight_decay=0.0001,
  patience=10, class_weighting=balanced) -- verified identical across
  all 90 existing run directories' `config.yaml` (Section 4 of
  `BASELINE_INVENTORY.md`); new runs will use the same values, recorded
  explicitly in each new run's own saved `config.yaml` (never assumed
  implicitly).
- Identical threshold/split/feature configuration -- verified identical
  (same section).
- No hyperparameter tuned on test data at any point (inherited from the
  existing pipeline's own protocol, unchanged).

## 7. Files created this stage

See `BASELINE_INVENTORY.md` Section 7.
