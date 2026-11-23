# GAT/GCN Extension: Final Consolidated Results

Consolidates Phases 00-06 of `prompts/phases/` into one paper-ready
results document, per `prompts/phases/07_RESULTS_CONSOLIDATION.md`. Every
number below is cited to a specific source artifact; every citation was
re-opened and checked against this document during the cross-reference
check in `docs/results/PHASE_07_SIGNOFF.md`, not restated from memory.
Historical figures are always labeled **[historical]**; everything else
is **[reproduced]** -- generated or regenerated during this extension
(2026-10-29 through 2026-11-07) under the Phase 4a-v1 determinism fix.

## Change log

- **2026-11-07**: Initial consolidation (Phase 07), covering Phases 00-06.
- **2026-11-16**: Added full primary-split ROC-AUC/Brier/ECE to Sections
  4-6 (previously left as "not re-extracted").
- **2026-11-16 (Phase 08)**: GraphSAGE's primary-split classical-vs-quantum
  pair, previously historical-only, independently reconfirmed (exact
  match under the determinism fix -- see
  `docs/results/PHASE_08_QUANTUM_ADVANTAGE_VALIDATION_REPORT.md`). Added
  median/IQR and jackknife outlier-sensitivity analysis for all four
  classical-vs-quantum primary comparisons (GAT 5-seed, GCN 5-seed, GAT
  n=30, GraphSAGE 5-seed [new]) -- see Section 17 below. Phase 04's
  original Family A correction is **not** retroactively modified; the new
  GraphSAGE comparison is reported standalone, per Phase 08's sign-off.
- **2026-11-16 (Phase 09, closed)**: diagnosed the fresh-onset/severity-OOD
  detection failure down to the event level (this dataset's 6 total
  events) -- see Section 18 below and
  `docs/results/PHASE_09_EARLY_WARNING_REPORT.md`. Closed with a
  negative/explanatory finding; Workstreams B (horizon variation) and C
  (loss-function variation) were explicitly **not** run, and no claim is
  made about their effect either way -- only that the evidence gathered
  does not justify running them at this time.
- **2026-11-16 (Phase 10)**: embedding-level analysis found severity/OOD
  test-time class separability roughly 2.3-2.7x lower than train-time
  (not observed under the primary split), and found a primary-trained
  frozen encoder's embeddings transfer substantially higher severity-test
  PR-AUC (via a freshly severity-train-fit probe) than the severity-
  trained encoder's own embeddings -- see Section 19 below and
  `docs/results/PHASE_10_REPRESENTATION_ANALYSIS_REPORT.md`. A confirmed
  16.2% time-window overlap between primary-train and severity-test is
  disclosed; the transfer finding persists after excluding it. No causal
  claim is made connecting these observations to the probe-vs-head gap
  (Phase 02).
- **2026-11-16/17 (Phase 11, closed -- Workstreams D, B, and A)**:
  surveyed public supply-chain disruption datasets (no clean external
  match found) and recomputed (not regenerated) seed43's severity-split
  at thresholds 2, 3, and 4 (byte-identical across that range, a real
  property of this dataset's events, not a tested-and-failed
  intervention). Trained GAT/GCN on the already-existing, differently-
  composed `seed44` dataset (20 runs, 2 encoders x 2 splits x 5 seeds):
  **PR-AUC magnitude and the GAT-vs-GCN ranking do not generalize**
  (GCN clearly exceeds GAT on both seed44 splits, reversing seed43's
  pattern), but **the fresh-onset detection failure does generalize**
  (recall ~0 for both encoders on seed44's severity split too). seed43
  and seed44 results are reported separately throughout. Workstream C
  (graph-structure variation) remains deferred. See Section 20 below and
  `docs/results/PHASE_11_GENERALIZATION_REPORT.md`.
- **2026-11-17 (Phase 12)**: extended Phase 03's recalibration to the
  primary split (reusing `recalibration.py` unchanged), computed
  severity-grouped ECE/Brier with group sample counts always reported,
  re-derived Phase 10's cross-split transfer-probe predictions to
  evaluate calibration transfer, and computed Spearman ranking stability
  as three separate, never-combined comparisons (seeds, splits,
  before/after recalibration). Found Platt scaling substantially improves
  calibration without ever degrading ranking (r=1.0 empirically, 220/220
  checks); the quantum-head arm is consistently the least well-calibrated
  and least rank-stable of the three arms examined; transfer probes are
  better calibrated on severity-test than the within-split-trained head
  on the same population; and operational precision@K degrades
  substantially from the primary to the severity split for every encoder
  in both seed43 and seed44. See Section 21 below and
  `docs/results/PHASE_12_CALIBRATION_AND_RISK_PRIORITIZATION.md`.
- **2026-11-17 (Phase 13, closed -- negative/explanatory finding)**:
  validated that `lightning.gpu`+`adjoint` is numerically equivalent to
  this project's actual `default.qubit`+`backprop` quantum-head
  configuration (float64 machine precision), then benchmarked both
  across 4-12 qubits and batch sizes 1-256: GPU simulation via PennyLane's
  `lightning.gpu` was never faster, 1.6x-340x slower throughout, with no
  batching fix available in the installed PennyLane stack. Recommends
  against adopting a GPU-backed device at this project's current circuit
  size; no config was changed. See Section 22 below and
  `docs/results/PHASE_13_PENNYLANE_GPU_REPORT.md`.
- **2026-11-22 (Phase 14, closed -- negative/explanatory finding)**:
  assessed NVIDIA's CUDA-Q (`cudaq` 0.17.0) in an isolated environment
  (never installed into this project's own `.venv`). Found its forward-
  pass per-call overhead lower than PennyLane's `lightning.gpu`, but no
  PyTorch-native adjoint-equivalent gradient method -- an explicitly-
  labeled estimate projects a full training step ~4.4x more expensive
  than even the already-rejected `lightning.gpu`, since its parameter-
  shift-family gradients scale with parameter count. Recommends against
  adopting CUDA-Q; no config changed. See Section 23 below and
  `docs/results/PHASE_14_CUDAQ_TECHNOLOGY_ASSESSMENT.md`.
- **2026-11-22 (Phase 15, closed -- final phase of the extended
  roadmap)**: consolidated Phases 13-14's backend findings into one
  cross-backend table and ran a CUDA-Q internal cross-target numerical
  check (nvidia vs. qpp-cpu agree to ~3e-7). Unified recommendation:
  keep `default.qubit`+`backprop`, confirmed fastest across every
  backend examined across Phases 13-15. No config changed. See Section
  24 below and
  `docs/results/PHASE_15_CROSS_BACKEND_COMPARATIVE_EVALUATION.md`.

## 1. Experimental methodology

This extension adds GAT and GCN encoders to an existing classical-GNN vs.
hybrid-QGNN research program (`docs/results/QGNN_V4_*`), investigating
four research questions:

- **RQ1** (encoder architecture): how do GraphSAGE, GAT, and GCN compare?
- **RQ2** (classical vs. quantum heads): does the relative performance of
  classical and quantum prediction heads change with the encoder?
- **RQ3** (representation quality): do frozen embeddings contain
  predictive information their own downstream heads don't fully exploit?
- **RQ4** (distribution shift): do encoder rankings and head-performance
  differences stay consistent between the primary and severity/OOD
  splits?

Methodology was executed in eight sequential, approval-gated phases
(`prompts/00_REPOSITORY_AUDIT.md`, `prompts/phases/01-07`), each with its
own experiment report, test report, and sign-off document under
`docs/results/`. Every phase reused existing evaluation functions
(`src/scm_dataset/modeling/metrics.py`, `calibration.py`) rather than
reimplementing them, and every new statistical/calibration function
written for Phases 03-05 was independently validated against a
hand-computed or synthetic-ground-truth example before being applied to
real data (see each phase's own test report).

## 2. Dataset and split definitions

Dataset: `scm_v1_black_swan_seed43`
(`data/benchmark/scm_v1_black_swan_seed43/`). Two split strategies used in
this extension, both defined in `src/scm_dataset/benchmark/splits.py`:

- **Temporal (primary) split**: `temporal_split()` -- a pure time
  partition, train on `[0, train_end)`, validation on
  `[train_end, val_end)`, test on `[val_end, horizon)`. No events
  involved. Sample counts: train 18,600 / validation 4,500 / test 3,600
  (`docs/results/QGNN_V4_CLASSICAL_BASELINE.md`'s row-count cross-check,
  re-confirmed by this extension's own run logs).
- **Severity/OOD split**: `severity_split()` -- train on periods where
  the max active event severity is <=3, test on periods where it is >3.
  Sample counts: train 13,200 / validation 2,400 / test 11,100, positive
  rate 0.0736 on test (confirmed identical across every GAT/GCN/GraphSAGE
  severity run in this extension -- `docs/results/PHASE_01_SEVERITY_OOD_EXPERIMENT_REPORT.md`).
  **Independently re-verified, not taken on faith from any prior claim**:
  `tests/test_severity_split_verification.py` reconstructs per-period
  severity from raw `events.csv` and confirms zero mismatches against the
  on-disk `severity_split.csv`, and confirms the severity split is
  genuinely distinct from the temporal split (not a relabeled copy) --
  [reproduced], Phase 01.

## 3. GraphSAGE reference

**[reproduced]** -- Phase 06 traced the historical reference
(`docs/results/QGNN_V4_CLASSICAL_BASELINE.md`) to its exact source run
directories and reproduced it **bit-identically** under the determinism
fix, across all 5 seeds, on both splits (`model.pt` md5 checksum and
PR-AUC/ROC-AUC exact match to 6 decimal places):

| Split | PR-AUC | ROC-AUC |
|---|---:|---:|
| Primary | 0.8070 +/- 0.0655 | 0.9871 +/- 0.0083 |
| Severity/OOD | 0.4487 +/- 0.0131 | 0.7275 +/- 0.0156 |

Source: `docs/results/PHASE_06_GRAPHSAGE_REPRODUCIBILITY_EXPERIMENT_REPORT.md`.

A separate historical severity batch
(`experiments/qgnn_v4/20260928T1554*_hetero_graphsage_severity_seed*`,
PR-AUC 0.8478 for seed 42) is **[historical, discredited]** -- Phase 06
confirmed it does not match the reproducible value for the same
seed/config/dataset and traced it to the same pre-determinism-fix
non-determinism bug documented in `docs/phases/GAT_GCN_EXTENSION_PLAN.md`'s
Phase 4a-v1 section. **It must not be cited as a GraphSAGE reference
anywhere.**

**A note on a separate, unrelated discrepancy**: this prompt library's
originating task quoted a GraphSAGE-Hybrid-Control/Hybrid-QGNN reference
pair that Phase 00's audit found nowhere in the repository (see
`prompts/00_REPOSITORY_AUDIT.md` Section 8 for the exact figures and the
grep that failed to locate them). The closest real artifacts
(`docs/results/QGNN_V2_DEPTH_BENCHMARK.md`'s own, different
"GraphSAGE-Hybrid-Control" figures) come from a **different, older
QGNN-v2-era experiment lineage**, not the "GraphSAGE-Full" baseline this
extension's RQ1-RQ4 comparisons use. That originating reference pair is
**not used as a result or citation anywhere in this document** and
remains unverified -- a distinct, separate, still-open question from the
one Phase 06 resolved above.

## 4. GAT results

**[reproduced]**, Phase 01/06. `HeteroGAT`
(`src/scm_dataset/modeling/gat.py`): `GATConv` per relation,
`add_self_loops=False`, `concat=False`, `residual=True` (added after an
initial run underperformed GraphSAGE -- see `docs/phases/GAT_GCN_EXTENSION_PLAN.md`
Phase 4a-v1/v2). `hidden_dim=128, num_layers=2, dropout=0.20, num_heads=4`.

| Split | Own classical head PR-AUC | ROC-AUC | Brier | ECE |
|---|---:|---:|---:|---:|
| Primary | 0.8809 +/- 0.0216 | 0.9936 +/- 0.0010 | 0.0197 +/- 0.0081 | 0.0221 +/- 0.0109 |
| Severity/OOD | 0.4338 +/- 0.0236 | 0.6972 +/- 0.0306 | 0.0919 +/- 0.0295 | 0.0957 +/- 0.0307 |

GAT's own head is the best-calibrated model in this entire extension on
the primary split (ECE 0.022, roughly half GraphSAGE's reference ECE of
0.049) -- extracted directly from
`experiments/classical_gnn/20261030T0*_gat_seed{42-46}/{metrics,calibration}.json`
for this consolidation, not previously tabulated anywhere.

Source: `docs/results/PHASE_01_SEVERITY_OOD_EXPERIMENT_REPORT.md` (severity), `docs/phases/GAT_GCN_EXTENSION_PLAN.md` Phase 4a-v2 and the primary-split run artifacts above (primary).

## 5. GCN results

**[reproduced]**, Phase 01/06. `HeteroGCN`
(`src/scm_dataset/modeling/gcn.py`): custom `BipartiteGCNConv` (stock
`GCNConv` cannot handle this graph's all-bipartite relations -- confirmed
empirically, documented in `docs/phases/GAT_GCN_EXTENSION_PLAN.md` Phase
2), plus a `lin_root` term (GCN's analog of GAT's `residual=True`).
`hidden_dim=128, num_layers=2, dropout=0.20`.

| Split | Own classical head PR-AUC | ROC-AUC | Brier | ECE |
|---|---:|---:|---:|---:|
| Primary | 0.8268 +/- 0.0474 | 0.9891 +/- 0.0036 | 0.0370 +/- 0.0117 | 0.0439 +/- 0.0141 |
| Severity/OOD | 0.4310 +/- 0.0189 | 0.6685 +/- 0.0112 | 0.0885 +/- 0.0119 | 0.0926 +/- 0.0119 |

Source: `experiments/classical_gnn/20261030T0*_gcn_seed{42-46}/{metrics,calibration}.json` (primary), same as GAT above (severity).

## 6. Primary/temporal split results

**[reproduced]**, Phase 06/extension plan Phase 4a-v2, extracted in full
for this consolidation from
`experiments/classical_gnn/20261030T0*_{gat,gcn}_seed{42-46}/`,
`experiments/classical_gnn/20261107T0*_hetero_graphsage_seed{42-46}/`,
and `experiments/qgnn_v4/20261030T041*_{gat,gcn}_primary_{gat,gcn}_{matched_classical,quantum}_seed{42-46}/`.

### Own classical head, three-way comparison

| Encoder | PR-AUC | ROC-AUC | F1 | Precision | Recall | Brier | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GraphSAGE (confirmed reproducible, Phase 06) | 0.8070+/-0.0655 | 0.9871+/-0.0083 | 0.6771+/-0.0355 | 0.5220+/-0.0421 | 0.9678+/-0.0164 | 0.0418+/-0.0119 | 0.0493+/-0.0103 |
| GAT | **0.8809+/-0.0216** | **0.9936+/-0.0010** | **0.8173+/-0.0695** | 0.7688+/-0.1268 | 0.9025+/-0.0985 | **0.0197+/-0.0081** | **0.0221+/-0.0109** |
| GCN | 0.8268+/-0.0474 | 0.9891+/-0.0036 | 0.7091+/-0.0499 | 0.5604+/-0.0643 | 0.9744+/-0.0153 | 0.0370+/-0.0117 | 0.0439+/-0.0141 |

GAT's own head is both the highest-PR-AUC and the best-calibrated model
of the three on this split -- its ECE is roughly half GraphSAGE's.

### Classical control vs. quantum head, per encoder

| Approach | GAT PR-AUC | GAT ECE | GCN PR-AUC | GCN ECE |
|---|---:|---:|---:|---:|
| Matched-classical control | 0.8828+/-0.0103 | 0.1438+/-0.1387 | 0.8182+/-0.0339 | 0.1496+/-0.0699 |
| Quantum head | **0.9086+/-0.0410** | 0.3651+/-0.0681 | 0.8174+/-0.0800 | 0.3436+/-0.1157 |

Both quantum heads post the highest raw PR-AUC of any arm on this split,
but at a steep, consistent calibration cost (ECE 8-16x their matched
classical controls) and high F1/precision instability (std exceeding half
the mean for both encoders) -- the same classical-vs-quantum calibration
gap Phase 03 addressed for the severity split also holds here, though
Phase 03's correction was only applied to the severity-split runs (Section
9); it was not re-run for these primary-split arms.

Both GAT and GCN numerically exceed GraphSAGE's confirmed reference.
**No significance test supports "GAT beats GraphSAGE" as a statistically
established claim** -- Phase 04's Family D tested "GAT vs GCN" and
"GraphSAGE vs GAT/GCN" pairwise on PR-AUC and found no comparison
significant before or after correction (raw p: 0.149, 0.695, 0.091;
Holm-adjusted: 0.446, 1.000, 0.362 -- see Section 10). Read this section's
numeric ranking as descriptive only.

## 7. Severity/OOD results

**[reproduced]**, Phase 01. Own classical head, matched-capacity
classical control, and quantum head, severity/OOD split, PR-AUC/ROC-AUC
(5 seeds):

| Approach | GAT PR-AUC | GAT ROC-AUC | GCN PR-AUC | GCN ROC-AUC |
|---|---:|---:|---:|---:|
| Own classical head | 0.4338+/-0.0236 | 0.6972+/-0.0306 | 0.4310+/-0.0189 | 0.6685+/-0.0112 |
| Matched-classical control | 0.4387+/-0.0256 | 0.6977+/-0.0316 | 0.4066+/-0.0526 | 0.6650+/-0.0079 |
| Quantum head | 0.4173+/-0.0317 | 0.6455+/-0.0647 | 0.3551+/-0.0753 | 0.6259+/-0.0280 |

Source: `docs/results/PHASE_01_SEVERITY_OOD_EXPERIMENT_REPORT.md`.

**Negative finding, preserved**: fresh-onset recall collapses to ~0 for
both encoders' own heads under severity/OOD (GAT 0.0048+/-0.0095, GCN
exactly 0.0000+/-0.0000 across all 5 seeds) -- both models essentially only
recognize already-ongoing disruptions, not newly emerging ones, under
distribution shift.

Both encoders drop to roughly half their primary-split PR-AUC under
severity/OOD (GAT 0.88->0.43, GCN 0.83->0.43) -- expected for a genuine
distribution shift (confirmed as genuine in Section 2), not a modeling
regression.

## 8. Linear-probe RQ3 results

**[reproduced]**, Phase 02. Simple linear/non-linear probes on frozen
embeddings, compared against the trained heads from Section 7:

| Severity split | Own head | Best probe (linear SVM / random forest) |
|---|---:|---:|
| GAT | 0.4338+/-0.0236 | 0.4549+/-0.0151 (linear SVM) / 0.4626+/-0.0107 (random forest) |
| GCN | 0.4310+/-0.0189 | 0.4538+/-0.0057 (linear SVM) |

Source: `docs/results/PHASE_02_LINEAR_PROBE_RQ3_EXPERIMENT_REPORT.md`.

**RQ3 x RQ4 interaction (the central finding of Phase 02)**: for both
encoders, under severity/OOD, every probe beats every trained head
(classical, matched-control, and quantum) -- replicating the GraphSAGE RQ3
finding (`docs/results/QGNN_V4_PHASE4_RESULTS.md`) across two new
architectures. Under the primary split, the pattern **reverses**: the own
end-to-end head is competitive with (GAT: 0.881 vs. best probe 0.877) or
clearly beats (GCN: 0.827 vs. best probe 0.713) the best probe. The
"probe beats head" phenomenon looks specific to the severity/OOD shift for
these architectures, not a general property of their embeddings. No
feature scaling is used by any probe (inherited unchanged from the
existing diagnostic script); no significance test has been applied to any
probe-vs-head difference.

## 9. Calibration and recalibration

**[reproduced]**, Phase 03. Raw calibration was already measured and
saved per run (`calibration.json`, pre-existing infrastructure); Phase 03
added post-hoc correction (temperature scaling, Platt scaling), fit on
validation predictions only, applied to test:

| | Raw ECE gap (quantum - own head) | Platt-scaled ECE gap |
|---|---:|---:|
| GAT | +0.246 | +0.001 |
| GCN | +0.216 | +0.002 |
| GraphSAGE **[historical, lower confidence -- not reconfirmed under the determinism fix]** | +0.254 | +0.006 |

Source: `docs/results/PHASE_03_CALIBRATION_RECALIBRATION_EXPERIMENT_REPORT.md`.

**Finding**: Platt scaling (2 parameters) nearly closes the entire
classical-vs-quantum calibration gap for all three encoders. Temperature
scaling (1 parameter) is insufficient, leaving a 2-4x residual gap, and
its fit hit the search bound in 18% of the 45 runs processed. **Caveat,
preserved rather than smoothed over**: the quantum heads' fitted Platt
slope is large and highly unstable across seeds (e.g. GAT quantum: mean
68.0, std 84.3 -- std exceeding the mean) -- the correction's average
effect is real, but this should not be read as "the quantum calibration
problem is fully solved."

Two implementation bugs were found and fixed while building this phase's
tooling (a probability-clipping epsilon too coarse for this project's own
real extreme predictions down to ~1e-39, and a sklearn sign-convention
mismatch) -- both are documented and regression-tested in
`tests/test_recalibration.py`, not silently patched.

## 10. Multiple-comparisons correction

**[reproduced]**, Phase 04. Four comparison families, declared before
computing any p-value:

| Family | Scope | n comparisons |
|---|---|---:|
| A | RQ2 classical-vs-quantum, primary split, standard 5-seed | 4 |
| B | RQ2 classical-vs-quantum, severity split, standard 5-seed | 6 |
| C | RQ2 classical-vs-quantum, GAT primary, extended n=30 | 1 |
| D | RQ1 cross-architecture ranking | 4 |

Source: `docs/results/PHASE_04_MULTIPLE_COMPARISONS_EXPERIMENT_REPORT.md`,
full table `experiments/significance/phase04_significance_tests.csv`.

**This phase also resolved a previously-untraceable provenance gap**: an
n=30 GAT classical-vs-quantum comparison reported in
`docs/phases/GAT_GCN_EXTENSION_PLAN.md` (paired t-test p=0.0005, Wilcoxon
p=0.0004) had no committed script producing it. The raw per-seed artifacts
were still on disk; recomputing from them reproduces those exact figures
(now Family C above), resolving the gap with a committed, regression-tested
script rather than restating an unverifiable number.

**Finding**: before correction, 4 of Family B's 6 comparisons had raw
p<0.05 (GCN PR-AUC/ROC-AUC, GraphSAGE-historical PR-AUC/ROC-AUC). After
Holm-Bonferroni correction within the family, only **one** survives:
GraphSAGE's historical ROC-AUC comparison (adjusted p=0.049) -- the
lower-confidence-tier row, not a GAT/GCN result. No comparison in Family A
or D is significant before or after correction. Family C's n=30
comparison remains significant (p=0.0005) -- it is a different sampling
protocol from A/B/D, not folded into their correction, since it tests the
same hypothesis as one Family A row at far higher power (a replication/
extension, not an independent new finding).

## 11. Effect sizes and confidence intervals

**[reproduced]**, Phase 05. Hedges' g (n<20) / Cohen's d (n>=20) and
paired percentile bootstrap 95% CIs (seed-level, never per-example) for
every one of Phase 04's 15 comparisons, reusing its exact families and
pairing judgments (independently re-verified, zero mismatches).

Source: `docs/results/PHASE_05_EFFECT_SIZES_CONFIDENCE_INTERVALS_EXPERIMENT_REPORT.md`,
full table `experiments/effect_sizes/phase05_effect_sizes.csv`.

**Finding**: several Family B comparisons show **large** nominal effect
sizes (Hedges' g from -1.21 to -1.74) that do not survive Phase 04's
correction -- GCN severity PR-AUC/ROC-AUC (g=-1.21/-1.37, corrected
p=0.110/0.094) and GraphSAGE-historical severity PR-AUC (g=-1.13, corrected
p=0.110). Family D's "GAT vs GCN primary" also shows a large effect
(g=-0.79) with a bootstrap CI excluding zero, while its corrected p=0.362
is not significant -- a documented limitation of small-sample (n=5)
bootstrap resampling (only ~126 distinct possible resample means), not
resolved in favor of either reading. **The only comparison where a
substantial effect size and significance surviving correction agree is
Family C's n=30 extension** (Cohen's d=0.71, 95% CI [0.022, 0.066]
excluding zero, corrected p=0.0005).

## 12. Statistical significance

Per the non-negotiables for this phase, **corrected p-values are the
primary reported figures**; raw p-values appear alongside for
transparency, never in their place.

| Comparison | Raw p (t-test) | **Holm-adjusted p** | Effect size (seed-level) |
|---|---:|---:|---:|
| GAT: classical vs quantum (primary) | 0.346 | **1.000** | g=0.38 |
| GCN: classical vs quantum (primary) | 0.988 | **1.000** | g=-0.01 |
| GAT: classical vs quantum (severity) | 0.286 | **0.332** | g=-0.44 |
| GCN: classical vs quantum (severity) | 0.027 | **0.110** | g=-1.21 |
| GraphSAGE-historical: classical vs quantum (severity) | 0.034 / 0.008 | **0.110 / 0.049** | g=-1.13 / -1.74 |
| GAT: classical vs quantum (primary, n=30) | 0.0005 | **0.0005** | d=0.71 |
| GraphSAGE vs GAT (primary) | 0.149 | **0.446** | g=0.64 |
| GAT vs GCN (primary) | 0.091 | **0.362** | g=-0.79 |

Full 15-row table: Sections 10-11 above.

**Only one comparison in this entire extension is both statistically
significant after correction and based on a reproducible, confirmed
reference**: Family C, the n=30 GAT primary-split extension (corrected
p=0.0005, d=0.71). The GraphSAGE-historical severity ROC-AUC comparison
(corrected p=0.049) technically survives correction but rests on an
unconfirmed historical reference (Section 3) -- it should not be given the
same evidentiary weight.

## 13. Comparative discussion

- **RQ1** (encoder ranking): GAT and GCN numerically exceed GraphSAGE's
  confirmed primary-split reference, but no pairwise comparison reaches
  significance after correction (Section 10, Family D) -- this project's
  standard 5-seed protocol is underpowered to make this claim reliably
  (consistent with the pre-study power simulation noted in
  `docs/phases/GAT_GCN_EXTENSION_PLAN.md`, which predicted ~15% power at
  n=5 for an effect of this size).
- **RQ2** (classical vs. quantum): the only comparison with robust
  statistical support for a quantum-vs-classical difference is the
  primary-split, GAT-specific, n=30 extension (quantum higher,
  d=0.71, corrected p=0.0005). Every other classical-vs-quantum comparison
  in this extension -- across both encoders, both splits, standard 5-seed
  protocol -- fails to reach significance after correction, despite some
  showing large nominal effect sizes (Section 11). **This extension does
  not support a general claim that quantum heads outperform classical
  ones**, nor the reverse, beyond the one n=30 result, which is
  GAT-and-primary-split-specific.
- **RQ3** (representation quality): frozen-embedding linear probes beat
  trained downstream heads under severity/OOD, for both GAT and GCN --
  replicating a pattern first seen in GraphSAGE. This did not hold on the
  primary split (Section 8).
- **RQ4** (distribution shift): encoder rankings do NOT stay consistent
  between splits in the sense that mattered for RQ2/RQ3 -- the RQ2
  pattern (classical vs. quantum) and the RQ3 pattern (probe vs. head)
  both differ materially between the primary and severity/OOD splits. The
  RQ1 ranking (GAT > GCN > GraphSAGE numerically) is directionally the
  same on both splits' PR-AUC but, again, not statistically established
  either way.

## 14. Limitations

- Single synthetic dataset (`scm_v1_black_swan_seed43`), single severity
  threshold -- no finding here generalizes to other datasets or cutoffs
  without rerunning.
- The project's standard protocol is 5 seeds; most comparisons in this
  extension are underpowered for the effect sizes observed (Section 11),
  which is exactly why several large nominal effects do not survive
  correction.
- No feature scaling is used in the RQ3 linear-probe comparison (Section
  8) -- inherited from the pre-existing diagnostic script, applied
  identically across encoders.
- The quantum heads' post-hoc calibration correction (Section 9) is
  real on average but has unstable per-seed fitted parameters.
- Bootstrap CIs at n=5 (Section 11) are coarse (only ~126 distinct
  possible resample means) and can disagree with the corresponding
  corrected p-value -- both readings are reported, neither is treated as
  authoritative.
- Fresh-onset recall findings (Section 7) rest on a small subsample
  (n=84 fresh-onset test examples).

## 15. Threats to validity

- **Internal validity**: every split-construction, leakage, and
  reproducibility check across Phases 01-06 passed (see each phase's own
  test report) -- test data was never used for threshold selection, model
  selection, or calibrator fitting in any phase.
- **Construct validity**: "severity/OOD" is one specific, synthetic
  operationalization of distribution shift (severity-banded event
  windows) -- it may not represent other forms of real-world distribution
  shift.
- **Statistical conclusion validity**: addressed directly by Phases 04-05
  -- most raw comparisons in this extension do not survive correction, and
  this is reported as the central finding of those phases, not minimized.
- **External validity**: this is a controlled experimental result on one
  synthetic benchmark's graph structure, feature distributions, and
  label-generation mechanism (consistent with
  `docs/results/QGNN_V4_LIMITATIONS.md`'s own framing) -- it should be
  read as evidence about model behavior on this benchmark, not about
  real-world supply chains or about quantum machine learning in general.

## 16. Final conclusions

1. GAT and GCN are viable classical encoder alternatives to GraphSAGE on
   this benchmark's primary split, with GAT's own classical head
   numerically highest (0.8809 +/- 0.0216 PR-AUC) -- but this ranking is
   not statistically established at the project's standard sample size.
2. Under severity/OOD, GAT, GCN, and GraphSAGE's confirmed reference all
   land within a similar PR-AUC band (0.43-0.45); none of the pairwise
   encoder differences, or the classical-vs-quantum differences, survive
   multiple-comparisons correction on the standard 5-seed protocol.
3. The one comparison in this entire extension with both a substantial
   effect size and statistical significance surviving correction is a
   GAT-specific, primary-split, n=30-seed classical-vs-quantum comparison
   (quantum head higher, d=0.71, corrected p=0.0005) -- a real, narrow,
   well-powered result, not a general claim about quantum advantage.
4. A frozen-embedding linear probe beats the trained downstream head
   under severity/OOD for both GAT and GCN, replicating a GraphSAGE-only
   finding across two new architectures -- but this reverses under the
   primary split, making it a severity/OOD-specific phenomenon, not a
   general property of these encoders.
5. Platt scaling substantially closes the classical-vs-quantum
   calibration gap on average, though the correction itself is unstable
   across seeds for the quantum heads.
6. **No claim of quantum superiority or classical superiority is
   supported by this extension beyond item 3's single, narrow, confirmed
   result.** Every other apparent gap reported in Phases 01-03 should be
   read through the correction and effect-size lens of Phases 04-05, which
   this document has not allowed to be separated from the headline
   numbers.

## 17. Phase 08 addendum: quantum advantage validation

**[reproduced/newly generated]**, Phase 08. Full writeup:
`docs/results/PHASE_08_QUANTUM_ADVANTAGE_VALIDATION_REPORT.md`.

The n=30 GAT provenance audit (Section 10) was independently re-verified:
60 run directories, all complete, one consistent base config, one
consistent quantum-circuit config, and perfect per-seed checkpoint pairing
(0/30 mismatches) across both arms.

**GraphSAGE's primary-split classical-vs-quantum pair is now confirmed,
not merely historical** -- a five-seed rerun using the exact Phase 06
configuration reproduces the 2026-09-14 historical batch exactly, every
seed, both arms (unlike the severity-split batch from the same date,
which Phase 01/06 found corrupted by non-determinism, this primary-split
pair was never actually affected).

### Median/IQR and jackknife outlier-sensitivity (new this phase)

| Comparison | n | Mean diff | Median diff | Effect size | Raw p | Sign flips on leave-one-out? |
|---|---:|---:|---:|---:|---:|---|
| GAT (primary, 5-seed) | 5 | +0.0258 | +0.0362 | g=0.38 | 0.346 | No |
| GCN (primary, 5-seed) | 5 | -0.0007 | **-0.0577** | g=-0.01 | 0.988 | **Yes** (seed 44) |
| GAT (primary, n=30) | 30 | +0.0445 | +0.0442 | d=0.71 | 0.0005 | No |
| GraphSAGE (primary, 5-seed) **[new]** | 5 | +0.0369 | +0.0550 | g=0.27 | 0.489 | **Yes** (seed 42) |

GCN's and GraphSAGE's 5-seed comparisons both flip sign when their single
most influential seed is removed -- their already-non-significant raw
p-values are not stable null results, they are unstable estimates. The
n=30 GAT result is, by contrast, the most stable comparison in this
entire extension under this check (smallest jackknife deviation of any
row). This strengthens, rather than changes, Section 16's conclusion:
the n=30 GAT comparison remains the one quantitatively robust
classical-vs-quantum result in this extension.

**Encoder-head interaction, explicitly qualified**: Workstream C produced
a 3x2 PR-AUC grid (GraphSAGE/GAT/GCN x classical/quantum), but this is
three independent pairwise comparisons, not an interaction test -- no
omnibus or interaction model was fit. **No claim that "the quantum head's
effectiveness depends on encoder architecture" is supported by this
analysis.**

Phase 04's original Family A correction artifact is unmodified by this
addendum; the new GraphSAGE comparison is reported standalone (family
size 1), not merged into that correction, per Phase 08's sign-off.

## 18. Phase 09 addendum: early disruption detection (closed, negative/explanatory finding)

**[newly generated/historical, as labeled]**, Phase 09. Full writeup:
`docs/results/PHASE_09_EARLY_WARNING_REPORT.md`. Phase 09 is **closed**
on this finding -- no horizon-variation or loss-function experiments were
run, and none are planned.

**Dataset composition**: `scm_v1_black_swan_seed43` has exactly 6
generating events. Event-level attribution of every severity-split
test-positive example traces:

- All 360 "caught" positives to `event_2` (geopolitical, severity 2),
  which started at t=46 **during training** and has a 39-period recovery
  tail spanning the entire test window -- recognition of an
  already-trained-on pattern persisting into the test period, not
  detection under distribution shift.
- All 457 "missed" positives (373 already-ongoing + **all 84 fresh-onset**)
  to `event_3`/`event_4`, the only two events whose severity exceeds the
  training threshold (<=3) -- these have no counterpart anywhere in
  training.

**Confidence pattern**: the caught and missed examples' risk
probabilities have **zero overlap** (caught median 0.9997; missed median
1.52e-6) -- a confidently-wrong, not borderline or miscalibrated,
pattern. Workstream D's new operational metrics (precision-at-recall,
recall-at-precision, false-alarms-per-window; `evaluate.py` unmodified)
corroborate this: recall at 50% precision is exactly 0.0 in every seed
examined, both GAT and GCN.

**Why no further experiments were run**: the diagnostic evidence points
to a training-data event-coverage gap (zero representation of the
relevant severity band) as the explanation consistent with what was
observed. **This is not a claim that horizon variation or alternative
loss functions would fail if tested** -- neither was run, and this
document makes no claim about their actual effect either way. The
narrower, evidenced claim is that the gathered evidence does not justify
running those experiments now.

**Critical limitation, carried forward explicitly**: the entire
severity-split test-period outcome traces to 3 of this dataset's 6
events. This is far too small a sample to support any claim beyond this
specific benchmark's specific event instances -- a direct implication for
any future dataset-generation work (Phase 11, if and when approved),
which would need multiple independent events per held-out severity band
before a horizon or loss intervention could be meaningfully tested.

## 19. Phase 10 addendum: representation robustness

**[newly generated/historical, as labeled]**, Phase 10. Full writeup:
`docs/results/PHASE_10_REPRESENTATION_ANALYSIS_REPORT.md`.

**Embedding separability** (new statistic, `normalized_centroid_distance`
-- explicitly not Cohen's d, see the source module's docstring): both GAT
and GCN show test-time class separability roughly 2.3-2.7x lower than
train-time under the severity split (GAT 21.04 train vs. 9.14 test; GCN
20.69 train vs. 7.57 test), while the primary split shows no comparable
drop (GAT 17.84 vs. 18.03; GCN 20.86 vs. 20.19). **Embedding distribution
shift is reported as a separate statistic**: roughly 2x larger under
severity (GAT 1.31, GCN 1.71) than under primary (GAT 0.67, GCN 0.91).

**Representation transfer** (Workstream C): a primary-trained frozen
encoder's embeddings, with new linear probes fit exclusively on
severity-train (leakage-checked: exact row counts confirmed
programmatically), reach severity-test PR-AUC of 0.70-0.80 (GAT) and
0.57-0.67 (GCN) across the three probe types -- substantially higher than
the severity-trained encoder's own embeddings (Phase 02's preserved
baseline: GAT 0.4626, GCN 0.4538). **A confirmed 16.2% time-window
overlap** between primary-train (`t=0-72`) and severity-test (`t=67-103`)
is disclosed; recomputing on only the non-overlapping 83.8% of rows
still shows the elevated pattern (PR-AUC drops by only ~0.02-0.03), so
the finding is not primarily an artifact of that overlap.

**No causal claim**: these observations (lower test-time separability,
larger distribution shift, and better cross-split transfer, all under
severity/OOD specifically) are directionally consistent with each other
and with Section 8's probe-vs-head gap, but Phase 10 ran no controlled
intervention that would establish which, if any, causes another --
reported as a coherent set of descriptive findings, not a causal
mechanism.

## 20. Phase 11 addendum: dataset and generalization robustness (closed -- Workstreams D, B, and A; C deferred)

**[newly generated, as labeled]**, Phase 11. Full writeup:
`docs/results/PHASE_11_GENERALIZATION_REPORT.md`. Workstream C remains
deferred entirely.

**Workstream D (external dataset survey)**: no surveyed public dataset
is a clean, free, graph-structured, real-world dataset with a native
disruption label comparable to this project's `supplier_disrupted`
target. SupplyGraph (arXiv 2401.15299) is the closest structural match
(real, graph-structured) but has no native disruption label and is far
smaller (41 nodes vs. this project's 2,670); the thematically closest
match (an IEEE DataPort supplier-disruption dataset) is tiny and
access-restricted. A prior, undocumented local artifact
(`data/processed/dataco_graph*.pt`) was found and explicitly **not**
treated as prior validation, for lack of any traceable provenance.

**Workstream B (severity-threshold sensitivity)**: recomputed (not
regenerated) `severity_split()` at `train_max_severity` in {2, 3, 4}
against seed43's existing `events.csv`. **The train/test period split is
byte-identical across all three thresholds** -- a direct, provable
consequence of a severity gap in this dataset's 6 events (severities
cluster at {1,2} and {5}; nothing at 3 or 4). Phase 09's root-cause
attribution (360 caught positives to `event_2`, 457 missed to
`event_3`/`event_4`) does not change across this range, because the
split it depends on cannot change across this range -- this is not
evidence that severity-threshold tuning was tried and found ineffective.

**Workstream A (seed44 training, approved and executed)**:
`scm_v1_black_swan_seed44` already exists, fully packaged, with 9 events
(severities {1,2,2,3,3,3,3,3,4}, including a `natural_disaster` type
absent from seed43). Pre-training validation confirmed zero mismatches
reconstructing both of its splits independently. 20 runs (2 encoders x 2
splits x 5 seeds), leakage-checked, using configs identical to seed43's
except `dataset_id`:

| Encoder | Split | seed43 PR-AUC | seed44 PR-AUC | seed44 fresh-onset recall |
|---|---|---:|---:|---:|
| GAT | Primary | 0.8809 +/- 0.0216 | **0.3971 +/- 0.2045** | n/a (no fresh-onset examples in this split) |
| GAT | Severity | 0.4338 +/- 0.0236 | **0.1262 +/- 0.0116** | **0.0000 +/- 0.0000** |
| GCN | Primary | 0.8268 +/- 0.0474 | **0.9243 +/- 0.0639** | n/a |
| GCN | Severity | 0.4310 +/- 0.0189 | **0.1884 +/- 0.0117** | 0.0083 +/- 0.0167 |

**Does not generalize**: PR-AUC magnitude (seed44's severity PR-AUC is
roughly a third of seed43's) and the GAT-vs-GCN ranking (GCN clearly
exceeds GAT on both of seed44's splits -- the reverse of seed43, where
GAT led on both). **Does generalize**: the fresh-onset detection failure
-- recall is ~0 for both encoders on seed44's severity split too, despite
its different, larger event set. **A new, seed44-specific property**:
its primary-split test window contains zero fresh-onset examples at all
(both encoders reach exactly 1.0 recall there, trivially, since every
positive is already-ongoing) -- this split cannot be used to assess
fresh-onset detection on this dataset. Workstream C (graph-structure
variation) remains deferred, a documented decision, not a silent
omission.

## 21. Phase 12 addendum: calibration and risk prioritization

**[newly generated, as labeled]**, Phase 12. Full writeup:
`docs/results/PHASE_12_CALIBRATION_AND_RISK_PRIORITIZATION.md`. Reused
Phases 01/02/03/06/10/11's existing artifacts; no new training,
checkpoint modification, architecture, or dataset.

Four items, each kept to its own table/file per the explicit safeguard
never to blend probability calibration with ranking quality, or
different ranking comparisons with each other:

**1. Primary-split recalibration** (`recalibration.py` reused unchanged):
Platt scaling brings every seed43 arm's primary-split test ECE into a
narrow 0.026-0.046 band (from a raw range of 0.022-0.365), most
dramatically for the quantum-head arm (raw ECE 0.28-0.37 -> 0.026-0.033).
seed44's own-head arms start markedly worse calibrated raw than seed43's
(ECE 0.18-0.24 vs. 0.02-0.04) but close most of the gap after Platt
scaling (down to 0.04-0.05).

**2. Severity-grouped calibration**: each dataset's severity-test window
contains only two distinct severity levels (seed43: 2 and 5; seed44: 3
and 4) -- a direct consequence of the same severity gap Phase 11
Workstream B already established for seed43. Within each dataset,
calibration is similar across its two available groups; no group fell
below the 30-example small-group threshold (smallest group: 1200 rows),
though the roughly 8x group-size imbalance is still noted as a
dataset-composition property, not a model property.

**3. Calibration transfer**: Phase 10's cross-split transfer probes
(frozen primary-trained embeddings + a freshly severity-train-fit
sklearn probe), re-derived to recover row-level predictions never
persisted by Phase 10 itself, are *better calibrated* on severity-test
(ECE 0.038-0.058) than the end-to-end severity-trained GNN head on the
identical population (ECE 0.093-0.098) -- directionally consistent with,
but reported separately from, Phase 10's PR-AUC finding (a different,
ranking-quality property). No causal claim connects the two.

**4. Spearman ranking stability** (three separate comparisons, never
combined): (a) across training seeds, own-head and matched-classical
arms rank suppliers consistently (r=0.85-0.97 mean) while the
quantum-head arm is markedly less stable (r=0.38-0.72 mean, individual
pairs as low as 0.14); (b) across training splits (primary vs. severity,
supplier-level), classical arms show moderate agreement (r=0.63-0.84)
and the quantum-head arm weak agreement (r=0.27-0.50); (c) before/after
recalibration, Spearman r=1.0 for every one of 220 checks -- empirically
confirming recalibration never degrades ranking on any run tested.

**Operational metrics** (precision@K/recall@K, lead time, false alarms;
pre-existing, reused unmodified): precision@5% falls substantially from
the primary to the severity split for every own-head encoder in both
datasets (e.g. seed43 GAT 0.901 -> 0.647; seed44 GAT 0.326 -> 0.120),
quantifying at the ranking-metric level what Phases 01/09 already found
via PR-AUC/recall. Mean warning lead time stays flat at ~4 periods (the
configured horizon) across splits and datasets.

No causal claim connects the quantum-head arm's calibration, cross-seed
ranking-stability, and cross-split ranking-agreement weaknesses to any
specific architectural property -- three separate, directionally
consistent descriptive findings about the same arm. seed44 has no
quantum-head or matched-classical-control arm (no qgnn_v4 pipeline was
run on it in Phase 11), so the quantum-head findings above are
seed43-specific.

## 22. Phase 13 addendum: PennyLane NVIDIA GPU implementation (closed -- negative/explanatory finding)

**[newly generated, as labeled]**, Phase 13. Full writeup:
`docs/results/PHASE_13_PENNYLANE_GPU_REPORT.md`. No existing config,
checkpoint, or model was modified; no training run was executed.

An NVIDIA GeForce RTX 5060 Ti (16 GB) and `pennylane-lightning-gpu` were
already present/installed in this environment. **Numerical equivalence**:
`lightning.gpu`+`adjoint` reproduces this project's actual `default.
qubit`+`backprop` quantum head (`quantum/circuit.py`) to float64 machine
precision across all four supported ansatze (gradient agreement ~1e-15).
**Performance**: benchmarked both across 4-12 qubits and batch sizes
1-256 using the exact circuit builder this project trains with --
`lightning.gpu` was **never faster** than `default.qubit`+`backprop`,
ranging from 1.6x slower (batch=1, 4 qubits) to ~340x slower (batch=256,
4 qubits). Two compounding causes: per-call GPU kernel-launch/transfer
latency exceeds this tiny circuit's CPU cost even with no batching
involved, and the Lightning device family lacks native input-batching
(PennyLane's broadcasting falls back to a serial per-sample loop for
`lightning.qubit`/`lightning.gpu`, confirmed both by this phase's own
near-linear-in-batch-size timing data and by PennyLane community/staff
guidance). **No batching fix available**: the one plugin that
historically supported GPU-resident batched execution
(`default.qubit.torch`) no longer exists in the installed PennyLane
version (0.45.1), confirmed directly.

**Recommendation: do not adopt a GPU-backed PennyLane device for this
project's quantum head at its current circuit size** (6 qubits). The
existing `configs/qgnn_v4.yaml` configuration (`default.qubit`+
`backprop`) remains the fastest validated option and was left unchanged.
This is not a general claim that GPU-accelerated quantum simulation is
never useful -- only that it is not useful for this project's circuit at
its current scale with the currently-installed tooling. A theoretical
crossover point (commonly cited past ~20-25 qubits, where exact
dense-statevector simulation becomes memory/compute-bound) was not
tested, since it is far outside this project's current or planned
circuit size.

## 23. Phase 14 addendum: NVIDIA CUDA-Q technology assessment (closed -- negative/explanatory finding)

**[newly generated, as labeled]**, Phase 14. Full writeup:
`docs/results/PHASE_14_CUDAQ_TECHNOLOGY_ASSESSMENT.md`. `cudaq` was
never installed into this project's own environment; every hands-on
check ran in an isolated, throwaway venv.

**Installation/compatibility**: CUDA-Q (`cudaq` 0.17.0, the successor to
the now-deprecated `cuda-quantum` PyPI package) installs cleanly and its
`nvidia` target runs correctly on this project's GPU (the same RTX 5060
Ti used in Phase 13). **Batching**: its dedicated "Circuit Batching"
feature parallelizes across multiple simulated QPUs/GPUs, not within one
GPU call, and does not apply on this single-GPU machine. **Gradients**:
`cudaq.gradients` exposes only `CentralDifference`, `ForwardDifference`,
and `ParameterShift` -- no PyTorch-native, adjoint-equivalent method, and
no method whose cost is independent of parameter count.

**Forward-pass timing** (measured, after discarding an initial
contaminated run caused by three benchmark processes accidentally
competing for the same GPU): CUDA-Q's GPU per-call overhead at this
project's circuit size is lower than PennyLane's `lightning.gpu`
(~0.6-1.0 ms/call vs. an implied ~11 ms/call, Phase 13). **Gradient-cost
estimate** (explicitly labeled as an estimate, not a measurement -- no
working gradient bridge was built): at this project's actual circuit (42
differentiable parameters), parameter-shift needs 85 circuit evaluations
per sample for one forward+backward step, projecting to ~13.1s for
batch=256 -- **~424x slower than `default.qubit`+`backprop` and ~4.4x
slower than even the already-rejected `lightning.gpu`**. The lower
per-call overhead that looked promising in Section 4 is outweighed by
parameter-shift's scaling with parameter count, which `lightning.gpu`'s
adjoint method does not have.

**Recommendation: do not adopt CUDA-Q for this project.** Combined with
Phase 13's PennyLane finding, this project now has two independently-
evaluated negative findings for GPU-accelerated quantum simulation at
its current circuit scale. No project file was changed by this phase.

## 24. Phase 15 addendum: cross-backend comparative evaluation (closed -- final phase of the extended roadmap)

**[newly generated, as labeled]**, Phase 15. Full writeup:
`docs/results/PHASE_15_CROSS_BACKEND_COMPARATIVE_EVALUATION.md`. No
detailed Phase 15 prompt file exists in this repository; the user
approved reading it as the consolidation phase for Phases 13-14,
mirroring Phase 07's role for Phases 00-06. No project file was modified
by this phase.

**Consolidated table** (read-only merge of Phase 13's and Phase 14's
existing benchmark CSVs, no new heavy benchmarking): at this project's
circuit size (6 qubits, batch=256), measured forward+backward time
ranks `default.qubit`+`backprop` (0.031s) < `lightning.qubit`+
`adjoint` (0.747s) < `lightning.gpu`+`adjoint` (2.95s) < CUDA-Q
`nvidia`+parameter-shift (13.71s, **estimated**, not measured) <
CUDA-Q `qpp-cpu`+parameter-shift (348.18s, **estimated**). Measured and
estimated figures are kept in clearly separate columns throughout, never
blended.

**CUDA-Q internal cross-target check** (new in this phase): CUDA-Q's own
`nvidia` (fp32 cuStateVec GPU) and `qpp-cpu` (CPU) targets agree
numerically to ~3e-7 on this project's actual circuit across 10 random
parameter sets -- consistent with their documented fp32/fp64 precision
difference, confirming CUDA-Q is internally self-consistent even though
it is not being adopted. No full cross-SDK (CUDA-Q vs. PennyLane)
gate-for-gate equivalence check was attempted, since it would require
hand-building a matching ansatz in CUDA-Q's kernel DSL for no
decision-relevant benefit.

**Unified recommendation, closing the Phase 13-15 investigation: keep
the existing `default.qubit`+`backprop` configuration.** This is now
confirmed, not merely assumed, across every PennyLane and CUDA-Q
backend examined in this three-phase sub-arc. No further GPU/quantum-
simulator-backend work is recommended for this project unless its
circuit scale changes substantially or a new SDK emerges with both
native input-batching and a PyTorch-compatible backprop/adjoint-
equivalent gradient method -- neither of which exists in the software
examined here. This closes the extended roadmap (Phases 08-15).

## 25. Addendum: Quantum Encoding, Circuit Costing & Transpilation (separate master prompt, complete)

A separately-approved master prompt (not part of the Phases 00-15
numbering above): isolated amplitude and basis encoding into a new
`quantum_encoding/` module (existing angle encoding retained
unmodified), built a PennyLane-based circuit-costing utility and a new,
additive Qiskit-based transpilation utility (never used to train
anything), and ran the primary-split experiment for all three encoders.
Amplitude encoding (3 qubits) reached comparable or slightly higher
mean PR-AUC than angle encoding (6 qubits) with lower cross-seed
variance, for all three encoders; basis encoding substantially
underperformed both, traced to a confirmed zero-gradient bug in its
hard-threshold quantization (deferred, not fixed). A CPU/GPU execution
matrix, spot-checked by actual execution, found only
(classical=CPU, quantum=CPU) both available and practical;
`lightning.gpu` failed outright for amplitude encoding and did not
complete within 300s for angle/basis. Full writeup:
`docs/results/QUANTUM_ENCODING_CIRCUIT_COSTING_REPORT.md`,
`docs/results/QUANTUM_ENCODING_TEST_REPORT.md`,
`docs/results/QUANTUM_ENCODING_SIGNOFF.md`.

## 26. Addendum: QGNN Research Validation, Statistical Robustness, Quantum Representation Analysis & Temporal Generalization (separate master prompt, complete)

A third, separately-approved master prompt (Stages 0-6): raised the
Quantum Encoding extension's findings to n=30 statistical power, added
parameter-matched classical controls, quantum-representation analysis,
a controlled qubit-budget experiment, and rolling-origin temporal
generalization testing. Key findings: amplitude encoding significantly
outperforms matched-capacity classical controls for all three encoders
(Holm-corrected, Cohen's d 0.57-0.87) but does NOT reliably outperform
angle encoding for any encoder; amplitude's quantum representations are
more separable and more robust to perturbation than angle's for all
three encoders; amplitude's resource efficiency is a consequence of its
smaller NATIVE qubit count, not a general property of the encoding
strategy (a controlled 6-qubit amplitude variant costs 5-8x more gates
than native amplitude, with no PR-AUC benefit); temporal generalization
is inconclusive (n=5, documented power limitation) -- absolute
performance across rolling-origin windows is dominated by training-data
availability, not encoding choice. No quantum computational-advantage
claim is made; every circuit is classically simulated on
`default.qubit`+`backprop`. Full writeup:
`docs/results/qgnn_research_validation/QGNN_FINAL_RESEARCH_VALIDATION_REPORT.md`
(12 research questions, six comparative tables, four-tier evidence
classification), `QGNN_RESEARCH_RESULTS.csv`,
`QGNN_RESEARCH_LIMITATIONS.md`, `QGNN_PAPER_RESULTS_TABLES.md`,
`QGNN_RESEARCH_REPRODUCIBILITY.md` (all in the same directory).

## Cross-reference check

Performed as part of this phase's Step D/E (testing/validation, applied
to this document rather than code, per
`prompts/phases/07_RESULTS_CONSOLIDATION.md`'s own instruction). Full
results in `docs/results/PHASE_07_SIGNOFF.md`. Every number in Sections
3-12 above was re-matched against its cited source file during that
check; the originating task's unverified reference pair (Section 3) is
not cited as a result anywhere in this document. Section 17's figures
were independently cross-checked against
`docs/results/PHASE_08_TEST_REPORT.md` during Phase 08's own validation
step. Section 18's event-level attribution and probability figures were
independently cross-checked against `docs/results/PHASE_09_TEST_REPORT.md`
during Phase 09's own validation step; no horizon/loss claim in Section
18 overstates what was actually tested. Section 19's separability/shift/
transfer figures and the 16.2% overlap-window disclosure were
independently cross-checked against `docs/results/PHASE_10_TEST_REPORT.md`
during Phase 10's own validation step. Section 20's threshold-split
identity claim, seed44 event composition, and seed44 training figures
were independently cross-checked against
`docs/results/PHASE_11_TEST_REPORT.md` during Phase 11's own validation
step; the external-dataset survey's "verified" vs. "potential"
distinction is preserved as stated there.
