# QGNN Research Validation: Consolidated Limitations

Stage 6 deliverable. Consolidates every limitation flagged across
Stages 0-5 of the QGNN Research Validation master prompt into one
place, organized by theme rather than by stage, so a reader does not
need to cross-reference five separate reports to understand what this
validation effort does and does not establish.

## 1. Dataset and temporal scope

- **Single dataset instance, no genuinely later held-out period.** The
  benchmark (`scm_v1_black_swan_seed43`) has exactly 104 time periods
  (t=0-103); the primary split's own test window already uses the last
  16 (t=88-103). Stage 5's rolling-origin windows are both *earlier*
  than the primary split, not later — there is no data beyond t=103 to
  test against, and the master prompt explicitly forbids inventing any
  (Q10, Stage 5 Section 1).
- **Rolling-origin windows confound "different time period" with "less
  training data."** Any earlier-cutoff window necessarily has less
  preceding history available, so Stage 5 cannot isolate whether the
  amplitude advantage is primary-split-specific or merely requires more
  training data than either rolling window provides, regardless of
  which period that data comes from.
- **Stage 5 is underpowered by an explicit, approved scope decision.**
  n=5 seeds per rolling split (vs. n=30 elsewhere), because GAT's
  estimated cost at 30 seeds x 2 splits was 4+ hours; GAT's actual
  rolling-split training was much faster than the estimate used to make
  that decision (~35-58s/seed, not ~22min/seed) — not re-run at a larger
  seed count after the fact, since the reduced-seed protocol was
  already approved and executed before this was discovered. All 12
  within-window statistical comparisons in Stage 5 are consequently
  non-significant (Holm-adjusted p >= 0.75 for all) — this must be read
  as "not detected at n=5," never as "no effect."

## 2. Encoder-level inconsistency

- **GCN is the encoder most likely to fail to replicate an effect found
  in GraphSAGE and GAT.** GCN does not show a significant amplitude
  advantage over `classical_full` (Q2), shows it only at the closer of
  two nonlinear-control configurations (Q4), and is the only encoder
  where angle encoding's advantage over its own matched nonlinear
  control reverses sign (Q4). No single mechanistic explanation for
  this pattern was tested in this validation effort; it is reported as
  an open empirical observation, not causally explained.
- No comparison in this validation effort is significant for all three
  encoders except amplitude vs. matched_classical (Q3) — every other
  comparison has at least one encoder where it is not significant, so
  "the hybrid-quantum approach helps" should always be read with the
  specific comparison and encoder attached, never as a blanket claim.

## 3. Parameter matching is close, never exact

- Quantum-circuit parameter counts (796 for amplitude, 817 for angle)
  cannot be matched exactly by an integer-hidden-dimension nonlinear
  MLP. The two nonlinear configs tested for amplitude (`nonlinear3_h1`:
  791, `nonlinear3_h2`: 801) bracket the target from both sides; the
  single config tested for angle (`nonlinear6_h2`: 813) is 4 params
  short. All three are within 1% of their respective targets, but none
  is identical — reported transparently (`PARAMETER_COUNT_REPORT.csv`)
  rather than treated as a perfect control.
- `matched_classical` (781 params) has strictly fewer parameters than
  either quantum circuit (796/817) and uses no core-layer parameters at
  all (`core_type=relu_no_params`) — it is a capacity *floor*, not a
  parameter-matched control; Q3's strong result compares amplitude
  against this floor, not against the closer nonlinear controls used in
  Q4.

## 4. Encoding scope

- **Basis encoding is excluded from this entire validation effort.**
  The Quantum Encoding extension (prior master prompt) documented a
  zero-gradient bug in the reduce layer for basis encoding
  (sign-threshold quantization has zero gradient almost everywhere);
  this was never fixed, and basis encoding's PR-AUC in that extension
  (0.34-0.53, far below angle/amplitude) reflects this bug, not a fair
  comparison. Explicitly deferred, per that master prompt's own
  instruction, and never revisited here.
- Only two encoding strategies (angle, amplitude) are compared across
  all six tables; no other encoding scheme (e.g. IQP, data re-uploading)
  was implemented or evaluated.

## 5. Resource/cost findings are encoding- and qubit-count-specific, not general

- Stage 4's controlled-qubit-budget experiment (Q8, Q9, Q11) is the
  clearest reminder in this report that a resource-efficiency
  conclusion observed at one configuration (native 3-qubit amplitude
  vs. native 6-qubit angle) does not generalize to a different
  configuration (6-qubit amplitude) without being tested directly — it
  reverses completely. No other qubit-count variant (e.g. a 9- or
  12-qubit angle circuit) was tested; the controlled comparison is
  limited to the one pairing this stage's research question required.
- All execution-cost findings (Table E) are backend-benchmarking
  results from Phases 13-15 of the earlier, separate extended roadmap,
  not from a new Stage-6 computation — included here as background
  context for the "no quantum-advantage claim" statement, not as a
  Stage-5/Stage-6 original finding.

## 6. No quantum hardware, no computational-advantage claim

- Every quantum circuit in this project, across every stage, runs as a
  classical simulation (`default.qubit`+backprop, confirmed the
  fastest practical backend across Phases 13-15) — never on real
  quantum hardware. Qubit counts (3-6) are far below any regime where
  classical simulation becomes intractable, so nothing in this
  validation effort should be read as evidence of quantum computational
  advantage; it is a predictive-modeling and representation-quality
  comparison between a quantum-inspired circuit ansatz and classical
  controls, at a small, simulable scale.
- GPU/CUDA-Q backends were benchmarked and found slower or infeasible
  for every workload tested (Table E) — this project's own benchmarking
  effort, not a general claim about all quantum hardware or all
  simulators.

## 7. Statistical methodology

- All significance tests are Holm-Bonferroni-corrected strictly within
  their own comparison family (Stage 1's own 9, Stage 2's own 9, Stage
  5's own 12) — never pooled across stages or against a shared
  correction, consistent with this project's standing convention. A
  reader combining p-values across stages should not re-correct them as
  if they were one family; they already represent distinct, deliberate
  families.
- Effect sizes (Cohen's d) are reported for every comparison regardless
  of significance, per the master prompt's own requirement to report
  effect sizes alongside p-values, not only when "significant."
- The paired permutation test used throughout (`paired_permutation_test`,
  `qgnn_research_validation/statistics.py`) was validated against a
  hand-derived n=2 exhaustive-permutation example before being applied
  to any real data (Stage 1); no further external validation (e.g.
  against a published reference implementation) was performed.

## 8. Representation-analysis scope

- Stage 3's silhouette-score and perturbation-sensitivity analyses
  compare angle vs. amplitude only; `classical_full` and
  `matched_classical` have no analogous "quantum expectation value"
  representation to extract, so Table C's comparison is necessarily
  quantum-vs-quantum, not quantum-vs-classical, on the representation
  dimension.
- The linear-probe test ROC-AUC is very close to the final head's own
  test ROC-AUC for every (encoder, arm) combination (gap 0.0008-0.017) —
  this indicates most of the discriminative signal is already present
  in the raw quantum expectation values before the final linear layer,
  but was not followed up with an ablation removing the final layer
  entirely (out of scope for this validation effort).
