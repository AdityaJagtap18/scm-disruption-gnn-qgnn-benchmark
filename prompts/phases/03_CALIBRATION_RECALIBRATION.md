# Phase 03 — Calibration and Post-hoc Recalibration

**Depends on:** Phase 01 COMPLETE (needs test-split predictions for GAT/GCN,
classical and quantum).
**Blocks:** Phase 07. May run in parallel with Phase 02 — no shared
dependency between them beyond Phase 01.
**Protocol:** follow `prompts/EXECUTION_PROTOCOL.md` exactly.

## Purpose

Determine whether observed classical-vs-quantum calibration differences can
be corrected using simple post-hoc recalibration. Per the audit (§4), raw
calibration *measurement* (Brier, ECE, reliability curve) already exists and
is saved automatically as `calibration.json` by the existing run scripts —
**do not reimplement measurement**. Post-hoc *correction* (temperature
scaling, Platt scaling) does not exist anywhere in the repo yet — this phase
builds it.

## Scope

1. Methods to implement, as a new, reusable module (do not scatter this
   logic inline in a one-off script):
   - Raw probability evaluation (baseline — already available, just reuse).
   - Temperature scaling (single scalar fit by minimizing NLL on validation
     logits).
   - Platt scaling (logistic regression on the raw score, fit on
     validation).
2. Fit calibration parameters on **validation** predictions only, for every
   architecture/config combination evaluated in Phase 01 (GraphSAGE if
   available, GAT, GCN; classical and quantum).
3. Apply the fitted transformation to **test** predictions. Never fit a
   calibrator on test labels, under any circumstance.
4. Evaluate the exact same prediction examples before and after
   recalibration — same test rows, same labels.
5. Preserve raw (uncalibrated) predictions alongside recalibrated ones; do
   not discard either.
6. Do not retrain any underlying model in this phase — recalibration is a
   post-hoc transform of already-produced probabilities.

## Metrics

- Brier score (reuse `calibration.py::compute_calibration`'s Brier
  computation if it exposes it standalone, else cite why a new call is
  needed).
- ECE (`calibration.py::expected_calibration_error`).
- MCE (`_analysis_common.py::max_calibration_error`).
- Reliability diagrams (`calibration.py::calibration_curve_data` for the
  underlying bins; new plotting code is fine here since no plotting
  function currently exists for recalibrated curves — but keep the binning
  logic shared with the raw-curve function, don't reimplement binning).

## Non-negotiables

- Calibrator fitting must only ever see validation-split predictions and
  labels. This is the central leakage risk for this phase — test it
  explicitly (see below), don't just assert it in prose.
- No underlying model weights change in this phase.
- Keep raw and recalibrated metrics in separate, clearly labeled columns/
  files — never overwrite the raw `calibration.json` produced by Phase 01.

## Testing requirements

- Verify validation-only calibrator fitting: assert the fitting function's
  input array length matches the known validation-split count, not
  validation+test combined.
- Verify test predictions are never passed to any `.fit(...)` call — trace
  the code path and add an assertion or a code-level guard, not just a
  comment.
- Verify probability outputs are valid (bounded in [0, 1], no NaN/Inf) both
  before and after each transform.
- Verify monotonic ordering behavior: temperature scaling must preserve the
  rank ordering of predictions (it is a monotonic transform of logits);
  write a test that confirms ROC-AUC is unchanged by temperature scaling
  (since ROC-AUC is rank-based) while PR-AUC calculated over the *decision
  threshold* may change calibration-sensitive downstream metrics like Brier
  and ECE.
- Verify Brier and ECE independently: hand-compute both on a small synthetic
  example with known closed-form answers and compare to the function's
  output.
- Include edge-case tests: a split with severe class imbalance (check the
  severity/OOD test set's positive rate from Phase 01 and use that
  real imbalance, not an invented one), and a degenerate case where all
  validation predictions are identical (temperature scaling should not
  diverge or crash).

## Deliverables

- New calibration-correction module (e.g.
  `src/scm_dataset/modeling/recalibration.py` or
  `scripts/_analysis_common.py` extension — decide in Step B based on where
  calibration measurement already lives, to keep them together).
- Fitted calibration parameters per architecture/config/seed, saved
  alongside (not overwriting) each run's existing `calibration.json`.
- Before/after metrics table.
- Reliability diagrams, before and after, per architecture/config.
- Model-specific interpretation: does recalibration close the
  classical-vs-quantum calibration gap, partially, or not at all?

## Exit criteria

All calibration results are reproducible, independently checked per the
Testing section, and explicitly compared against the Phase 01 raw outputs.
Experiment report + phase sign-off produced. Update
`prompts/RESEARCH_EXECUTION_STATUS.md` and stop for explicit user approval
before Phase 04/05.
