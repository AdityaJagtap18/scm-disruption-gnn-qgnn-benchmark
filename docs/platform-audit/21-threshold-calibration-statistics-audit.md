# 21 — Threshold Optimization, Platt Scaling, and Statistical Evaluation Audit

Scope: the 30-seed GraphSAGE/GAT/GCN vs. hybrid-QGNN comparison pipeline.
Read-only audit, no code changed. Covers two code paths: (a) the
**production** pipeline that generated every stored `metrics.json`,
`per_seed_metrics.csv`, multiseed summary JSON, and `STATISTICAL_RESULTS.csv`
under `experiments/` and `docs/results/qgnn_research_validation/`; and (b)
`scripts/run_recall_recalibration_analysis.py`, the new ad-hoc script
written in this chat session to investigate recall. Finding 1 below is a
real bug in (b) that was already feeding this chat's conclusions — flagged
first because it changes how the rest of the audit should be read.

---

## 1. Threshold optimization

### 1.1 Every stored production metric uses a hardcoded 0.5 threshold — never optimized

`ThresholdConfig.policy` (`src/scm_dataset/modeling/config.py:72-76`) defaults
to `"fixed"`/`0.5`. Checked directly:

```
grep -rl "policy: f1_optimal\|policy: recall_constrained\|policy: precision_constrained" \
  experiments/qgnn_v4 experiments/classical_gnn experiments/quantum_encoding
# => 0 matches, out of 747 config.yaml files total
```

**Every** recall/precision/F1/accuracy/balanced-accuracy number anywhere in
this project's `per_seed_metrics.csv`, the multiseed summary JSONs, and
`QGNN_PAPER_RESULTS_TABLES.md` Tables A/C/F is computed at a hardcoded
0.5 cut — not tuned, not selected, not "pooled" or "representative," because
no selection process ever ran. PR-AUC/ROC-AUC (threshold-free) are
unaffected and the `STATISTICAL_RESULTS.csv` significance tests (Table B/B2)
are run on PR-AUC only, so those are unaffected too.

This matches `evaluate.py`'s own design intent exactly — `select_threshold`
(`metrics.py:67-100`) is correctly wired to be called with validation-only
arrays inside `evaluate_experiment` (`evaluate.py:281-288`) — the pipeline
*supports* per-seed, validation-only, independent threshold optimization
correctly. It was simply never turned on for any of the production runs
feeding the comparison tables.

**Earlier in this chat** I reported "low recall" as if it were a property
of the models. It is actually the behavior of an un-tuned 0.5 cut applied to
class-imbalanced, variably-calibrated probabilities (ECE 27–35% for the
quantum arms). That framing should be corrected: the models' *ranking*
quality (PR-AUC/ROC-AUC) is fine; the *operating point* was simply never
chosen.

### 1.2 Threshold selection, when it is used, is correctly seed-independent and validation-only

Verified in `run_recall_recalibration_analysis.py:107-127`: for each
`(encoder, arm, seed)` triple, `select_threshold` is called once on that
seed's own validation split (`policy="f1_optimal"`), then applied to that
same seed's test split. No pooling, no averaging across seeds, no use of
test labels in selection — matches `metrics.py`'s documented contract
(`metrics.py:1-13`, `evaluate.py:1-18`). The reported threshold is **per
seed**, not averaged; the summary CSV's `thresh_only_threshold` mean/std
columns are descriptive statistics over 30 independently-selected
thresholds, not a pooled threshold used anywhere for evaluation — no
leakage there.

**Finding:** no issue in the threshold-selection mechanics themselves.

---

## 2. Platt scaling

### 2.1 `run_recall_recalibration_analysis.py` reimplements Platt scaling instead of reusing the project's own validated implementation

The project already has `src/scm_dataset/modeling/recalibration.py` —
`fit_platt_scaling`/`apply_platt_scaling`, which fits `sigmoid(a·logit(p)+b)`
via `sklearn.calibration._SigmoidCalibration` (the exact Platt 1999 /
Lin-Lin-Weng 2007 formulation, unregularized, with the sign convention
fixed and documented, and handling probabilities down to ~1e-39 without
underflow — `recalibration.py:21-29,84-106`).

My script's `platt_calibrate` (`run_recall_recalibration_analysis.py:76-83`)
instead calls `sklearn.linear_model.LogisticRegression()` with default
arguments on `logit(val_prob)`. This is a materially different fit:
**`LogisticRegression()` defaults to L2 regularization (`C=1.0`)**, which
biases the fitted slope/intercept toward 0 relative to the unregularized
MLE that `_SigmoidCalibration` (and standard Platt scaling) uses. It also
clips at `1e-6` rather than `1e-300`, which — per `recalibration.py`'s own
documented reasoning — can artificially tie together distinct extreme
predictions on this project's real probability distributions.

**Correction:** replace `platt_calibrate` with
`recalibration.fit_platt_scaling(val_prob, val_true)` →
`recalibration.apply_platt_scaling(test_prob, a, b)`, consistent with how
`scripts/run_recalibration.py` / `run_recalibration_primary.py` already use
it elsewhere in this project.

### 2.2 Validation-only fitting / untouched test evaluation — correct

`platt_calibrate(val_p, val_y, test_p)` fits only on `val_p`/`val_y` and is
applied to `test_p`; the earlier-reported "baseline" evaluation reads
`risk_probability` straight from `predictions.csv` with no calibration
applied. No test-label leakage into the fit. This part is sound regardless
of the regularization issue in 2.1.

### 2.3 Ranking metrics are unchanged after calibration — true, but only by construction, not verified

Platt scaling is `sigmoid(a·logit(p)+b)` — strictly monotonic in `p`
whenever `a>0` (true for a well-behaved fit), so it cannot change the rank
order of predictions, and therefore cannot change PR-AUC/ROC-AUC. The
script's own output confirms this empirically (the `platt_*` and
`thresh_only_*` columns are bit-for-bit identical in the run you did,
because the F1-optimal threshold search on a monotonically-transformed
score finds the same partition of examples either way) — but the script
**never explicitly computes or asserts PR-AUC/ROC-AUC before vs. after
calibration**. That identity should be stated as a property of the method,
not read as "calibration did nothing" — it did reshape the probability
axis; it just can't change which test seed outranks which.

**Correction:** if this script is kept/extended, add an explicit
before/after PR-AUC assertion (`np.isclose`) so a future edit that
accidentally breaks monotonicity (e.g. a bad fit with `a<0`) fails loudly
instead of silently changing conclusions.

### 2.4 Threshold is transformed consistently — correct, but see 1.1/2.1

`platt_thresh = select_threshold(val_y, calibrated_val_p, policy="f1_optimal")`
is computed in the *calibrated* probability space and applied to the
*calibrated* test probabilities (`run_recall_recalibration_analysis.py:118-121`)
— consistent paired treatment, no mixing of raw and calibrated spaces.

---

## 3. Statistical evaluation

### 3.1 Identical seed-specific splits across arms — correct, and explicitly asserted

`run_stage1_statistical_validation.py:148-150`:
```python
assert np.array_equal(seeds_a, seeds_b), f"seed misalignment: {encoder} {arm_a} vs {arm_b}"
assert len(a) == 30, f"expected 30 pairs, got {len(a)} for {encoder} {arm_a} vs {arm_b}"
```
Both arrays are sorted by seed before comparison and the pairing is
hard-asserted, not assumed. All runs use `split.strategy: temporal` with
identical `train_frac`/`val_frac` (verified in the sampled `config.yaml`
files) — the same seed produces the same temporal split across arms,
since the split is derived from the seed and dataset config, not the model
arm. **No pairing issue found.**

### 3.2 Paired comparisons are legitimate — correct

Given 3.1, `paired_t_test`/`wilcoxon_signed_rank` (`significance.py:20-34`)
and the bootstrap/permutation tests are valid paired-sample procedures.

### 3.3 Aggregation across 30 seeds — consistent, with one labeling caveat

`per_seed_metrics.csv` groups cleanly by `(encoder, arm)` over all 30 seeds
with no missing cells (`stage1` asserts
`len(per_seed_df) == 3 encoders × 4 arms × 30 seeds`). This is the
authoritative, already-verified table — the numbers I quoted from it in
this chat (PR-AUC/precision/recall-by-arm tables) are reliable.

**However:** `run_stage1_statistical_validation.py`'s `RUN_PATTERNS`
(lines 44-95) sources `amplitude_quantum` from
`experiments/quantum_encoding/results/*_primary{,_gat,_gcn}_amplitude_seed{seed}`
and `angle_quantum` from `experiments/qgnn_v4/*_{gat,gcn}_primary_*_quantum_seed{seed}`
/ `*_primary_phase08_rerun_quantum_seed{seed}` — **two different directory
trees for two different encodings.** I confirmed directly:

```
experiments/qgnn_v4/20260914T151125Z_phase2_primary_quantum_seed42        pr_auc = 0.9615275677712127
experiments/qgnn_v4/20261116T145541Z_primary_phase08_rerun_quantum_seed42 pr_auc = 0.9615275677712127  (identical — same run, re-saved)
experiments/quantum_encoding/results/20261122T113943Z_primary_amplitude_seed42 pr_auc = 0.9302229091174159  (different run)
```

`scripts/run_recall_recalibration_analysis.py`'s `RUN_PATTERNS`
(lines 44-51) labels the `experiments/qgnn_v4/*_quantum_seed{seed}` /
`*_gat_primary_gat_quantum_seed{seed}` / `*_gcn_primary_gcn_quantum_seed{seed}`
directories as **`"amplitude_quantum"`**. Per the evidence above, these are
in fact the **angle_quantum** runs (same directories `run_stage1` maps to
`angle_quantum`). This script never reads `experiments/quantum_encoding/results/`
at all, so it never touches the real amplitude-encoded runs.

**Practical impact on this chat:** every "amplitude_quantum" recall/
precision/threshold number I reported from the recalibration-script output
(the 82%→70.6%/78.5%/79.4%/70.1% recall-after-tuning table, and the earlier
single-seed sanity check) is actually **angle_quantum**, not amplitude.
This does not invalidate the methodological conclusion (0.5 is an
unexamined threshold, tuning trades recall for precision) but the specific
numbers attributed to "amplitude" in that analysis should be re-read as
angle_quantum, and the analysis should be re-run against the correct
`experiments/quantum_encoding/results/` directories to get real amplitude
numbers.

### 3.4 Confidence intervals and Holm-corrected tests — correctly computed

- `holm_bonferroni_correction` (`significance.py:50-68`): standard Holm
  (1979) step-down — sort ascending, multiply by `(m-i+1)`, enforce
  monotonicity via running max, cap at 1.0, map back to original order.
  Matches the textbook algorithm and is unit-tested
  (`tests/test_significance.py`, per the module's own docstring).
- Correction is applied **per test-type, per predeclared family of 9**
  (3 encoders × 3 comparisons) — never mixed across t-test/Wilcoxon/
  permutation, and never mixed between Family 1 (vs. matched/full/angle)
  and Family 2 (vs. parameter-matched nonlinear controls) in
  `QGNN_PAPER_RESULTS_TABLES.md` Table B (`run_stage1_statistical_validation.py:173-180`).
  This is the methodologically correct way to run Holm within a
  predeclared family rather than globally — **no issue found.**
- Bootstrap CIs (`effect_size.bootstrap_ci_paired`, `n_boot=10000`) and the
  permutation test (`n_permutations=10000`) both use a fixed `seed=0`,
  making the reported CIs/p-values exactly reproducible — appropriate for
  a thesis artifact.

---

## 4. Summary of findings and corrections

| # | Finding | File / function | Severity | Correction |
|---|---|---|---|---|
| 1 | `run_recall_recalibration_analysis.py` labels angle_quantum runs as `"amplitude_quantum"` | `scripts/run_recall_recalibration_analysis.py:44-51` (`RUN_PATTERNS`) | **High** — mislabels results already reported in chat | Repoint the `"amplitude_quantum"` entries to `experiments/quantum_encoding/results/*_primary{,_gat,_gcn}_amplitude_seed{seed}` (both 5-seed and 25-seed patterns), matching `run_stage1_statistical_validation.py:60-63,76-79,92-95`; rename the current entries to `"angle_quantum"`; re-run and re-report |
| 2 | Platt scaling reimplemented with regularized `LogisticRegression()` instead of the project's own unregularized, numerically-robust `recalibration.fit_platt_scaling`/`apply_platt_scaling` | `scripts/run_recall_recalibration_analysis.py:60-83` (`platt_calibrate`) | Medium | Replace with `from scm_dataset.modeling.recalibration import fit_platt_scaling, apply_platt_scaling` |
| 3 | Every stored production recall/precision/F1/accuracy number uses a hardcoded 0.5 threshold; this was reported in chat as if it reflected the models' inherent recall | `src/scm_dataset/modeling/config.py:72-76` (`ThresholdConfig` default); confirmed across all 747 `config.yaml` | Not a code bug — a reporting/interpretation gap | When citing recall/precision/F1 from `per_seed_metrics.csv` or the multiseed summaries going forward, state explicitly that it is at a fixed, untuned 0.5 threshold, not an operating point selected for the task |
| 4 | No explicit before/after PR-AUC/ROC-AUC assertion around Platt calibration | `scripts/run_recall_recalibration_analysis.py` (`evaluate_run`) | Low | Add `assert np.isclose(pr_auc(raw), pr_auc(calibrated))` so a non-monotonic fit fails loudly |

Everything audited under Sections 1.2, 2.2–2.4, and 3.1–3.4 — the
project's own `metrics.py`/`recalibration.py`/`significance.py`/
`effect_size.py` modules and the `run_stage1_statistical_validation.py`
pipeline that produced `per_seed_metrics.csv` and `STATISTICAL_RESULTS.csv`
— checked out with no leakage, no pairing errors, and correct multiple-
comparison handling. The two real bugs (Findings 1–2) are confined to the
new, this-session script written for the recall investigation; they do
not affect any of the tables already published in
`QGNN_PAPER_RESULTS_TABLES.md` or `STATISTICAL_RESULTS.csv`.

No code has been changed by this audit, per the task's instruction.
