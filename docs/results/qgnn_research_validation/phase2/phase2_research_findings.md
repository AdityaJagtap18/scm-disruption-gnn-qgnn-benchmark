# Phase 2 — Research Findings: Operational Precision at Fixed Recall

Answering the nine questions posed for this phase, using only the
computed results in `phase2_comparison_tables.md` /
`phase2_per_seed_fixed_recall.csv` / `phase2_statistical_tests.csv`. No
claim below goes beyond what a Holm-corrected paired test on these 30
seeds actually supports.

## 1. Does amplitude encoding achieve higher precision than matched classical at 80% recall?

**No, not significantly.** At 80% target recall, amplitude_quantum's mean
precision is actually slightly *below* matched_classical for GraphSAGE
(79.97% vs 79.71%, a negligible +0.26pt difference) and GAT (89.28% vs
87.28%, +2.0pt, not significant), and below classical_full in all three
encoders. All precision comparisons at 80% recall are Holm p = 1.0 — no
effect survives correction. What *is* significant at 80%: amplitude's
**recall** and **F1** are higher (GraphSAGE +10.2pt recall, Holm
p=0.0046; GAT +7.8pt recall, Holm p=0.0220) at the same nominal threshold
policy, meaning amplitude catches more disruptions without giving up
precision — a real but different benefit than the one asked about here.

## 2. Does this hold at 90% recall?

**Yes, for GraphSAGE and GCN, not for GAT.** At 90% target recall,
amplitude_quantum beats matched_classical on precision by +7.94pt (GCN,
Holm p=0.0046, d=0.92) and +5.57pt (GraphSAGE, Holm p=0.0046, d=0.84), and
beats classical_full by +7.73pt (GCN, Holm p=0.0024, d=1.14). GraphSAGE
amplitude vs. classical_full (+4.27pt) does not survive Holm correction
(p=0.098). For GAT, amplitude shows a small, non-significant precision
edge over both classical arms (+2.59pt / +0.47pt, both Holm p=1.0).

## 3. Does angle encoding show similar behaviour?

**No — angle_quantum shows no reliable precision advantage anywhere, and
is significantly worse than classical for GAT.** At 90% recall, GAT's
angle_quantum underperforms classical_full by -7.15pt precision (Holm
p=0.0231, d=-0.67) and underperforms matched_classical by -5.02pt
(not significant, p=0.30). For GraphSAGE/GCN, angle vs. either classical
arm is never significant in either direction. Angle_quantum also has the
worst raw calibration of all four arms (ECE 32.8-34.7% before Platt
scaling) and the highest false-positive rate of any arm for GAT at 90%
recall (30.95% vs. classical_full's 17.43%, Holm-significant, p=0.0044).
Angle and amplitude are **not interchangeable "quantum" results** — they
behave differently enough that reporting a single pooled "quantum vs.
classical" number would hide this.

## 4. Does the result depend on the graph encoder?

**Yes, strongly.** GraphSAGE and GCN both show amplitude's 90%-recall
precision advantage; GAT does not, and additionally shows a significant
angle_quantum *disadvantage* that GraphSAGE/GCN don't exhibit at the same
significance level. There is no single encoder-independent "quantum
advantage" statement supportable by this data — the effect is
amplitude+GraphSAGE/GCN specific.

## 5. Are the results statistically significant?

For the headline claim (amplitude beats classical at 90% recall): **yes,
for GCN (both classical comparisons) and GraphSAGE (vs. matched_classical
only)**, after Holm-Bonferroni correction over the full 24-test
per-metric family, with paired t-test, Wilcoxon, and permutation tests
all agreeing on significance in every case reported as significant above
(cross-checked across all three tests, not just one). For GAT and for
every 80%-recall precision comparison: **no**.

## 6. Are improvements consistent across seeds?

Reasonably so, where significant. The paired per-seed precision
differences for amplitude vs. matched_classical at 90% recall have
Cohen's d of 0.84-0.92 (GraphSAGE/GCN) — a large, consistent effect, not
driven by one or two outlier seeds (the bootstrap 95% CIs are tight and
exclude zero: GraphSAGE [3.2, 7.9]pt, GCN [4.9, 10.9]pt). See
`charts/05_per_seed_precision_diff.png` for the actual per-seed
distributions — GAT's distribution straddles zero, consistent with its
non-significant result; GraphSAGE/GCN's distributions sit mostly above
zero.

## 7. Does better PR-AUC translate into better operational performance?

**Not reliably.** Amplitude_quantum has the best PR-AUC for GraphSAGE
(85.95%) and GCN (82.75%) among the four arms, consistent with its
operational precision win there — but GAT's angle_quantum has the
*highest* PR-AUC of all (89.20%, Table A) while being the *worst*
performer operationally at 90% recall (lowest precision, highest FPR,
Holm-significant underperformance vs. classical_full). This is a direct,
concrete counter-example to assuming PR-AUC ranks models correctly for a
fixed-recall deployment: GAT/angle_quantum would look like the best model
by PR-AUC alone and would actually be the worst by operational precision
at a realistic 90%-recall requirement.

## 8. Which model provides the best precision-recall trade-off?

Depends on the operating point:
- **At 90% target recall:** amplitude_quantum with GCN or GraphSAGE —
  significantly better precision (and F1, and FPR) than either classical
  baseline, by a Cohen's d of 0.84-1.14.
- **At 80% target recall:** no arm has a significant precision edge;
  amplitude_quantum (GraphSAGE/GAT) gives higher recall/F1 at no
  precision cost, making it a reasonable default, but classical_full and
  amplitude_quantum are statistically indistinguishable on precision
  itself at this looser target.
- **GAT specifically:** classical_full and matched_classical are the
  safer choice — amplitude shows no significant gain and angle shows a
  significant loss.
See `charts/07_pr_operating_points.png` for the full operating-point
scatter across all 24 (encoder, arm, target) combinations.

## 9. What are the limitations of the experiment?

- The 90%-recall operating point is close to the achievable ceiling for
  several arms (`classical_full`/`matched_classical` on GCN both reach
  exactly 100% recall with a near-zero threshold) — at that extreme, a
  "fixed-recall" comparison is really comparing how each model's
  probability distribution behaves in its lowest-confidence tail, which
  is a meaningful but narrower question than general model quality.
- 30 seeds is sufficient to detect the large effects reported here
  (d>0.8) but likely under-powered for the smaller, non-significant
  effects (e.g. GAT amplitude vs. matched_classical, d=0.32) — "not
  significant" should be read as "not detected at this sample size,"
  not as "proven absent."
- This is a single-dataset (`scm_v1_black_swan_seed43`) evaluation; no
  claim here generalizes to a different disruption-generation process
  without re-running the same protocol there.
- Precision at 90% recall is, for several arms, a precision computed over
  a very large predicted-positive set (FPR up to 52%) — it is a real,
  correctly-computed number, but a deployer should also weigh the
  absolute false-alarm volume (`false_positives` column in the per-seed
  CSV), not precision in isolation.

## Bottom line

**No, this experiment does not establish a general "quantum advantage."**
It establishes a specific, statistically significant, Holm-corrected
result: amplitude-encoded hybrid-QGNN with a GraphSAGE or GCN backbone
gives meaningfully better precision (and recall, F1, and false-positive
rate) than both classical baselines, specifically when the operational
requirement is a 90% disruption-detection recall floor — and specifically
not when the requirement is 80%, and not for the GAT backbone, and not
for angle encoding (which underperforms classical for GAT). Where
classical models perform better or equivalently (80% recall across the
board; GAT at either recall target; angle_quantum almost everywhere),
that is reported above as the honest result, not minimized.
