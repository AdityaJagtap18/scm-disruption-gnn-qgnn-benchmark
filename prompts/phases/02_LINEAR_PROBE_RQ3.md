# Phase 02 — Linear-Probe RQ3 for GAT/GCN

**Depends on:** Phase 01 COMPLETE (needs GAT/GCN checkpoints trained there;
severity-split checkpoints specifically, since RQ3 was originally raised on
the severity/OOD split per the audit §6).
**Blocks:** Phase 07.
**Protocol:** follow `prompts/EXECUTION_PROTOCOL.md` exactly.

## Purpose

Determine whether predictive information is better captured by frozen GAT
and GCN embeddings than by their downstream prediction heads — replicating,
for GAT/GCN, the existing GraphSAGE finding in
`docs/results/QGNN_V4_PHASE4_RESULTS.md:39-80`: on the severity split,
logistic regression / linear SVM on frozen embeddings (PR-AUC 0.465-0.469)
beat both the trained GraphSAGE-Full head (0.449) and every QGNN-v4 variant
tried (0.36-0.40), with 5-7x tighter cross-seed std. That result was framed
as "a concrete, testable lead," not a finished conclusion — treat this
phase's result with the same caution.

## Scope

1. Reuse `scripts/run_phase4_stage1_diagnostics.py` Track A1 — do not
   reimplement the sklearn classifier harness. Per the audit (§5, §6), this
   script reads `v4prepared.reduced` generically and is "fully reusable
   against GAT/GCN embeddings," but is **currently hardcoded to resolve a
   GraphSAGE-Full checkpoint only**. Your Step B plan must identify the
   smallest change (likely adding an `--encoder` argument that threads
   through to `_analysis_common.py::find_latest_encoder_checkpoint`) needed
   to make it generic — not a rewrite.
2. Extract GAT and GCN embeddings using
   `graph_embedding_reduction.py::load_frozen_encoder` and
   `extract_supplier_embeddings` — both already generic over any encoder
   exposing `.encode()`. Confirm encoder weights are frozen (no gradient
   updates during probe fitting) as an explicit test, not an assumption.
3. Fit linear classifiers (the existing 4: `LogisticRegression`,
   `CalibratedClassifierCV(LinearSVC)`, `MLPClassifier` — note this is not
   strictly linear, document that clearly as a secondary comparison —
   `RandomForestClassifier`, also non-linear, same caveat) on **training**
   embeddings only.
4. Use **validation** embeddings for any model/hyperparameter selection
   that's needed (e.g. regularization strength) — never test.
5. Evaluate once, at the end, on the held-out severity/OOD test set.
6. Compare probe results against the existing classical and quantum
   downstream heads from Phase 01, on the same test examples.

## Non-negotiables

- Do not unfreeze or fine-tune the encoder at any point in this phase.
- Feature scaling (if used) must be fit on training embeddings only, then
  applied to validation/test — never fit on the combined set.
- Class imbalance handling (if used, e.g. `class_weight='balanced'`) must be
  documented explicitly, and applied identically across GAT and GCN probes.
- The linear probe's test set must be the exact same examples (same rows,
  same split file) used for the competing downstream heads in Phase 01 — not
  a resampled or re-shuffled version.
- Random seeds for the sklearn classifiers must be recorded and reproducible.

## Testing requirements

- Verify encoder parameters are bit-identical before and after probe
  fitting (hash or compare state_dict).
- Verify embedding dimensions match the expected `hidden_dim` from the
  trained GAT/GCN config.
- Verify no test-set leakage: confirm the probe-fitting code path never
  receives test rows before the final `.predict`/`.predict_proba` call.
- Verify feature scaling, if used, is fitted only on training data (assert
  on the scaler's recorded `n_samples_seen_` or equivalent against the known
  training count).
- Verify label alignment between probe inputs and the labels used by the
  competing downstream heads.
- Verify repeatability across a re-run with the same seed.
- Verify the linear-probe evaluation set is row-identical to the downstream
  heads' test set (set-equality check on an ID column, not just row count).

## Deliverables

- Embedding artifacts (saved frozen embeddings per architecture/seed, with
  provenance pointing to the exact checkpoint used).
- Linear-probe model/config artifacts (not necessarily the fitted
  scikit-learn objects themselves if large, but at minimum the
  hyperparameters and random state needed to refit them identically).
- Comparison table: GraphSAGE / GAT / GCN × {trained head, linear probe,
  quantum head} on the severity/OOD test set.
- RQ3 interpretation section in the experiment report: does the GraphSAGE
  pattern (probe beats head) replicate for GAT and/or GCN, or not? State
  plainly if it does not replicate — that is itself a valid, reportable
  finding, not a failure of the experiment.

## Exit criteria

A complete, independently validated linear-probe comparison exists for both
GAT and GCN, documented via `prompts/templates/EXPERIMENT_REPORT_TEMPLATE.md`
and signed off via `prompts/templates/PHASE_SIGNOFF_TEMPLATE.md`. Update
`prompts/RESEARCH_EXECUTION_STATUS.md` and stop for explicit user approval
before Phase 03.
