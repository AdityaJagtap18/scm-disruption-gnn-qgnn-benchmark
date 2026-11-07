# Experiment Report -- Phase 06: GraphSAGE Historical Reproducibility

Filled per `prompts/templates/EXPERIMENT_REPORT_TEMPLATE.md`, executed per
`prompts/phases/06_GRAPHSAGE_REPRODUCIBILITY.md`.

## Experiment ID

PHASE06-GRAPHSAGE-REPRODUCIBILITY-SEEDS42-46

## Research Question

Does GraphSAGE's historical reference (both primary and severity splits)
reproduce under the determinism fix introduced in Phase 4a-v1 of this
extension, or did the historical figures depend on non-deterministic
execution?

## Hypothesis

None pre-registered with a specific direction. Phase 01 raised the
possibility that the fix might change results materially (it had already
surfaced two historical severity batches disagreeing by nearly 2x). This
phase is confirmatory with respect to one specific question -- "does
re-running under the fix reproduce metric X" -- but exploratory as to
*which* historical batch (if any) would turn out correct.

## Dataset and Split

- Dataset: `scm_v1_black_swan_seed43`.
- Primary split: `data/benchmark/scm_v1_black_swan_seed43/splits/temporal_split.csv`.
- Severity split: `data/benchmark/scm_v1_black_swan_seed43/splits/severity_split.csv`
  (same split, independently re-verified in Phase 01).
- Sample counts: primary train/val/test = 18,600/4,500/3,600 (per
  `docs/results/QGNN_V4_CLASSICAL_BASELINE.md`'s own stated row-count
  cross-check); severity = 13,200/2,400/11,100 (confirmed in Phase 01).

## Model Configuration

GraphSAGE (`HeteroGraphSAGE`), `configs/graphsage.yaml` (primary) and
`configs/graphsage_severity.yaml` (severity). Diffed byte-for-byte against
the historical runs' own saved `config.yaml`: identical in every
functionally consumed field. Two fields present in the historical config
but absent from the current schema (`severity_train_max`,
`scenario_test_event_types`) were confirmed dead -- not referenced anywhere
in `src/scm_dataset/modeling/config.py` or `pipeline.py` -- by grep, not
assumption.

## Random Seeds

42, 43, 44, 45, 46 for both splits -- the same seeds used historically.
`train.py::set_seed` now calls `torch.use_deterministic_algorithms(True)`
and sets `CUBLAS_WORKSPACE_CONFIG` (the Phase 4a-v1 fix). Current
environment: `torch==2.14.0+cu130`, CUDA available, though no tensor in this
pipeline is ever moved off CPU (confirmed in the extension plan's own
determinism-bug writeup).

## Implementation Details

- Files modified: `docs/phases/GAT_GCN_EXTENSION_PLAN.md` (Phase 06 section
  appended), `docs/results/PHASE_01_SEVERITY_OOD_EXPERIMENT_REPORT.md` and
  `docs/results/PHASE_01_SIGNOFF.md` (addendum noting resolution),
  `prompts/RESEARCH_EXECUTION_STATUS.md`.
- Files created: this report, `docs/results/PHASE_06_TEST_REPORT.md`,
  `docs/results/PHASE_06_SIGNOFF.md`.
- No production code changed. No new scripts needed -- the existing
  `scripts/run_graphsage_experiment.py` with the existing configs was
  sufficient.

## Evaluation Methodology

- Commands executed:
  ```
  python scripts/run_graphsage_experiment.py --config configs/graphsage.yaml --all-seeds
  python scripts/run_graphsage_experiment.py --config configs/graphsage_severity.yaml --all-seeds
  ```
- Comparison target: `docs/results/QGNN_V4_CLASSICAL_BASELINE.md`'s stated
  primary (0.8070 +/- 0.0655 PR-AUC, 0.9871 +/- 0.0083 ROC-AUC) and severity
  (0.4487 +/- 0.0131 PR-AUC, 0.7275 +/- 0.0156 ROC-AUC) references, traced
  to exact source run directories before comparing (see below), not taken
  on faith from the doc's prose.

## Results

### Primary split -- new run vs. historical reference

| Seed | New PR-AUC | Historical PR-AUC | Diff | `model.pt` md5 match |
|---:|---:|---:|---:|---|
| 42 | 0.787373 | 0.787373 | 0.00e+00 | Yes |
| 43 | 0.688839 | 0.688839 | 0.00e+00 | Yes |
| 44 | 0.874472 | 0.874472 | 0.00e+00 | Yes |
| 45 | 0.849117 | 0.849117 | 0.00e+00 | Yes |
| 46 | 0.835356 | 0.835356 | 0.00e+00 | Yes |

Mean +/- std: new = 0.8070 +/- 0.0655 = historical exactly.
ROC-AUC: new = 0.9871 +/- 0.0083 = historical exactly.

### Severity split -- new run vs. historical reference

| Seed | New PR-AUC | Historical PR-AUC | Diff | `model.pt` md5 match |
|---:|---:|---:|---:|---|
| 42 | 0.443028 | 0.443028 | 0.00e+00 | Yes |
| 43 | 0.455954 | 0.455954 | 0.00e+00 | Yes |
| 44 | 0.437809 | 0.437809 | 0.00e+00 | Yes |
| 45 | 0.435833 | 0.435833 | 0.00e+00 | Yes |
| 46 | 0.470778 | 0.470778 | 0.00e+00 | Yes |

Mean +/- std: new = 0.4487 +/- 0.0131 = historical exactly.
ROC-AUC: new = 0.7275 +/- 0.0156 = historical exactly.

Historical source run directories (the exact ones these numbers were
diffed against, located by matching per-seed PR-AUC before comparing, not
assumed from the doc's prose):

- Primary: `experiments/classical_gnn/20260905T0414*-0420*_hetero_graphsage_seed{42..46}`
- Severity: `experiments/classical_gnn/20260905T0435*_hetero_graphsage_severity_seed{42..46}`

New run directories:

- Primary: `experiments/classical_gnn/202611*_hetero_graphsage_seed{42..46}`
- Severity: `experiments/classical_gnn/202611*_hetero_graphsage_severity_seed{42..46}`

### The 0.8478 severity batch (Phase 01's "discard" batch) -- confirmed artifact

`experiments/classical_gnn/20260928T1554*_hetero_graphsage_severity_seed42`
(PR-AUC 0.8593 for seed 42) does not match the confirmed-reproducible
0.443028 value for the same seed/config/dataset. This is now confirmed,
not merely suspected, to be a non-determinism artifact from before the
fix. It should not be cited in any future report.

## Statistical Analysis

N/A -- this phase is a reproducibility check (does a rerun match a
reference exactly), not a comparison requiring significance testing.

## Validation Checks

| Check | Result |
|---|---|
| All five seeds genuinely distinct | PASS -- `--all-seeds` reads `experiment.seeds: [42,43,44,45,46]` from config; per-seed results differ as expected (not duplicated) |
| Config consistency vs. historical | PASS -- byte-diffed; only comments/formatting and two confirmed-dead fields differ |
| Split consistency vs. historical | PASS -- same `dataset_id`, same split files on disk, unchanged since generation |
| Reproducibility (bit-identical) | PASS -- `model.pt` md5 checksum identical for all 10 seed/split combinations; PR-AUC/ROC-AUC exact match to 6 decimal places |
| Metric calculation cross-check | Reused Phase 01's independent sklearn cross-check methodology; not re-run here since the values are bit-identical to Phase 00/01-verified computations |
| Preprocessing/architecture unchanged | PASS -- confirmed via config diff; no source-code changes to `graphsage.py` since these historical runs (git history shows `graphsage.py`'s last substantive change was the `**_ignored` kwarg fix for the registry, unrelated to forward-pass logic) |

## Limitations

- This confirms reproducibility of the *specific* historical runs cited in
  `QGNN_V4_CLASSICAL_BASELINE.md`. It does not re-validate every other
  historical GraphSAGE figure scattered across other `docs/results/*.md`
  files (e.g. `QGNN_V2_DEPTH_BENCHMARK.md`'s different "GraphSAGE-Hybrid-
  Control" figures) -- those are a different experiment lineage and out of
  this phase's scope.
- The current environment happens to produce bit-identical results to the
  `torch+cpu`-era historical runs despite running on a `+cu130` build --
  this confirms the determinism fix generalizes across that specific build
  difference, but was not tested on a different GPU or a genuinely
  GPU-executed (non-CPU-pinned) training run, since this pipeline never
  moves tensors off CPU regardless of the installed build.

## Conclusion

Both the primary-split (0.807 +/- 0.066 PR-AUC) and severity-split (0.449
+/- 0.013 PR-AUC) GraphSAGE references reproduce bit-identically under the
determinism fix, across all 5 standard seeds, for both splits. The
determinism fix works as intended. The three-way GraphSAGE/GAT/GCN
comparison can now proceed on confirmed footing for both splits. The
0.8478-PR-AUC severity batch flagged in Phase 01 is confirmed (not merely
suspected) to be a non-determinism artifact and must not be cited again.

## Artifact References

- `docs/results/QGNN_V4_CLASSICAL_BASELINE.md` (reference source)
- `experiments/classical_gnn/20260905T0414*-0420*_hetero_graphsage_seed{42..46}/{metrics,model.pt}`
- `experiments/classical_gnn/20260905T0435*_hetero_graphsage_severity_seed{42..46}/{metrics,model.pt}`
- `experiments/classical_gnn/202611*_hetero_graphsage_seed{42..46}/{metrics,model.pt}` (this phase's new runs)
- `experiments/classical_gnn/202611*_hetero_graphsage_severity_seed{42..46}/{metrics,model.pt}` (this phase's new runs)
- `experiments/classical_gnn/multiseed_summary_seeds_42-43-44-45-46.json`
- `experiments/classical_gnn/multiseed_summary_severity_seeds_42-43-44-45-46.json`
