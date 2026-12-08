# Experiment Report -- Phase 08: Quantum Advantage Validation

Filled per `prompts/templates/EXPERIMENT_REPORT_TEMPLATE.md`. Scope approved by
the user: Workstreams B and C, plus the five-seed GraphSAGE primary rerun
(Option B), using the existing Phase 06 configuration. No new
architectures, datasets, or hyperparameter tuning were introduced.

## Experiment ID

PHASE08-QUANTUM-ADVANTAGE-VALIDATION

## Research Phase

08 (of the extended 00-15 roadmap; Phases 00-07 complete prior to this).

## Git Commit Hash

Base: `d9f6fdd` (tip of `qgnn-gcn-gat-extnesion` at the start of this
phase). This phase's own commit follows in the repository log.

## Research Hypothesis

None pre-registered with a new direction -- this phase independently
validates an existing claim (the n=30 GAT primary-split quantum advantage)
and extends the evidence base (GraphSAGE's primary classical-vs-quantum
pair, previously unconfirmed under the determinism fix) without
introducing a new hypothesis.

## Workstream A: Provenance audit

**Repository state**: clean working tree, `qgnn-gcn-gat-extnesion`, no
uncommitted changes at phase start.

**n=30 GAT experiment, fully audited**:
- 30 matched-classical-control run directories + 30 quantum run
  directories, all with complete artifacts (`metrics.json`, `config.yaml`,
  `predictions.csv`, `run_metadata.json`) -- 0 missing across 60
  directories.
- **Identical base config** across all 60 runs: `dataset_id=scm_v1_black_swan_seed43`,
  `split.strategy=temporal`, `model.name=gat`, `hidden_dim=128`,
  `num_heads=4`.
- **Identical quantum circuit config** across all 30 quantum runs: 6
  qubits, 2 variational layers, `strongly_entangling` ansatz,
  `default.qubit` backend, identical encoding string.
- **Checkpoint pairing verified**: for every one of the 30 seeds, the
  classical-control and quantum run share the exact same frozen GAT
  encoder checkpoint (`encoder_checkpoint.json` byte-identical) -- 0/30
  mismatches.
- No duplicate or ambiguous per-seed matches found.

**Missing evidence identified and addressed this phase**: GraphSAGE's
primary-split classical-vs-quantum pair existed only as a historical,
pre-determinism-fix artifact
(`experiments/qgnn_v4/20260914T142*_primary_{matched_classical,quantum}_seed{42-46}`)
-- the same calendar date as the severity-split batch Phase 01/06 found to
be a non-determinism artifact. This phase reran it (see below).

## Experimental Design

- Independent variable: quantum vs. matched-capacity classical head, per
  encoder, primary/temporal split.
- Controlled variables: dataset, split, frozen encoder weights (same
  checkpoint for both arms of a pair), quantum circuit configuration,
  threshold policy.
- Baseline: the matched-capacity classical control (`arm_a` in every
  comparison below); quantum head is `arm_b`.
- Evaluation metric: PR-AUC (matching the master prompt's own primary
  tables; ROC-AUC/F1/etc. already tabulated in `docs/results/GAT_GCN_FINAL_RESULTS.md`
  Section 6 and not recomputed here).

## GraphSAGE primary rerun (Option B)

Command executed, using the existing Phase 06 configuration unchanged
(`configs/qgnn_v4.yaml`, default `hetero_graphsage` encoder):

```
python scripts/run_qgnn_v4_experiment.py --config configs/qgnn_v4.yaml --tag primary_phase08_rerun --seeds 42,43,44,45,46
```

**Result: exact match to the historical 2026-09-14 batch, every seed, both arms.**

| Seed | Historical classical PR-AUC | Rerun classical PR-AUC | Exact | Historical quantum PR-AUC | Rerun quantum PR-AUC | Exact |
|---:|---:|---:|---|---:|---:|---|
| 42 | 0.7748794082 | 0.7748794082 | Yes | 0.9615275678 | 0.9615275678 | Yes |
| 43 | 0.6818991193 | 0.6818991193 | Yes | 0.5695804858 | 0.5695804858 | Yes |
| 44 | 0.8715889718 | 0.8715889718 | Yes | 0.9265808993 | 0.9265808993 | Yes |
| 45 | 0.8218229154 | 0.8218229154 | Yes | 0.8203016515 | 0.8203016515 | Yes |
| 46 | 0.8294783774 | 0.8294783774 | Yes | 0.8860619685 | 0.8860619685 | Yes |

**Interpretation**: unlike the severity-split batch from the same date
(which Phase 01/06 found corrupted by non-determinism), this specific
primary-split classical-vs-quantum pair was **never actually affected** by
that bug -- it reproduces exactly under the current determinism-fixed code.
This closes the evidence gap identified in the Phase 08 plan: GraphSAGE's
primary classical-vs-quantum pair is now independently confirmed, not
merely historical.

## Workstream B: Statistical validation

Computed via `scripts/run_phase08_quantum_advantage_validation.py`, which
imports Phase 04's `FAMILIES` declaration directly (not copy-pasted) for
the GAT/GCN 5-seed and GAT n=30 comparisons, and adds the newly-confirmed
GraphSAGE 5-seed comparison as an explicitly separate, standalone analysis
(see "Family treatment" below). Full table:
`experiments/phase08/phase08_statistical_validation.csv`.

| Comparison | n | Mean diff (b-a) | Median diff | Effect size | Raw p (t-test) | 95% CI (bootstrap) | Jackknife max deviation | Sign flips on LOO? |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| GAT (primary, 5-seed) | 5 | +0.0258 | +0.0362 | g=0.38 | 0.346 | [-0.018, 0.066] | 0.0196 | No |
| GCN (primary, 5-seed) | 5 | -0.0007 | -0.0577 | g=-0.01 | 0.988 | [-0.080, 0.078] | 0.0312 | **Yes** (seed 44) |
| GAT (primary, n=30) | 30 | +0.0445 | +0.0442 | d=0.71 | 0.0005 | [0.022, 0.066] | 0.0062 | No |
| GraphSAGE (primary, 5-seed) [NEW] | 5 | +0.0369 | +0.0550 | g=0.27 | 0.489 | [-0.045, 0.123] | 0.0374 | **Yes** (seed 42) |

**Mean vs. median divergence**: GCN's mean difference (-0.0007, near zero)
and median difference (-0.0577, a sizeable negative shift) point in
different directions -- a sign that the mean is not a robust summary for
this comparison at n=5. GraphSAGE's mean (+0.037) and median (+0.055)
agree in sign but differ substantially in magnitude.

**Outlier sensitivity (jackknife leave-one-out)**: both GCN's and
GraphSAGE's 5-seed comparisons **flip sign** when their single most
influential seed is removed (GCN: seed 44; GraphSAGE: seed 42) -- neither
comparison's already-weak raw p-value (0.988, 0.489) should be read as a
stable null result; it is a result that is itself unstable to a single
seed. GAT's 5-seed comparison and the n=30 extension do **not** flip sign
under the same check -- the n=30 result in particular is remarkably stable
(max jackknife deviation 0.006, an order of magnitude smaller than the
5-seed comparisons' deviations of 0.02-0.04).

**Family treatment (explicit, declared before interpreting results)**:
Phase 04's Family A correction (GAT PR-AUC/ROC-AUC, GCN PR-AUC/ROC-AUC,
Holm-adjusted) is **not retroactively modified** by this phase -- that
artifact (`experiments/significance/phase04_significance_tests.csv`)
stands exactly as Phase 04 computed it. The GraphSAGE comparison is new
evidence Phase 04 never had access to; it is reported here as its own,
family-size-1 standalone test (Holm/Bonferroni trivially equal to its raw
p=0.489). A future phase could explicitly redeclare a 3-member "primary
classical-vs-quantum" family (GAT, GCN, GraphSAGE) and recorrect jointly
-- that is a new decision for a future phase, not made here, to preserve
Phase 04's artifact integrity per this phase's own scope constraints.

## Workstream C: Encoder-head interaction

**3 (encoder) x 2 (head) PR-AUC grid, primary split:**

| Encoder | Classical control (mean +/- std) | Classical (median, IQR) | Quantum (mean +/- std) | Quantum (median, IQR) |
|---|---:|---:|---:|---:|
| GraphSAGE | 0.7959 +/- 0.0648 | 0.8218, IQR 0.0546 | 0.8328 +/- 0.1397 | 0.8861, IQR 0.1063 |
| GAT | 0.8828 +/- 0.0103 | 0.8762, IQR 0.0135 | 0.9086 +/- 0.0410 | 0.9252, IQR 0.0706 |
| GCN | 0.8182 +/- 0.0339 | 0.8195, IQR 0.0359 | 0.8174 +/- 0.0800 | 0.8075, IQR 0.1220 |

**Explicit qualification, as directed**: this grid is **not** evidence of
a statistically established encoder-by-head interaction effect. It is
three separate pairwise classical-vs-quantum comparisons (Workstream B
above), one per encoder, each independently tested at n=5 (n=30 for GAT's
extension). No interaction term was fit, no omnibus test (e.g. two-way
ANOVA treating encoder and head as crossed factors) was run, and no joint
model compares all three encoders' classical-vs-quantum gaps against each
other statistically. **Any statement of the form "the quantum head's
effectiveness depends on encoder architecture" would be a causal/
interaction claim this analysis does not support** -- the data only
support the narrower, already-qualified statement that GAT's quantum head
shows a significant, stable advantage at n=30 (and a non-significant,
stable-direction advantage at n=5), while GCN's and GraphSAGE's 5-seed
comparisons show no significant difference and are themselves unstable to
single-seed removal.

## Results summary (mean, std, CI, test, effect size, cost)

See the table in Workstream B. Computational cost: GraphSAGE rerun, 5
seeds, ~3 minutes total wall-clock (comparable to Phase 06's reruns); all
other computation is CPU-only statistics on existing artifacts, seconds
each.

## Interpretation

**What was observed**: the n=30 GAT result remains the single most robust
quantum-vs-classical finding in this extension -- significant after
correction (Phase 04), medium-large effect size (Phase 05), and now also
the most stable under outlier-sensitivity analysis (Phase 08). GraphSAGE's
primary classical-vs-quantum pair, previously only historical, is now
independently confirmed exact-reproducible, but its 5-seed comparison
itself remains non-significant and sign-unstable under jackknife.

**What the evidence supports**: a narrow, GAT-specific, n=30-dependent
quantum advantage on the primary split. Robustness evidence (jackknife
stability) for the n=30 result specifically.

**What the evidence does not support**: any general claim that quantum
heads outperform classical ones across encoders; any claim of an
encoder-by-head interaction effect (not tested); any claim that GCN's or
GraphSAGE's near-zero/small mean differences at n=5 are stable null
results (both flip sign under single-seed removal).

**Limitations**: n=5 jackknife leave-one-out removes 20% of the sample
per fold -- inherently coarse, consistent with Phase 05's own
documented n=5 bootstrap-CI limitation. The GraphSAGE rerun reuses Phase
06's exact configuration and checkpoints; it does not independently
re-verify the quantum circuit's own numerical behavior (that is Phase
13's scope).

**What should be investigated next**: per the approved scope, nothing
further in this phase -- Phase 09 (early disruption detection) is next in
the roadmap, pending separate approval.

## Findings labeling

- GraphSAGE primary rerun result: **reproduced** (exact match to the
  2026-09-14 historical batch, now independently confirmed under the
  determinism-fixed code).
- n=30 GAT statistics (mean/std/p-values): **reproduced** (Phase 04/05's
  own artifacts, pulled not recomputed).
- Median/IQR and jackknife outlier-sensitivity for all four comparisons:
  **newly generated**, this phase.
- GAT/GCN 5-seed mean/std/p-values: **reproduced** (Phase 04's artifacts).

## Artifact References

- `experiments/qgnn_v4/202611*_primary_phase08_rerun_{matched_classical,quantum}_seed<N>/{metrics,config,run_metadata}.json`
- `experiments/qgnn_v4/20260914T142*_primary_{matched_classical,quantum}_seed<N>/metrics.json` (historical comparison target)
- `experiments/phase08/phase08_statistical_validation.csv`
- `src/scm_dataset/modeling/effect_size.py` (median_iqr, paired_median_iqr, jackknife_mean_diff_sensitivity -- new this phase)
- `scripts/run_phase08_quantum_advantage_validation.py`
- `experiments/significance/phase04_significance_tests.csv`, `experiments/effect_sizes/phase05_effect_sizes.csv` (reused, unmodified)
