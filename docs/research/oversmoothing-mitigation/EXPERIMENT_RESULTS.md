# Experiment Results — Phase 3A/3B Pilot (Residual GraphSAGE)

**Status: COMPLETED PILOT, single seed (42).** Not yet a multi-seed
controlled study — see `LIMITATIONS.md` and `STATISTICAL_ANALYSIS.md`.
All numbers below are read directly from
`experiments/oversmoothing_mitigation/pilot_comparison_table.csv` (and the
per-config JSON reports in the same directory), generated after the
`layerwise_encode` bug fix described in `PHASE3_METHODOLOGY.md`.

## Representation collapse: untrained (fixed random init, seed 42)

| Arch | L=2 rank | L=3 rank | L=4 rank | L=6 rank |
|---|---|---|---|---|
| GraphSAGE (baseline) | 15.37 | 4.92 | 2.74 | 1.42 |
| GraphSAGE + Residual | **21.46** | **21.37** | **20.91** | **19.53** |

(rank = effective rank at the final conv layer, max possible ≈32 for
hidden_dim=32.) **The residual connection essentially stops untrained
collapse from happening at all** within this depth range — baseline falls
by 91% from L=2 to L=6; residual falls by only 9%.

## Representation collapse: after training (15-epoch budget)

| Arch | L=2 rank | L=3 rank | L=4 rank | L=6 rank |
|---|---|---|---|---|
| GraphSAGE (baseline) | 4.40 | 2.14 | 1.85 | 1.77 |
| GraphSAGE + Residual | **11.26** | **8.65** | **7.53** | **4.22** |

Training compresses rank for both (expected — the classifier head pulls
representations toward whatever structure best predicts the label,
which is lower-dimensional than "maximally diverse"), but residual
preserves 2.4×–4.0× more representational capacity than baseline at
every depth tested.

## Predictive performance (test split, never used for model selection)

| Arch | L=2 PR-AUC | L=3 PR-AUC | L=4 PR-AUC | L=6 PR-AUC |
|---|---|---|---|---|
| GraphSAGE (baseline) | 0.600 | 0.752 | 0.624 | 0.623 |
| GraphSAGE + Residual | **0.661** | **0.837** | **0.874** | **0.872** |

| Arch | L=2 ROC-AUC | L=4 ROC-AUC | L=6 ROC-AUC |
|---|---|---|---|
| GraphSAGE (baseline) | 0.952 | 0.977 | 0.977 |
| GraphSAGE + Residual | 0.963 | **0.993** | **0.995** |

**Residual wins at every depth on both metrics**, and the margin *widens*
with depth: at L=4, test PR-AUC is 0.874 vs 0.624 (+40%); at L=6, 0.872
vs 0.623 (+40%). Baseline's best result in this budget is at L=3 (0.752)
— it does not benefit from going deeper. Residual's PR-AUC keeps
improving with depth through L=4 and holds at L=6 (0.874 → 0.872, not a
further increase, but no collapse either).

## Training stability

- Baseline at L=4 hit early stopping at epoch 7 (`stopped_early=True`) —
  the only early-stopping trigger among all 8 configs, and its worst
  validation PR-AUC (0.616) of the four depths. This could be a real
  architectural instability (deep plain GraphSAGE's training destabilizing)
  or single-seed noise — **cannot be distinguished with n=1**.
- Validation loss rose while training loss fell in every config (see
  per-depth `*_training_history.csv` files) — consistent with the short,
  non-early-stopping-triggered 15-epoch budget not being long enough for
  several configs to find their true best-validation epoch before the
  budget ran out; `best_epoch=15` (the last epoch) in 6 of 8 configs
  suggests the search was still improving when the budget ended.

## Parameter budget (confound check)

Residual adds **zero** learnable parameters versus baseline at every
depth (82,625 / 120,065 / 157,505 / 232,385 — identical between
architectures at matching depth) — the comparison above is not confounded
by model capacity.

## Honest reading of these results

Both the representation-preservation story and the predictive-performance
story now point the same direction and reinforce each other (unlike an
earlier, buggy version of this analysis where they appeared to diverge —
see `PHASE3_METHODOLOGY.md`). This is a genuinely promising single-seed
pilot result for Technique A on GraphSAGE. It is **not** yet a validated
research conclusion: one seed, a short training budget, and one dataset
are not enough to claim a generalizable effect, per the task's own
explicit caution against this.
