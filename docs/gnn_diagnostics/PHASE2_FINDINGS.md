# GNN Diagnostics — Phase 2 Findings (diagnostics only, no mitigation yet)

Scope: implement a diagnostics module that measures (does not assume)
oversmoothing and oversquashing on the existing, **unmodified**
GraphSAGE/GAT/GCN encoders, then run it against the real
`scm_v1_black_swan_seed43` benchmark to answer: does this actually happen
here, and at what depth?

Module: `src/scm_dataset/gnn_diagnostics/` (embedding_analysis.py,
oversmoothing.py, graph_topology.py, oversquashing.py, diagnostics_runner.py,
visualization.py). Tests: `tests/test_gnn_diagnostics.py` (23 tests, all
passing; full existing suite re-run at 535 passed / 2 skipped — zero
regressions). Experiment script: `scripts/run_gnn_diagnostics_experiment.py`.
Raw JSON + PNG outputs: `experiments/gnn_diagnostics/`.

No model class, checkpoint, or config was modified. Diagnostics hook
`encode()` from the outside (read `model.input_proj`/`model.convs`/
`model.dropout`, already-public attributes) or call the unmodified
`encode()` directly under autograd — verified against the actual source of
`graphsage.py`/`gat.py`/`gcn.py` before writing this, not assumed.

## Terminology (used throughout, including in the JSON reports)

- **measured**: computed from the model's actual forward/backward
  computation (embedding statistics, Jacobian-based sensitivity).
- **structural_proxy**: computed from graph structure alone (degree,
  diameter, algebraic connectivity/Fiedler value, effective resistance).
  Associated with oversquashing risk in the literature, but never itself
  a measurement of information loss in this model.

## Headline result 1 — Oversmoothing is real, and it's sharp, not gradual

Untrained (fixed random init, seed 42), final-conv-layer stats on the
**supplier** node type, by `num_layers`:

| Arch | L=1 sim / rank | L=2 (production) sim / rank | L=4 sim / rank | L=8 sim / rank | L=16 sim / rank |
|---|---|---|---|---|---|
| GraphSAGE | 0.48 / 22.0 | 0.73 / 15.4 | **0.99 / 2.74** | 0.997 / 1.27 | 0.993 / 1.35 |
| GAT | 0.39 / 22.6 | 0.53 / 20.8 | 0.68 / 17.0 | 0.78 / 13.2 | 0.95 / 5.71 |
| GCN | 0.42 / 21.6 | 0.62 / 17.2 | 0.69 / 14.6 | 0.75 / 8.71 | 0.82 / 8.50 |

(sim = mean pairwise cosine similarity, 1.0 = total collapse; rank =
effective rank, out of a max possible ≈32 for hidden_dim=32.)

**GraphSAGE collapses abruptly between L=2 and L=4** (rank drops from 15.4
to 2.74 — a near-total loss of representational capacity in just 2 more
layers). **GAT and GCN degrade far more gracefully** — both still have
rank > 8 at L=8, and even at L=16 GCN's rank (8.5) is more than 6× higher
than GraphSAGE's. This is consistent with the Phase 1 architectural
assessment: GAT's `GATConv(residual=True)` and GCN's `lin_root` term were
both added specifically to give the destination node's own previous
representation a path forward every layer; this diagnostic is the first
direct evidence that this actually slows collapse, not just task
performance (which is what motivated adding them originally, per
`gat.py`/`gcn.py`'s own docstrings).

**The current production config (`num_layers=2`) is not yet collapsed**
for any architecture (GraphSAGE rank 15.4, GAT 20.8, GCN 17.2, out of
~32) — but GraphSAGE is already trending hard toward it, more than the
other two.

### A real limitation in the diagnostic tool itself, found while running it

An early version of `oversmoothing_trend_summary` used strict adjacent-
stage monotonicity to flag "oversmoothing_signature_present". Run against
the real L=16 GraphSAGE sweep, it reported `False` even though rank
visibly collapsed from 20.2 to ~1.3 — because once collapsed, later
layers oscillate by ±0.01 due to floating-point noise, which breaks
strict monotonicity without the trend having reversed. Fixed to use
Spearman rank-correlation-vs-depth plus an absolute collapse threshold on
the final stage (test: `test_oversmoothing_trend_summary_robust_to_saturation_noise`).
Residual, disclosed limitation: at L=16, the composite flag still reads
`False` for GraphSAGE specifically because collapse happens so early (by
L=4) that the long flat tail dilutes the correlation below threshold — the
more reliable single number there is `final_stage_collapsed=True`, which
the JSON report always includes alongside the composite flag. GAT's L=16
*is* flagged `True` (its collapse happens later, so there's less flat tail
to dilute the trend) — this is a property of the summary statistic, not a
difference in what actually happened to the embeddings.

## Headline result 2 — Oversquashing proxy: measured sensitivity tracks depth, then falls short of it

Max hop distance at which measured Jacobian sensitivity from a fixed
supplier receiver was still nonzero (theoretical max = `num_layers`):

| Arch | L=1 | L=2 | L=4 | L=8 (theory: 8) | L=16 (theory: 16) |
|---|---|---|---|---|---|
| GraphSAGE | 1 | 2 | 4 | **6** | **1** |
| GAT | 1 | 2 | 4 | **6** | **4** |
| GCN | 1 | 2 | 4 | **6** | **2** |

At L=1, 2, 4 every architecture's measured receptive field matches theory
exactly. At L=8, **all three** fall one hop short (6 instead of 8) — a
real, measured oversquashing signature within the nominal receptive
field, not merely "this node is out of reach." At L=16, sensitivity
collapses far short of 16 hops for all three. This is likely
oversquashing compounding with ordinary vanishing-gradient-through-depth
in an *untrained*, randomly-initialized 16-layer network (a known,
separate phenomenon) — I have not yet isolated which effect dominates at
L=16, and say so explicitly rather than attributing it to oversquashing
alone. The L=8 result (exactly 1 hop short, consistently across all three
architectures) is the cleaner, more defensible oversquashing signal from
this run.

## Headline result 3 — Depth measurably destroys task performance, not just embedding statistics

A **short** (3-epoch, not fully converged — this is a preliminary
signal, not the Phase 6 controlled comparison) real training run,
GraphSAGE:

| | L=2 (production) | L=8 |
|---|---|---|
| Final-layer similarity | 0.78 | 0.999 |
| Final-layer effective rank | 5.35 | 1.18 |
| Best validation PR-AUC | **0.666** | **0.124** |

PR-AUC drops by more than 5× going from L=2 to L=8, tracking the
embedding collapse almost exactly. This is the result that actually
matters for this project: oversmoothing here is not an abstract
embedding-statistics concern, it's directly and substantially destroying
the thing the platform is supposed to predict.

## What this does *not* yet show

- This is 1 seed, 3 epochs, 1 prediction time snapshot per config — not
  the multi-seed, full-training, statistically-tested comparison Phase 6
  requires. Treat all numbers above as "this effect clearly exists," not
  as a final quantification of its size.
- Class-distinguishability at the untrained production config (L=2) is
  weak for all three (inter/intra ratio ≈1.07–1.10, silhouette ≈0.07–0.09)
  — expected for random untrained weights; this metric's real value comes
  after training and after mitigations exist to compare against (Phase 6).
- No mitigation code exists yet (Phase 3+). This phase only establishes
  *that* there's something worth mitigating, and roughly *where*
  (GraphSAGE depth > 2 is the most urgent case; GAT/GCN are more
  robust but not immune).

## Recommendation for Phase 3 priority

Given the above, Phase 3 (oversmoothing mitigations) should prioritize
**GraphSAGE variants** first (it degrades fastest and is the architecture
whose frozen embeddings currently feed the quantum pipeline, per
`graph_embedding_reduction.py`), evaluated at depths that bracket its
collapse point (e.g. L=3, 4, 6) rather than only at the current L=2
default — testing a mitigation at a depth where the baseline hasn't
collapsed yet would not be a meaningful test of whether the mitigation
works.
