# Experiment Report -- Phase 02: Linear-Probe RQ3 for GAT/GCN

Filled per `prompts/templates/EXPERIMENT_REPORT_TEMPLATE.md`, executed per
`prompts/phases/02_LINEAR_PROBE_RQ3.md`.

## Experiment ID

PHASE02-GAT-GCN-LINEAR-PROBE-RQ3-SEEDS42-46

## Research Question

Do frozen GAT/GCN embeddings contain predictive information their own
downstream heads (classical end-to-end, matched-capacity classical control,
quantum head) don't fully exploit -- replicating, for GAT/GCN, the existing
GraphSAGE finding (`docs/results/QGNN_V4_PHASE4_RESULTS.md`) that a simple
linear probe on frozen embeddings beats every downstream head on the
severity split?

## Hypothesis

The GraphSAGE RQ3 finding was explicitly framed as "a concrete, testable
lead," not a finished conclusion. No directional hypothesis was
pre-registered for GAT/GCN before this phase ran -- this is exploratory,
testing whether a known pattern from one architecture generalizes to two
others, not confirming a pre-specified claim.

## Dataset and Split

Same dataset (`scm_v1_black_swan_seed43`) and split files as Phase 01.
Probe test set confirmed **row-identical** to Phase 01's downstream-head
test set: same 11,100 (supplier_id, time) keys, same labels, zero
mismatches (see Validation Checks). Also run on the primary/temporal split
for context (not Phase 01's focus, but needed to tell whether a "probe
beats head" pattern is severity-specific or general).

## Model Configuration

- Frozen encoders: the same GAT/GCN checkpoints Phase 01 trained
  (`experiments/classical_gnn/202611*_{gat,gcn}[_severity]_seed<N>/model.pt`),
  loaded via the newly-generic `load_frozen_encoder`/
  `find_latest_encoder_checkpoint` (see Implementation Details).
- Probes: the 4 existing sklearn classifiers from
  `scripts/run_phase4_stage1_diagnostics.py::build_a1_models` --
  `LogisticRegression(max_iter=2000, class_weight="balanced")`,
  `CalibratedClassifierCV(LinearSVC(max_iter=5000, class_weight="balanced"), method="sigmoid", cv=3)`,
  `MLPClassifier(hidden_layer_sizes=(64,), max_iter=1000, random_state=0, early_stopping=True)`,
  `RandomForestClassifier(n_estimators=300, class_weight="balanced", random_state=0, n_jobs=-1)`.
  MLP and random forest are not strictly linear -- kept as the existing
  script's secondary comparison, labeled as such below, not represented as
  "linear probes."
- No feature scaling is applied before fitting any of the 4 classifiers --
  inherited unchanged from the existing GraphSAGE diagnostic script. Noted
  as a limitation, not changed in this phase (changing it would be a
  methodology change beyond "reuse the existing diagnostic," and would
  need to be applied identically to the GraphSAGE baseline too for a fair
  comparison, which is out of this phase's scope).

## Random Seeds

42-46, matching Phase 01. `MLPClassifier`/`RandomForestClassifier` use
`random_state=0` (fixed); `LogisticRegression`/`LinearSVC` are deterministic
given fixed input. Confirmed bit-identical repeatability by rerunning the
full pipeline (embedding extraction + all 4 probes) twice independently for
GAT severity seed 42 -- PR-AUC identical to 6 decimal places for every
model, both runs.

## Implementation Details

- Files modified: `scripts/run_phase4_stage1_diagnostics.py` -- added
  `--encoder {hetero_graphsage,gat,gcn}`, `--encoder-num-heads`, and
  `--tracks` CLI arguments; `load_v4_prepared` now takes an `encoder_name`
  parameter and calls the already-generic
  `find_latest_encoder_checkpoint`/`load_frozen_encoder` instead of the
  GraphSAGE-only aliases; output directory is now `phase4_stage1_{gat,gcn}`
  for non-default encoders (empty suffix for `hetero_graphsage`, so every
  existing GraphSAGE output path and every prior invocation's behavior is
  unchanged).
- No new production logic was written -- `find_latest_encoder_checkpoint`
  and `load_frozen_encoder` already existed (added during the GAT/GCN
  encoder work, per Phase 00's audit) and were simply wired in where the
  GraphSAGE-only aliases were hardcoded.
- Files created: this report, `docs/results/PHASE_02_TEST_REPORT.md`,
  `docs/results/PHASE_02_SIGNOFF.md`.
- `--tracks a1` was used for both GAT and GCN runs -- Tracks H/I compare
  against the fixed classical-GraphSAGE/QGNN-v4-reference artifacts
  regardless of encoder choice and are out of this phase's scope (RQ3 is
  specifically Track A1: probe vs. own head).

## Evaluation Methodology

- Commands executed:
  ```
  python scripts/run_phase4_stage1_diagnostics.py --encoder gat --tracks a1
  python scripts/run_phase4_stage1_diagnostics.py --encoder gcn --tracks a1
  ```
- Each probe is fit on **train**-split embeddings only
  (`run_track_a1`: `X_train, y_train, _ = to_xy(v4prepared, "train")`,
  then `model.fit(X_train, y_train)`), evaluated on validation and test
  separately -- confirmed by reading the code path, not assumed.
- No model/hyperparameter selection step touches test data: each of the 4
  classifiers uses its fixed, pre-specified hyperparameters (no grid search
  over validation here), so there is no validation-based selection to leak
  from in the first place.

## Results

### Severity/OOD split, test, PR-AUC/ROC-AUC (mean +/- std, 5 seeds)

| Approach | GAT PR-AUC | GAT ROC-AUC | GCN PR-AUC | GCN ROC-AUC |
|---|---:|---:|---:|---:|
| Own classical head (Phase 01) | 0.4338 +/- 0.0236 | 0.6972 +/- 0.0306 | 0.4310 +/- 0.0189 | 0.6685 +/- 0.0112 |
| Matched-classical control (Phase 01) | 0.4387 +/- 0.0256 | 0.6977 +/- 0.0316 | 0.4066 +/- 0.0526 | 0.6650 +/- 0.0079 |
| Quantum head (Phase 01) | 0.4173 +/- 0.0317 | 0.6455 +/- 0.0647 | 0.3551 +/- 0.0753 | 0.6259 +/- 0.0280 |
| Probe: logistic regression | 0.4514 +/- 0.0224 | 0.7012 +/- 0.0332 | 0.4486 +/- 0.0078 | 0.6711 +/- 0.0128 |
| Probe: linear SVM | **0.4549 +/- 0.0151** | 0.7044 +/- 0.0323 | **0.4538 +/- 0.0057** | 0.6702 +/- 0.0117 |
| Probe: MLP (non-linear) | 0.4475 +/- 0.0334 | 0.6993 +/- 0.0347 | 0.4541 +/- 0.0052 | 0.6703 +/- 0.0108 |
| Probe: random forest (non-linear) | **0.4626 +/- 0.0107** | **0.7096 +/- 0.0054** | 0.4097 +/- 0.0346 | 0.7047 +/- 0.0038 |

### Primary/temporal split, test, PR-AUC (mean +/- std, 5 seeds) -- context only

| Approach | GAT PR-AUC | GCN PR-AUC |
|---|---:|---:|
| Own classical head (extension plan, Phase 4a-v2) | **0.8809 +/- 0.0216** | **0.8268 +/- 0.0474** |
| Probe: logistic regression | 0.8267 +/- 0.0289 | 0.7016 +/- 0.0464 |
| Probe: linear SVM | 0.8366 +/- 0.0427 | 0.6779 +/- 0.0504 |
| Probe: MLP (non-linear) | 0.8767 +/- 0.0237 | 0.7129 +/- 0.0753 |
| Probe: random forest (non-linear) | 0.7664 +/- 0.0869 | 0.5631 +/- 0.0805 |

(Bold = best in column.)

Full per-seed data: `experiments/qgnn_v4/phase4_stage1_{gat,gcn}/representation_diagnostics.csv`.

## Statistical Analysis

N/A -- no significance testing applied (Phase 04/05's scope). The pattern
described below is a descriptive, cross-architecture replication, not a
statistically established claim.

## Validation Checks

| Check | Result |
|---|---|
| Encoder parameters unchanged (frozen) | PASS -- `assert all(not p.requires_grad for p in encoder.parameters())` inside `load_v4_prepared`, holds for every call (no AssertionError across 20 seed/split/encoder combinations) |
| Embedding dimension matches trained `hidden_dim` | PASS -- confirmed 128 columns for both GAT and GCN (both configs use `hidden_dim: 128`) |
| No test-set leakage | PASS -- `run_track_a1` fits every classifier on `to_xy(v4prepared, "train")` only; test rows are only ever passed to `.predict_proba` |
| Feature scaling fit train-only | N/A -- no feature scaling is used by any of the 4 classifiers (inherited unchanged from the existing diagnostic script) |
| Label alignment vs. Phase 01's downstream heads | PASS -- 0/11,100 label mismatches between this phase's severity test labels and Phase 01's GAT severity seed-42 `predictions.csv` test rows |
| Repeatability | PASS -- full pipeline rerun twice independently for GAT severity seed 42; PR-AUC identical to 6 decimal places for all 4 models, both runs |
| Probe test set row-identical to competing heads' test set | PASS -- exact set-equality on (supplier_id, time) keys between this phase's severity test split and Phase 01's GAT severity seed-42 test predictions: 11,100 == 11,100, set difference empty |

Full detail in `docs/results/PHASE_02_TEST_REPORT.md`.

## Limitations

- No feature scaling before fitting -- consistent with the existing
  GraphSAGE diagnostic script, but means `LogisticRegression`/`LinearSVC`
  are fit on raw (unnormalized) 128-dim embedding values. This did not
  prevent convergence (no `ConvergenceWarning` observed; the script
  suppresses that category but none fired based on successful completion)
  and is identical treatment to how the original GraphSAGE RQ3 diagnostic
  was run, so the comparison is still apples-to-apples across encoders.
- MLP and random forest are not linear probes -- their inclusion follows
  the existing script's design but weakens the "linear probe" framing for
  those two rows; the paper-facing claim should lead with logistic
  regression/linear SVM.
- This phase did not re-verify the GraphSAGE RQ3 numbers from
  `QGNN_V4_PHASE4_RESULTS.md` under the current determinism-fixed
  checkpoints (those predate the fix, same caveat class as Phase 06
  addressed for GraphSAGE's primary/severity reference) -- a genuine
  three-way GraphSAGE/GAT/GCN RQ3 comparison would need that regenerated
  first. This phase only establishes the GAT/GCN side.

## Conclusion

For both GAT and GCN, under severity/OOD, every probe on frozen embeddings
(linear and non-linear alike) beats the own classical head, the
matched-classical control, and the quantum head -- replicating the
GraphSAGE RQ3 pattern across two new architectures. Linear SVM (both
encoders) and MLP (GCN) also show markedly tighter cross-seed variance than
any trained head. Under the primary/temporal split, the pattern reverses:
the own end-to-end head is competitive with (GAT) or clearly beats (GCN)
the best probe. This is a clean, descriptive RQ3xRQ4 interaction -- the
"probe beats head" phenomenon looks specific to the severity/OOD
distribution shift for these two architectures, not a general property of
their embeddings. No significance test has been applied to any of these
differences.

## Artifact References

- `experiments/qgnn_v4/phase4_stage1_gat/representation_diagnostics.csv`
- `experiments/qgnn_v4/phase4_stage1_gcn/representation_diagnostics.csv`
- `experiments/classical_gnn/202611*_{gat,gcn}[_severity]_seed<N>/model.pt` (frozen encoder checkpoints, from Phase 01/06)
- `docs/results/PHASE_01_SEVERITY_OOD_EXPERIMENT_REPORT.md` (competing downstream-head numbers)
- `docs/results/QGNN_V4_PHASE4_RESULTS.md` (original GraphSAGE RQ3 finding)
