# Experiment Report -- Phase 01: GAT/GCN Severity and OOD Evaluation

Filled per `prompts/templates/EXPERIMENT_REPORT_TEMPLATE.md`, executed per
`prompts/phases/01_SEVERITY_OOD_EVALUATION.md`.

> **Addendum (Phase 06, 2026-11-07):** the "context only" GraphSAGE severity
> comparison below has since been resolved. Phase 06 confirmed, by
> bit-identical reproduction, that the `20260905T0435*` batch (PR-AUC
> 0.4487 +/- 0.0131) is the correct historical reference, and that the
> `20260928T1554*` batch (PR-AUC 0.8478) is a confirmed non-determinism
> artifact, not a competing valid result. See
> `docs/results/PHASE_06_GRAPHSAGE_REPRODUCIBILITY_EXPERIMENT_REPORT.md`.
> The rest of this report is left as originally written.

## Experiment ID

PHASE01-GAT-GCN-SEVERITY-SEEDS42-46

## Research Question

Do GAT and GCN hold up under severity/out-of-distribution evaluation, and
how do their classical heads compare to matched-capacity classical and
quantum heads on the same frozen embeddings, under a genuine distribution
shift rather than the primary/temporal split?

## Hypothesis

None pre-registered before this phase began (Phase 00's audit identified
this as the highest-priority open gap, not a specific directional
hypothesis). All comparisons in this report are exploratory, not
confirmatory -- no significance test has been applied yet (that is Phase
04's job); read every "higher/lower" statement below as descriptive, not as
an established claim.

## Dataset and Split

- Dataset: `scm_v1_black_swan_seed43` (`data/benchmark/scm_v1_black_swan_seed43`).
- Split file: `data/benchmark/scm_v1_black_swan_seed43/splits/severity_split.csv`,
  constructed by `src/scm_dataset/benchmark/splits.py::severity_split`
  (train on severity 1-3, test on severity 4-5; baseline periods with no
  active event go to train).
- Split type: severity/OOD.
- Independently re-verified in this phase (not taken on faith from
  `docs/results/QGNN_V4_PHASE2B_EXTENDED_METRICS.md`'s prior claim): see
  "Validation Checks" below and `tests/test_severity_split_verification.py`.
- Test-split sample counts (identical across GAT/GCN runs, since both use
  the same dataset/split): n=11,100 (supplier x prediction_time examples),
  817 positive, 10,283 negative, positive_rate=0.0736. Train: n=13,200,
  positive_rate=0.0145. Validation: n=2,400, positive_rate=0.0333.
- Class balance confirmed identical between GAT's and GCN's own training
  runs' printed class-balance logs and the historical GraphSAGE severity
  run's `metrics.json` -- same dataset, same split, confirmed apples-to-apples
  at the data level.

## Model Configuration

Four configurations, each run for 5 seeds (42-46):

1. GAT, own classical head, end-to-end (`configs/gat_severity.yaml`).
2. GCN, own classical head, end-to-end (`configs/gcn_severity.yaml`).
3. GAT frozen embedding -> matched-capacity classical control + Hybrid
   quantum head (`configs/qgnn_v4_severity.yaml --encoder gat`).
4. GCN frozen embedding -> matched-capacity classical control + Hybrid
   quantum head (`configs/qgnn_v4_severity.yaml --encoder gcn`).

No hyperparameters were changed from what `configs/{gat,gcn}_severity.yaml`
and `configs/qgnn_v4_severity.yaml` already specified. Quantum circuit:
6 qubits, 2 variational layers, `strongly_entangling` ansatz,
`default.qubit` backend -- identical to every prior QGNN-v4 phase.

## Random Seeds

Seeds 42, 43, 44, 45, 46 for every configuration (the repo's standard
5-seed protocol). `train.py::set_seed` seeds `random`/`numpy`/`torch` and
calls `torch.use_deterministic_algorithms(True)` plus sets
`CUBLAS_WORKSPACE_CONFIG` (the determinism fix from Phase 4a-v1). Confirmed
bit-identical reproduction by rerunning GAT severity seed 42 independently
(see "Validation Checks").

## Implementation Details

- Files modified: none. `configs/gat_severity.yaml`, `configs/gcn_severity.yaml`,
  `configs/qgnn_v4_severity.yaml`, and the four run commands already existed
  from the prior phase (Phase 3/4a) and needed no changes.
- Files created: `tests/test_severity_split_verification.py` (3 new tests).
- Functions reused: `src/scm_dataset/benchmark/splits.py::severity_split`,
  `scripts/_analysis_common.py::load_period_severity`,
  `src/scm_dataset/modeling/metrics.py::compute_classification_metrics`,
  `src/scm_dataset/modeling/calibration.py::compute_calibration`,
  `scripts/run_graphsage_experiment.py` and `scripts/run_qgnn_v4_experiment.py`
  end to end (no modification needed).
- No new production code was written -- only the independent verification
  test.

## Evaluation Methodology

- Metrics: PR-AUC, ROC-AUC, F1, precision, recall, balanced accuracy, Brier
  score, Expected Calibration Error (ECE), onset-breakdown recall/PR-AUC/
  ROC-AUC split by fresh-onset vs. already-ongoing disruption.
- Commands executed (in this order):
  ```
  python scripts/run_graphsage_experiment.py --config configs/gat_severity.yaml --all-seeds
  python scripts/run_graphsage_experiment.py --config configs/gcn_severity.yaml --all-seeds
  python scripts/run_qgnn_v4_experiment.py --config configs/qgnn_v4_severity.yaml --encoder gat --tag gat_severity --seeds 42,43,44,45,46
  python scripts/run_qgnn_v4_experiment.py --config configs/qgnn_v4_severity.yaml --encoder gcn --tag gcn_severity --seeds 42,43,44,45,46
  ```
- Threshold selection: `metrics.py::select_threshold` is called only with
  `validation`-split arrays inside `evaluate.py::evaluate_experiment`
  (confirmed by reading the call site, line 284 of
  `src/scm_dataset/modeling/evaluate.py`); for these configs
  `threshold.policy: fixed, value: 0.5`, so no data-dependent threshold
  selection even occurs.
- Test data was touched only inside the final `_finalize_evaluation` call,
  after the threshold was already fixed from validation/config -- confirmed
  by reading the code path, not assumed.

## Results

### Own classical head, end-to-end (5 seeds, mean +/- std)

| Metric | GAT | GCN |
|---|---:|---:|
| PR-AUC | 0.4338 +/- 0.0236 | 0.4310 +/- 0.0189 |
| ROC-AUC | 0.6972 +/- 0.0306 | 0.6685 +/- 0.0112 |
| F1 | 0.4120 +/- 0.0719 | 0.4073 +/- 0.0356 |
| Precision | 0.4053 +/- 0.1227 | 0.3835 +/- 0.0649 |
| Recall | 0.4416 +/- 0.0020 | 0.4406 +/- 0.0000 |
| Balanced accuracy | 0.6899 +/- 0.0166 | 0.6910 +/- 0.0072 |
| Brier score | 0.0919 +/- 0.0295 | 0.0885 +/- 0.0119 |
| ECE | 0.0957 +/- 0.0307 | 0.0926 +/- 0.0119 |
| Recall, fresh onset | 0.0048 +/- 0.0095 | 0.0000 +/- 0.0000 |
| Recall, already ongoing | 0.4917 +/- 0.0011 | 0.4911 +/- 0.0000 |
| PR-AUC, fresh onset | 0.0069 +/- 0.0006 | 0.0055 +/- 0.0004 |
| PR-AUC, already ongoing | 0.4686 +/- 0.0273 | 0.4687 +/- 0.0219 |

Artifacts: `experiments/classical_gnn/multiseed_summary_{gat,gcn}_severity_seeds_42-43-44-45-46.json`,
per-seed run dirs `experiments/classical_gnn/202611*_{gat,gcn}_severity_seed<N>/`.

### QGNN-v4 pipeline: matched-capacity classical control vs. quantum head (5 seeds, mean +/- std)

| Metric | GAT classical-control | GAT quantum | GCN classical-control | GCN quantum |
|---|---:|---:|---:|---:|
| PR-AUC | 0.4387 +/- 0.0256 | 0.4173 +/- 0.0317 | 0.4066 +/- 0.0526 | 0.3551 +/- 0.0753 |
| ROC-AUC | 0.6977 +/- 0.0316 | 0.6455 +/- 0.0647 | 0.6650 +/- 0.0079 | 0.6259 +/- 0.0280 |
| F1 | 0.3840 +/- 0.1819 | 0.4025 +/- 0.1374 | 0.3780 +/- 0.0766 | 0.2288 +/- 0.1680 |
| Precision | 0.6033 +/- 0.2165 | 0.4465 +/- 0.2011 | 0.4873 +/- 0.2302 | 0.1974 +/- 0.1768 |
| Recall | 0.3581 +/- 0.1650 | 0.5354 +/- 0.2343 | 0.3865 +/- 0.1082 | 0.4698 +/- 0.3173 |
| Brier score | 0.0925 +/- 0.0180 | 0.1858 +/- 0.0748 | 0.1253 +/- 0.0376 | 0.1794 +/- 0.0707 |
| ECE | 0.1567 +/- 0.0436 | 0.3422 +/- 0.0927 | 0.2318 +/- 0.0819 | 0.3081 +/- 0.1373 |

Artifacts: `experiments/qgnn_v4/multiseed_summary_{gat,gcn}_severity_{gat,gcn}_severity_seeds_42-43-44-45-46.json`
(PR-AUC only; all other metrics aggregated in this report from each run's
own `experiments/qgnn_v4/202611*_{gat,gcn}_severity_{gat,gcn}_{matched_classical,quantum}_seed<N>/metrics.json`
and `calibration.json`).

Descriptively: both quantum heads show worse calibration (higher Brier,
higher ECE) than their matched classical controls, and both have
substantially higher variance across seeds. Whether any of these
differences are statistically significant is explicitly out of scope for
this phase (Phase 04/05).

### Context only -- historical GraphSAGE severity runs (NOT part of this phase's validated output)

Two independent on-disk historical batches of GraphSAGE's own classical
head on this exact dataset/split disagree by nearly 2x in PR-AUC:

| Batch | PR-AUC (5 seeds) | ROC-AUC (5 seeds) |
|---|---:|---:|
| `20260905T0435*` (internally bit-identical across 2 separate same-day reruns checked) | 0.4487 +/- 0.0131 | 0.7275 +/- 0.0156 |
| `20260928T1554*` | 0.8478 (seed 42 only checked in detail: 0.8593) | not aggregated -- discard |

This matches the exact non-determinism bug already documented in this
extension's Phase 4a-v1 section for the *primary* split (pre-`torch.use_deterministic_algorithms`
runs landing anywhere in a wide range depending on which CUDA kernel path
got used). **The `20260928T1554*` batch must not be used for any
comparison.** The `20260905T0435*` batch is informative context -- it lands
close to this phase's GAT (0.4338/0.6972) and GCN (0.4310/0.6685) numbers --
but it predates the determinism fix and is not validated under it. Treat
any GraphSAGE-vs-GAT-vs-GCN severity comparison as unconfirmed until Phase
06 regenerates a GraphSAGE severity reference under the fix.

## Statistical Analysis

N/A for this phase -- no significance testing, multiple-comparisons
correction, or effect-size/CI estimation was performed. That is Phase
04/05's explicit scope. The descriptive differences reported above should
not be read as established claims.

## Validation Checks

| Check | Result |
|---|---|
| Sample counts correct | PASS -- train/val/test counts (13,200/2,400/11,100) match the printed class-balance logs for every seed and both encoders |
| Split assignment correct, no leakage | PASS -- zero time-period overlap between train/validation/test confirmed programmatically for GAT seed 42's `predictions.csv` |
| Severity split independently re-verified (not a disguised temporal split) | PASS -- `tests/test_severity_split_verification.py`, 3/3 tests, zero mismatches against a from-scratch reconstruction from `events.csv` |
| Metric values cross-checked independently | PASS -- PR-AUC/ROC-AUC/Brier recomputed directly from `predictions.csv` with `sklearn.metrics` for 4 runs (GAT own-head, GCN own-head, GAT matched-classical, GAT quantum), all seed 42; exact match (diff < 1e-6) in all cases |
| Threshold selection never touches test data | PASS -- confirmed by reading `evaluate.py::evaluate_experiment`'s call site; validation-only, and these configs use a fixed threshold regardless |
| Reproducibility under fixed seeds | PASS -- GAT severity seed 42 rerun independently: bit-identical `model.pt` (matching md5), bit-identical `training_history.csv`, bit-identical test `metrics.json` |
| Test data not used during training or selection | PASS -- confirmed via code-path reading; test rows enter `evaluate.py::_finalize_evaluation` only after the threshold is already fixed |

Full detail in `docs/results/PHASE_01_TEST_REPORT.md`.

## Limitations

- Single dataset (`scm_v1_black_swan_seed43`), single severity threshold
  (train severity 1-3 / test severity 4-5) -- results do not generalize to
  other datasets or severity cutoffs without re-running.
- No significance testing applied -- "GAT edges out GCN on ROC-AUC" or
  similar statements in this report are descriptive only.
- The historical GraphSAGE comparison is informal and explicitly
  unconfirmed (see above) -- this phase does not establish an RQ1/RQ4
  claim about GraphSAGE vs. GAT/GCN under severity/OOD.
- Fresh-onset recall near zero for both encoders is a striking result but
  is based on a small subsample (n=84 fresh-onset test examples per the
  onset breakdown) -- worth flagging, not yet worth treating as a precise
  estimate.

## Conclusion

GAT and GCN both run successfully under the severity/OOD split with the
existing infrastructure, with no code changes needed beyond adding one new
verification test. Both drop to roughly half their primary-split PR-AUC
under this genuine distribution shift, land within noise of each other, and
both show markedly worse fresh-onset detection than already-ongoing
detection. A legitimate GraphSAGE comparison point remains blocked on Phase
06. No classical-vs-quantum claim is supported yet without Phase 04/05.

## Artifact References

- `data/benchmark/scm_v1_black_swan_seed43/splits/severity_split.csv`,
  `events/events.csv`
- `experiments/classical_gnn/202611*_{gat,gcn}_severity_seed<N>/{metrics,calibration,run_metadata}.json`,
  `predictions.csv`
- `experiments/classical_gnn/multiseed_summary_{gat,gcn}_severity_seeds_42-43-44-45-46.json`
- `experiments/qgnn_v4/202611*_{gat,gcn}_severity_{gat,gcn}_{matched_classical,quantum}_seed<N>/{metrics,calibration}.json`
- `experiments/qgnn_v4/multiseed_summary_{gat,gcn}_severity_{gat,gcn}_severity_seeds_42-43-44-45-46.json`
- `experiments/classical_gnn/20260905T0435*_hetero_graphsage_severity_seed*/metrics.json` (context only)
- `experiments/classical_gnn/20260928T1554*_hetero_graphsage_severity_seed*/metrics.json` (discard -- non-deterministic artifact)
- `tests/test_severity_split_verification.py`
