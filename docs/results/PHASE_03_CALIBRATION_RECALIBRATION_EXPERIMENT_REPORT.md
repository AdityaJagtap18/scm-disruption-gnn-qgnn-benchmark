# Experiment Report -- Phase 03: Calibration and Post-hoc Recalibration

Filled per `prompts/templates/EXPERIMENT_REPORT_TEMPLATE.md`, executed per
`prompts/phases/03_CALIBRATION_RECALIBRATION.md`.

## Experiment ID

PHASE03-CALIBRATION-RECALIBRATION-SEVERITY-SEEDS42-46

## Research Question

Can the classical-vs-quantum calibration gap observed in Phase 01 (quantum
heads show far higher Brier/ECE than their matched classical controls,
under severity/OOD) be corrected using simple post-hoc recalibration
(temperature scaling, Platt scaling), without retraining anything?

## Hypothesis

None pre-registered with a specific direction before this phase ran --
exploratory. Raw calibration *measurement* already existed
(`calibration.py`); this phase is the first to attempt *correction*.

## Dataset and Split

Severity/OOD split, `scm_v1_black_swan_seed43`, same as Phase 01/02.
Validation split (n=2,400) used for fitting every calibrator; test split
(n=11,100) used for every before/after evaluation -- confirmed identical
counts across all 45 runs processed (see Validation Checks).

## Model Configuration

No models were trained or modified. Nine (encoder, arm) combinations, 5
seeds each = 45 runs processed, reading only already-saved
`predictions.csv`:

- GAT / GCN: own classical head, matched-capacity classical control,
  quantum head (Phase 01's artifacts).
- GraphSAGE: own classical head (Phase 06's confirmed-reproducible
  reruns); matched-classical control and quantum head (historical,
  `experiments/qgnn_v4/20260914T142*_severity_{matched_classical,quantum}_seed*`
  -- **not** independently reconfirmed under the determinism fix by Phase
  06, which only reproduced GraphSAGE's own-head severity reference. These
  two GraphSAGE rows are included as informal context, held to a lower
  confidence tier than every other row in this report.

## Random Seeds

42-46, matching every prior phase. Calibrator fitting (`minimize_scalar`
for temperature scaling, sklearn's `_SigmoidCalibration` for Platt
scaling) is deterministic given fixed input -- no additional seeding
needed.

## Implementation Details

- Files created:
  - `src/scm_dataset/modeling/recalibration.py` -- `fit_temperature_scaling`,
    `apply_temperature_scaling`, `fit_platt_scaling`, `apply_platt_scaling`,
    plus `logit`/`sigmoid` helpers. Platt scaling reuses sklearn's own
    `_SigmoidCalibration` (the class already backing
    `CalibratedClassifierCV(method="sigmoid")`, already a repo dependency)
    rather than reimplementing the fit.
  - `tests/test_recalibration.py` -- 13 tests (see Test Report).
  - `scripts/run_recalibration.py` -- orchestrates fitting/applying both
    methods across all 45 runs, writing one consolidated CSV.
  - This report, `docs/results/PHASE_03_TEST_REPORT.md`,
    `docs/results/PHASE_03_SIGNOFF.md`.
- Files modified: none in `src/` outside the new module; `calibration.py`
  was read but not changed.
- **Two real bugs found and fixed during implementation, before any real
  data was processed with the buggy version:**
  1. An initial probability-clipping epsilon of `1e-6` was far too coarse
     -- this project's real trained classifiers produce probabilities as
     extreme as ~1e-39 on the severity test split (confirmed, not a
     fluke), and clipping them all to `1e-6` collapsed many distinct
     extreme predictions into ties, which changed ROC-AUC after a
     transform that is supposed to be exactly rank-preserving. Fixed by
     tightening the input-clipping epsilon to `1e-300` and additionally
     clipping the *output* logit to `[-700, 700]` to handle the separate
     float64 precision floor near `p=1.0` (any `p` within ~2.22e-16 of 1
     makes `1-p` underflow to exactly 0 regardless of the input epsilon).
  2. sklearn's `_SigmoidCalibration.predict` returns
     `sigmoid(-(a_*T + b_))` -- a sign convention inherited from Platt's
     original SVM formulation, confirmed by reading its source, not
     assumed. Returning `model.a_`/`model.b_` directly would have been
     silently wrong (negated). Fixed by returning `(-model.a_, -model.b_)`
     so `apply_platt_scaling`'s `sigmoid(a*z + b)` form matches
     `model.predict(...)` exactly -- locked in by a dedicated regression
     test.

## Evaluation Methodology

- Command executed: `python scripts/run_recalibration.py`
- For each run: `val = preds[preds["split"]=="validation"]`,
  `test = preds[preds["split"]=="test"]`, both read from the SAME already-
  saved `predictions.csv` -- no re-inference, no model touched.
- Calibrators (`fit_temperature_scaling`, `fit_platt_scaling`) are called
  with validation arrays only; test arrays are only ever passed to
  `apply_*` functions, never to a `fit_*` function. Confirmed by reading
  `recalibrate_one_run`'s source, not assumed.
- Metrics before/after: `calibration.py::compute_calibration` (Brier, ECE,
  reliability curve) -- reused, not reimplemented. ROC-AUC via
  `sklearn.metrics.roc_auc_score`, to verify rank-preservation.

## Results

### Before/after Brier score and ECE (mean +/- std, 5 seeds), severity test split

| Encoder | Arm | Brier raw | Brier temp-scaled | Brier Platt-scaled | ECE raw | ECE temp-scaled | ECE Platt-scaled |
|---|---|---:|---:|---:|---:|---:|---:|
| GAT | own classical head | 0.0919+/-0.033 | 0.0831+/-0.027 | **0.0488+/-0.003** | 0.0957+/-0.034 | 0.0919+/-0.038 | **0.0486+/-0.002** |
| GAT | matched-classical control | 0.0925+/-0.020 | 0.0661+/-0.024 | **0.0497+/-0.002** | 0.1567+/-0.049 | 0.0757+/-0.032 | **0.0524+/-0.002** |
| GAT | quantum head | 0.1858+/-0.084 | 0.1009+/-0.086 | **0.0529+/-0.003** | 0.3422+/-0.104 | 0.1344+/-0.166 | **0.0492+/-0.003** |
| GCN | own classical head | 0.0885+/-0.013 | 0.0814+/-0.010 | **0.0497+/-0.002** | 0.0926+/-0.013 | 0.0882+/-0.011 | **0.0526+/-0.003** |
| GCN | matched-classical control | 0.1253+/-0.042 | 0.0782+/-0.029 | **0.0538+/-0.007** | 0.2318+/-0.092 | 0.0906+/-0.041 | **0.0571+/-0.005** |
| GCN | quantum head | 0.1794+/-0.079 | 0.1435+/-0.099 | **0.0569+/-0.009** | 0.3081+/-0.154 | 0.2139+/-0.199 | **0.0547+/-0.007** |
| GraphSAGE | own classical head | 0.0857+/-0.009 | 0.0795+/-0.004 | **0.0487+/-0.001** | 0.0904+/-0.008 | 0.0859+/-0.005 | **0.0513+/-0.002** |
| GraphSAGE (context) | matched-classical control | 0.0791+/-0.014 | 0.0695+/-0.014 | **0.0520+/-0.004** | 0.1142+/-0.053 | 0.0760+/-0.017 | **0.0573+/-0.009** |
| GraphSAGE (context) | quantum head | 0.2105+/-0.093 | 0.1415+/-0.102 | **0.0589+/-0.005** | 0.3448+/-0.181 | 0.2092+/-0.201 | **0.0577+/-0.007** |

(Bold = best per row. "GraphSAGE (context)" rows are historical,
pre-determinism-fix, not independently reconfirmed by Phase 06 -- lower
confidence tier.)

### Headline finding: Platt scaling nearly closes the entire classical-vs-quantum calibration gap

| | Raw ECE gap (quantum - own head) | Platt-scaled ECE gap |
|---|---:|---:|
| GAT | +0.246 | +0.001 |
| GCN | +0.216 | +0.002 |
| GraphSAGE (context) | +0.254 | +0.006 |

Temperature scaling (1 free parameter) helps but leaves a substantial
residual gap (quantum-head ECE after temperature scaling: 0.134 GAT, 0.214
GCN, 0.209 GraphSAGE -- still 2-4x the classical heads' post-correction
ECE). Platt scaling (2 free parameters) closes the gap almost entirely for
all three encoders.

### ROC-AUC invariance (sanity check on the "rank-preserving" claim)

Across all 45 runs: `max(|roc_auc_raw - roc_auc_temperature_scaled|) = 0.0`,
`max(|roc_auc_raw - roc_auc_platt_scaled|) = 0.0` (every fitted Platt slope
`a > 0`, confirmed for all 45 rows). Both transforms are exactly
rank-preserving on the real data, as the theory requires -- this was NOT
true before the epsilon fix above (see Limitations' discussion of what was
caught and fixed).

## Statistical Analysis

N/A -- no significance test applied to the before/after differences (Phase
04/05's scope). The gap-closing pattern above is descriptive.

## Validation Checks

| Check | Result |
|---|---|
| Validation-only calibrator fitting | PASS -- `n_validation` is exactly 2,400 for all 45 runs, matching Phase 01's known severity validation count |
| Test predictions never touched during fitting | PASS -- confirmed by reading `recalibrate_one_run`; `fit_*` functions only ever receive `val_probs`/`val_labels` |
| Probability outputs always valid | PASS -- zero NaN across all 45 runs' numeric columns; unit-tested bounds/finiteness in `tests/test_recalibration.py` |
| Temperature/Platt scaling exactly rank-preserving | PASS -- `max abs diff = 0.0` in ROC-AUC across all 45 real runs (after the epsilon fix) |
| Brier/ECE computed correctly | PASS -- independently validated against a hand-computed closed-form example in `tests/test_recalibration.py::test_brier_and_ece_match_hand_computed_closed_form_example` |
| Edge cases (severe imbalance, degenerate constant predictions) | PASS -- unit-tested using the real severity test set's positive rate (0.0736) and a synthetic all-identical-prediction case |
| No underlying model retrained | PASS -- `run_recalibration.py` only reads `predictions.csv`; no model file is opened |
| Raw calibration.json never overwritten | PASS -- new output goes to `experiments/recalibration/phase03_severity_recalibration.csv`, a separate location |

Full detail in `docs/results/PHASE_03_TEST_REPORT.md`.

## Limitations

- **Platt's fitted slope `a` for quantum heads is large and highly
  unstable across seeds** (GAT mean 68.0, std 84.3; GCN mean 33.1, std
  22.2; GraphSAGE mean 93.1, std 118.4) -- the correction works on average,
  but the specific rescaling needed varies enormously seed-to-seed,
  suggesting the quantum head's raw probability distribution is itself
  unstable in a way a single affine correction only partially
  papers over, even though the resulting ECE/Brier numbers look
  consistently good. This is worth flagging prominently in Phase 07's
  consolidation, not treated as fully resolved.
- **Temperature scaling hit its search bound (T=0.05 or T=20) in 8/45
  runs (18%)**, concentrated in quantum-head and matched-classical-control
  rows, never in own-classical-head rows -- temperature scaling is less
  reliable than Platt scaling for the arms with worse starting
  calibration.
- The two GraphSAGE matched-classical-control/quantum-head rows are
  historical and were **not** independently reconfirmed under the
  determinism fix (Phase 06 only reconfirmed GraphSAGE's own-head severity
  reference) -- included as informal context only, explicitly lower
  confidence than every GAT/GCN row and the GraphSAGE own-head row.
- No significance test on any before/after difference.

## Conclusion

Post-hoc Platt scaling, fit on validation predictions only, nearly closes
the classical-vs-quantum calibration gap under severity/OOD for all three
encoders tested -- from an ECE gap of 0.22-0.25 down to 0.001-0.006, without
retraining anything. Temperature scaling alone is insufficient, leaving a
substantial residual gap. The correction's practical success coexists with
a real instability in its fitted parameters for the quantum heads
specifically, which should temper how strongly this is read as "the
calibration problem is solved" versus "a 2-parameter correction
coincidentally lands in a good place on average."

## Artifact References

- `experiments/recalibration/phase03_severity_recalibration.csv` (45 rows, full before/after metrics)
- `src/scm_dataset/modeling/recalibration.py`
- `scripts/run_recalibration.py`
- `experiments/classical_gnn/202611*_{gat,gcn,hetero_graphsage}_severity_seed<N>/predictions.csv` (Phase 01/06 artifacts)
- `experiments/qgnn_v4/202611*_{gat,gcn}_severity_{gat,gcn}_{matched_classical,quantum}_seed<N>/predictions.csv` (Phase 01 artifacts)
- `experiments/qgnn_v4/20260914T142*_severity_{matched_classical,quantum}_seed<N>/predictions.csv` (historical GraphSAGE context, unconfirmed)
