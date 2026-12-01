# Amplitude vs. Angle vs. Classical — n=30 Summary (GraphSAGE)

Derived entirely from existing, already-trained n=30 run artifacts (seeds
42–71) — no new training was run to produce this document. Sources:
`experiments/qgnn_research_validation/stage1_statistical_validation/
per_seed_metrics.csv`, `CONFIDENCE_INTERVALS.csv`,
`STATISTICAL_VALIDATION_REPORT.md`, `QUANTUM_REPRESENTATION_ANALYSIS.md`,
and `QUANTUM_RESOURCE_COMPARISON.md` (all in this directory). All
numbers below are for the GraphSAGE encoder, primary split, n=30 unless
otherwise noted.

## 1. Headline metrics table

| Metric | Classical GraphSAGE-Full | QGNN, angle encoding | QGNN, amplitude encoding |
|---|---|---|---|
| PR-AUC | $0.818 \pm 0.057$ | $0.825 \pm 0.129$ | $\mathbf{0.860 \pm 0.076}$ |
| ROC-AUC | $0.989 \pm 0.006$ | $0.985 \pm 0.012$ | $0.989 \pm 0.008$ |
| F1 | $0.675$ | $0.480 \pm 0.280$ | $0.648 \pm 0.141$ |
| Precision | $0.520 \pm 0.062$ | $0.424 \pm 0.263$ | $0.525 \pm 0.156$ |
| Recall | $0.973 \pm 0.026$ | $0.820 \pm 0.364$ | $0.902 \pm 0.207$ |
| Specificity | $0.934$ | $0.811$ | — |
| Balanced Accuracy | $0.953$ | $0.815$ | — |
| MCC | $0.684 \pm 0.041$ | $0.479 \pm 0.299$ | — |
| Brier score | $0.043 \pm 0.011$ | $0.161 \pm 0.065$ | $0.118 \pm 0.054$ |
| ECE | $0.051 \pm 0.012$ | $0.341 \pm 0.088$ | $0.278 \pm 0.088$ |

Classical and angle-encoding std values were derived from the raw
per-seed `metrics.json` confusion matrices (test split) across all 30
runs; amplitude's std values for specificity/balanced-accuracy/MCC were
not separately recomputed in this pass.

## 2. Seed-collapse check (threshold = 0.5, test split)

A seed "collapses" when the model predicts entirely one class at the
fixed 0.5 threshold (recall=0 & specificity=1, or recall=1 &
specificity≈0).

| Arm | Collapsed seeds | Fraction |
|---|---|---|
| QGNN, angle encoding | 8 / 30 (seeds 45, 51, 53, 56, 57, 59, 63, 66, 70) | 27% |
| QGNN, amplitude encoding | 1 / 30 (seed 64) | 3% |

This is the single biggest practical stability difference between the
two quantum encodings, and the main driver of angle encoding's much
higher variance on every threshold-dependent metric above.

## 3. Amplitude vs. angle encoding

**Not statistically confirmed better on PR-AUC itself.** The point
estimate is higher (0.860 vs 0.825), but the Holm-corrected paired
significance test returns p=0.24 — not significant at n=30
(`STATISTICAL_VALIDATION_REPORT.md`).

**Clearly, measurably better on stability and calibration:**
- Seed collapse: 1/30 vs 8/30 (Section 2).
- Tighter variance on every threshold-dependent metric: F1
  $0.648\pm0.141$ vs $0.480\pm0.280$; recall $0.902\pm0.207$ vs
  $0.820\pm0.364$; precision $0.525\pm0.156$ vs $0.424\pm0.263$.
- Better calibrated: Brier $0.118$ vs $0.161$; ECE $0.278$ vs $0.341$
  (both still far worse than classical).

**Better internal representations** (Stage 3, read-only probe of the
trained circuits, consistent across GraphSAGE/GAT/GCN):
- More class-separable: silhouette score $0.778$–$0.857$ vs angle's
  $0.611$–$0.661$, and 3–4x more stable across seeds.
- Less sensitive to small input perturbations ($0.0051$–$0.0063$ vs
  angle's $0.0077$–$0.0091$) — more robust, not just more separable.
- A linear probe on amplitude's raw expectation values nearly matches
  the full trained head's own test ROC-AUC — most of the discriminative
  signal is already present before the final layer.

**Lower resource cost, but not for an inherent reason.** Amplitude
natively needs only 3 qubits vs angle's 6, giving cheaper circuits
(fewer gates, less depth). Stage 4's controlled qubit-budget experiment
showed this is a consequence of amplitude's smaller *native* qubit
count, not a general property of the encoding: forcing amplitude to pad
out to 6 qubits (angle's budget) costs 5–8x more on every resource axis
with no PR-AUC benefit (`QUANTUM_RESOURCE_COMPARISON.md`).

## 4. Amplitude vs. classical GraphSAGE

**The one statistically confirmed quantum win in the whole project.**
Amplitude beats both classical controls on PR-AUC with Holm-corrected
significance:
- vs. `classical_full`: $d=0.643$, $p=0.011$
- vs. `matched_classical`: $d=0.843$, $p=0.0016$

**But loses on everything else that matters operationally:**
- Calibration is much worse: Brier $0.118$ vs classical's $0.043$; ECE
  $0.278$ vs $0.051$.
- Every threshold-dependent metric is lower and far noisier: precision
  $0.525\pm0.156$ vs $0.520\pm0.062$; recall $0.902\pm0.207$ vs
  $0.973\pm0.026$; and amplitude still has that 1-seed collapse
  classical doesn't have at all.
- ROC-AUC is essentially tied ($0.989$ vs $0.989$) — ranking quality is
  comparable; operating-point reliability is not.

## 5. Net read

Amplitude encoding is the most defensible "quantum helps" result in
this project: a real, statistically significant PR-AUC gain over both
classical controls, with far better seed-to-seed stability than angle
encoding and more separable/robust internal representations. It is
*not* unambiguously better than classical overall once calibration and
threshold-dependent reliability are considered, and its resource
efficiency advantage over angle encoding is a qubit-count artifact
rather than a general property of amplitude encoding as a strategy.
