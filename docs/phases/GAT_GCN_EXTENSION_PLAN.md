# GAT/GCN Extension: Baseline Inventory and Implementation Record

Extends the QGNN-v4 research arc (`docs/results/QGNN_V4_*`) with two new
classical encoders -- GAT (Graph Attention Network) and GCN (Graph
Convolutional Network) -- alongside the existing GraphSAGE encoder, to
investigate RQ1-RQ4 below. This document is Phase 0's required baseline
inventory plus a running record of what Phases 1-3 (implementation)
actually did; it is the first thing to read before running any new
experiment or touching this code again.

## Research questions this extension targets

- **RQ1 (encoder architecture)**: how do GraphSAGE, GAT and GCN compare
  on supply-chain disruption prediction?
- **RQ2 (classical vs. quantum heads)**: does the relative performance of
  classical and quantum prediction heads change when the encoder changes?
- **RQ3 (representation quality)**: do frozen GAT/GCN embeddings contain
  useful predictive information the downstream heads don't fully exploit
  (the same question the existing linear-probe diagnostic already raised
  for GraphSAGE -- see `docs/results/QGNN_V4_PHASE4_RESULTS.md`)?
- **RQ4 (distribution shift)**: do encoder rankings and head-performance
  differences stay consistent between the temporal (primary) and
  severity/OOD splits?

## Phase 0 -- baseline inventory (what already existed)

### Core encoder contract (`src/scm_dataset/modeling/graphsage.py`)

`HeteroGraphSAGE(in_dims, edge_types, hidden_dim=128, num_layers=2,
dropout=0.20, aggregation="mean", readout_node_type="supplier")` --
`.encode(x_dict, edge_index_dict) -> dict[str, Tensor]` (per-node-type
embeddings) and `.forward(...) -> Tensor` (raw supplier logits, shape
`[num_suppliers]`, no sigmoid). A module-level `build_model(...)` is the
only factory. No checkpoint save/load method on the class -- plain
`torch.save(model.state_dict(), ...)` / `load_state_dict(...)` externally.

**Duck-typed, not isinstance-checked**: `extract_supplier_embeddings`
(`graph_embedding_reduction.py`) only calls `model.encode(x_dict,
edge_index_dict)["supplier"]` under `torch.no_grad()` -- any encoder
exposing that method/return-shape works unmodified. Same for
`quantum/heads.py`'s `HybridQuantumHead`/`MatchedCapacityClassicalHead`,
which are generic over `in_dim` (not hardcoded to 128).

### Graph structure (`src/scm_dataset/schema/{nodes,edges}.py`, `modeling/hetero_graph.py`)

6 node types (`supplier, procurement, material, plant, product, region`),
9 forward relations with fixed `(src, dst)` node-type pairs, each mirrored
by an added `rev_<edge>` reverse relation -- **18 relation types total**,
and **every relation is bipartite (src type != dst type)**; there is no
same-type relation anywhere in this graph. This fact drove the GCN
implementation decision below. Topology is static; only `x_dict` varies
per prediction-time snapshot via `HeteroGraphSnapshotBuilder.build(t)`.

### What did NOT exist before this extension (the actual gap)

- **No model-name registry/factory.** `ModelConfig.name` was parsed from
  YAML but never read by any code path -- `train.py`,
  `graph_embedding_reduction.py`, and `evaluate_graphsage.py` all
  hardcoded `from .graphsage import build_model`. Swapping encoders meant
  changing which module's `build_model` was imported, not a config value.
- **GraphSAGE-specific naming baked into two places**: the run-directory
  tag (`run_graphsage_experiment.py`'s `_save_graphsage_run`, hardcoded
  `"hetero_graphsage"`) and the checkpoint resolver
  (`scripts/_analysis_common.py::find_latest_graphsage_full_checkpoint`,
  hardcoded `"hetero_graphsage"` substring in its glob/regex).
- **No statistical-significance utilities anywhere** in `scripts/` or
  `src/` -- every existing multi-seed comparison is mean +/- std only
  (confirmed by grepping for `wilcoxon|bootstrap|ttest` across the repo).

### Other relevant pipeline pieces (unchanged by this extension)

- `train.py::train_graphsage`: full-batch-per-snapshot training loop,
  Adam, `BCEWithLogitsLoss` with `pos_weight` from train-split class
  balance, early stopping on validation PR-AUC (never test), best-epoch
  checkpoint restored at the end. `set_seed(seed)` seeds
  `random`/`numpy`/`torch` once at the top.
- `evaluate.py::evaluate_experiment`: threshold selected on validation
  only, then predictions/metrics/calibration/risk-ranking/onset-breakdown
  computed and plotted via `render_all_plots`.
- Linear-probe diagnostic: `scripts/run_phase4_stage1_diagnostics.py`'s
  Track A1 -- 4 sklearn classifiers (`LogisticRegression`,
  `CalibratedClassifierCV(LinearSVC)`, `MLPClassifier`,
  `RandomForestClassifier`) fit train-only on the frozen embedding,
  evaluated on validation/test. Fully reusable against GAT/GCN
  embeddings with no changes (`to_xy()` only reads `v4prepared.reduced`
  generically).
- `torch_geometric>=2.5` is an existing declared + installed dependency
  (`pyproject.toml`'s `modeling` extra); `graphsage.py` already builds on
  `torch_geometric.nn.{HeteroConv, SAGEConv}`.

## Phase 1 -- GAT implementation (`src/scm_dataset/modeling/gat.py`)

`HeteroGAT`, same contract as `HeteroGraphSAGE` (`encode`/`forward`/
module-level `build_model`). Each relation's message passing is
`torch_geometric.nn.GATConv(hidden_dim, hidden_dim, heads=num_heads,
concat=False, dropout=dropout, add_self_loops=False)`, wrapped the same
way `HeteroConv({rel: ... for rel in edge_types}, aggr="mean")` already
wraps `SAGEConv`.

Two deliberate deviations from `GATConv`'s own defaults, both because
every relation here is bipartite:

- `add_self_loops=False` -- PyG's default self-loop insertion assumes
  source and destination are the same node set; true for none of this
  graph's relations.
- `concat=False` (average heads, don't concatenate) -- keeps the
  per-layer output width exactly `hidden_dim` regardless of `num_heads`,
  matching `HeteroGraphSAGE`'s constant-`hidden_dim`-through-the-stack
  convention, rather than requiring `hidden_dim % num_heads == 0`.

Configurable: `hidden_dim, num_layers, dropout, num_heads` (new
`ModelConfig.num_heads`, default 4, GAT-only). `aggregation` (GraphSAGE's
knob) is accepted and ignored via `**_ignored` so the shared registry can
call every encoder's `build_model` with one uniform keyword set.

## Phase 2 -- GCN implementation (`src/scm_dataset/modeling/gcn.py`)

**`torch_geometric.nn.GCNConv` cannot be used at all on this graph** --
confirmed empirically, not assumed: `GCNConv` raises `ValueError:
'GCNConv' received a tuple of node features as input while this layer
does not support bipartite message passing` the moment `HeteroConv`
hands it a `(x_src, x_dst)` pair for a cross-type relation, because its
symmetric renormalization (`D^-1/2(A+I)D^-1/2`) assumes one square
adjacency over a single node set. Since every relation here is bipartite,
this isn't an edge case to work around -- it rules the layer out entirely.

**`BipartiteGCNConv`** (a small custom `MessagePassing` subclass in the
same file) generalizes GCN's defining property -- symmetric
degree-normalized aggregation, as opposed to GraphSAGE's fixed mean/sum
or GAT's learned attention -- to a bipartite relation: edge `(i -> j)` is
weighted by `deg(i)^-1/2 * deg(j)^-1/2`, using each endpoint's own degree
within that relation, `aggr="add"` (the normalization already encodes
degree, so summing is the correct reduction, mirroring `GCNConv`'s own
internal `aggr="add"`). No self-loops, same reasoning as GAT's
`add_self_loops=False`. Verified against a hand-computed expected output
on an asymmetric-degree bipartite toy graph and a zero-degree-node
finiteness check (`tests/test_gcn.py`).

`HeteroGCN` has the same `encode`/`forward`/`build_model` contract.
Configurable: `hidden_dim, num_layers, dropout`. `aggregation`/`num_heads`
accepted and ignored via `**_ignored`.

## Phase 3 -- shared encoder interface / registry

`src/scm_dataset/modeling/model_registry.py`: `build_model(name, **kwargs)`
dispatches on `"hetero_graphsage" | "gat" | "gcn"`. Every encoder's own
`build_model` is called with the identical keyword set (`in_dims,
edge_types, hidden_dim, num_layers, dropout, aggregation, num_heads`);
each module absorbs the keywords it doesn't use via `**_ignored` --
**including `graphsage.build_model`, which needed this added** (it was
the one encoder that didn't already accept arbitrary extra kwargs, caught
by the full test suite before any experiment ran).

Call sites updated to use the registry instead of a hardcoded import:
`train.py::train_graphsage`, `graph_embedding_reduction.py` (new
`load_frozen_encoder(checkpoint_path, prepared, model_name=None)`, generic
over encoder; `load_frozen_graphsage_encoder` kept as an unchanged-behavior
alias pinned to `model_name="hetero_graphsage"` for every existing
caller), `scripts/evaluate_graphsage.py`.

Naming/resolution generalized, old names kept as aliases:
- `run_graphsage_experiment.py::_save_graphsage_run`'s run-dir tag changed
  from the hardcoded string `"hetero_graphsage"` to `config.model.name` --
  identical output for every existing `configs/graphsage*.yaml` run (whose
  `model.name` already defaults to `"hetero_graphsage"`), new tags
  (`gat_seed42`, `gcn_seed42`, ...) for the new configs.
- `scripts/_analysis_common.py`: new `find_latest_encoder_checkpoint(base_dir,
  seed, model_tag="hetero_graphsage", split_suffix=None)`;
  `find_latest_graphsage_full_checkpoint` kept as an unchanged-behavior
  alias.
- `scripts/run_qgnn_v4_experiment.py`: new `--encoder {hetero_graphsage,gat,gcn}`
  flag (default `hetero_graphsage`, so every existing invocation is
  unaffected) and `--encoder-num-heads` override. Sets
  `config.model.name = args.encoder` before building `prepared_full` (so
  the frozen checkpoint's architecture is reconstructed correctly before
  `load_state_dict`), resolves/loads via the two generic functions above,
  and tags new run dirs / multiseed summaries with a `_gat`/`_gcn` suffix
  (empty string for the default, so GraphSAGE output paths are byte-for-byte
  unchanged) so GAT/GCN quantum-head runs never collide with GraphSAGE's.

### New config files

`configs/{gat,gcn}.yaml` and `configs/{gat,gcn}_severity.yaml`, each an
exact mirror of `configs/graphsage[_severity].yaml` except the `model:`
block (`name: gat`/`gcn`, GAT additionally carries `num_heads: 4` -- a
reasonable, not-tuned-against-this-dataset default, documented inline in
the YAML). Every other field (dataset, features, split, training,
threshold, experiment.seeds) is identical, so RQ1's encoder comparison
isolates the encoder as the only varying factor.

### Tests (`tests/test_gat.py`, `tests/test_gcn.py`)

Mirror `tests/test_graphsage.py`'s 6 tests exactly (forward shape/dtype,
no internal sigmoid, deterministic eval-mode dropout=0, hidden_dim
honored, num_layers controls conv-module count, isolated-node-type
zero-edge-relation backward pass) against each new encoder's own
`build_model`, using the same shared `tiny_prepared_data` fixture. Plus:
GAT's `test_concat_false_keeps_hidden_dim_regardless_of_num_heads`; GCN's
`test_bipartite_conv_matches_hand_computed_symmetric_normalization` and
`test_bipartite_conv_handles_zero_degree_node_without_nan`.

**Verification run**: `pytest tests/` -- **349 passed, 0 failed**
(320 pre-existing + 21 new {GAT, GCN} tests after the `graphsage.py`
`**_ignored` fix above; the full pre-existing suite, including every
`test_qgnn_v2/v3/v3_1/quantum_v4/training/integration/cross_dataset.py`
test, was re-run and confirmed to still pass -- zero regressions).

## Phase 4a -- primary-split results, v1 (executed 2026-10-29, SUPERSEDED)

Full 5-seed (42-46) primary/temporal split, both encoders, both the
encoder's own classical training and the QGNN-v4 classical-control +
quantum heads on the resulting frozen embeddings:

| Encoder | own classical head (end-to-end) PR-AUC | QGNN-v4 classical-control PR-AUC | QGNN-v4 quantum (`HybridQuantumHead`) PR-AUC |
|---|---:|---:|---:|
| GAT | 0.6702 +/- 0.0386 | 0.6666 +/- 0.0350 | 0.6443 +/- 0.1642 |
| GCN | 0.6302 +/- 0.0843 | 0.6332 +/- 0.0879 | 0.6299 +/- 0.1499 |

**Superseded by Phase 4a-v2 below** -- both numbers were depressed by a
real architectural gap (missing root/residual term), not inherent to GAT
or GCN. Kept here as the "before" record rather than deleted, since it's
part of how the fix was found (see Phase 4a-v2).

Raw files: `experiments/classical_gnn/multiseed_summary_{gat,gcn}_seeds_42-43-44-45-46.json`
(encoder's own head), `experiments/qgnn_v4/multiseed_summary_{gat,gcn}_primary_{gat,gcn}_temporal_seeds_42-43-44-45-46.json`
(QGNN-v4 heads); per-seed run dirs under `experiments/classical_gnn/*_{gat,gcn}_seed<N>`
and `experiments/qgnn_v4/*_{gat,gcn}_primary_{gat,gcn}_{matched_classical,quantum}_seed<N>`.
Quantum circuit config unchanged throughout (`n_qubits=6, n_layers=2,
ansatz=strongly_entangling, device=default.qubit`, read from
`configs/qgnn_v4.yaml`, identical to every GraphSAGE-based QGNN-v4 phase).

**Caveat on comparing against the historical GraphSAGE reference
(0.807 +/- 0.066 primary PR-AUC, `QGNN_V4_CLASSICAL_BASELINE.md`)**: that
number predates the determinism fix below and should not yet be treated
as a trustworthy comparison point -- see "Determinism bug found and
fixed" immediately below. The GAT/GCN numbers above were produced AFTER
the fix, so they are internally reproducible; the GraphSAGE reference
was not regenerated (per this extension's explicit scope: don't rerun
GraphSAGE), so a like-for-like three-way comparison is not yet
established. Treat the table above as GAT-vs-GCN only until GraphSAGE is
confirmed reproducible under the fixed code too.

Two bugs were found and fixed while running this phase, neither
specific to GAT/GCN's own correctness, both in shared infrastructure:

### Determinism bug (`src/scm_dataset/modeling/train.py::set_seed`)

While investigating why a single GraphSAGE seed-42 primary run looked
"off" compared to the historical 0.7874 figure, found three separate
historical GraphSAGE seed-42 runs with THREE different test PR-AUCs
(0.7874, 0.8435, 0.9471) despite identical seed/config/code commit. The
three oldest (2026-09-05) runs were bit-identical to each other, all
under `torch 2.14.0+cpu`; the two newest (2026-09-28) diverged from each
other, both under `torch 2.14.0+cu130`. `set_seed()` only ever seeded
`random`/`numpy`/`torch`'s RNGs -- it never called
`torch.use_deterministic_algorithms(True)`, so determinism was never
actually enforced, just coincidental under the `+cpu` wheel. Fixed by
adding that call (plus `CUBLAS_WORKSPACE_CONFIG` set defensively, since
this project's venv carries a CUDA-enabled torch build even though no
tensor here is ever moved off CPU). Verified: two in-process
`train_graphsage` calls with the same seed now produce bit-identical
training history AND final model weights; full `pytest tests/` (349
tests) still passes with the stricter deterministic mode on.

### Multiseed-summary filename collision (`scripts/run_graphsage_experiment.py`)

`_save_graphsage_run`'s per-seed run-dir tag was fixed earlier (Phase 3)
to use `config.model.name`, but the convenience multi-seed summary
filename (`multiseed_summary{_strategy_tag(config)}_seeds_....json`) was
missed -- `_strategy_tag` only varies by split/feature_mode/dataset_id,
not model name, so GAT's and GCN's primary-split summary files collided
on the exact same path and GCN's run (step 2 of the primary-split chain)
silently overwrote GAT's summary JSON. No per-seed run directory was
lost (those were already uniquely tagged); only this one aggregate
convenience file. Fixed by including `config.model.name` in the
filename too (omitted for `hetero_graphsage`, so every existing filename
stays byte-identical). The lost GAT summary was regenerated from its
still-intact per-seed `metrics.json`/`onset_breakdown.json` files (not
guessed) and confirmed to match the console log's own printed numbers
exactly.

Also present on disk, harmless, not part of the 5-seed set used above:
`experiments/classical_gnn/20261029T153629Z_gat_seed42` -- a duplicate
GAT seed-42 run from a second, independently-started `--all-seeds`
invocation that was killed mid-sequence (at seed 43) before it could
collide with anything; and two earlier ad hoc single-seed GAT runs
(`20261029T{151821,152142}Z_gat_seed42`) from before the 5-seed run.

## Phase 4a -- primary-split results, v2 (executed 2026-10-30, current)

### Root-weight/residual fix (`gat.py`, `gcn.py`)

`torch_geometric.nn.SAGEConv` (GraphSAGE's layer) defaults to
`root_weight=True`: every layer adds `self.lin_r(x_r)` -- a learned
transform of the destination node's OWN previous-layer embedding -- on
top of the aggregated neighbor message (confirmed by reading
`SAGEConv.forward`'s source). Neither `gat.py`'s `GATConv`
(`add_self_loops=False`) nor the original `gcn.py`'s `BipartiteGCNConv`
had an equivalent -- a node's embedding was purely neighbor-driven, with
no path to retain its own identity across layers. This was found by
direct comparison after Phase 4a v1's numbers came in well below
GraphSAGE's reference and a structural (not hyperparameter) difference
was looked for deliberately, not stumbled on.

Fix: `GATConv(..., residual=True)` (PyG already implements this --
builds its own internal `Linear(x_dst)` term); `BipartiteGCNConv` got a
new `self.lin_root = nn.Linear(in_dim, out_dim, bias=False)` added to
its output every layer, the manual equivalent since there's no
off-the-shelf bipartite GCN layer to delegate to. Verified with a
15-epoch, single-seed (42) sanity check BEFORE committing to a full
rerun: GAT 0.6702 -> 0.8182, GCN 0.6302 -> 0.8581 (both still climbing,
not yet early-stopped) -- confirmed the fix was real before spending the
full 5-seed budget on it.

### Full 5-seed primary-split results (post-fix)

| Encoder | own classical head PR-AUC | QGNN-v4 classical-control PR-AUC | QGNN-v4 quantum (`HybridQuantumHead`) PR-AUC |
|---|---:|---:|---:|
| GraphSAGE (historical reference, pre-determinism-fix) | 0.807 +/- 0.066 | -- | 0.811 (`QGNN_V4_FINAL_RESEARCH_SUMMARY.md`) |
| GAT | **0.8809 +/- 0.0216** | 0.8828 +/- 0.0103 | 0.9086 +/- 0.0410 |
| GCN | **0.8268 +/- 0.0474** | 0.8182 +/- 0.0339 | 0.8174 +/- 0.0800 |

Both encoders now land in (GAT: above) GraphSAGE's historical range.
Files: same naming convention as v1, same run dirs re-timestamped (new
runs, old v1 runs NOT deleted -- `experiments/` is gitignored and every
run dir is uniquely timestamped, so both v1 and v2 results coexist on
disk; the multiseed summary JSONs were overwritten by v2's run since
they're named without a version suffix -- v1's numbers survive only in
this document and the per-seed `metrics.json` files under v1's own
timestamped run dirs, which still exist unchanged).

### GAT classical-vs-quantum head: extended to n=30 seeds (executed 2026-10-30/31)

The 5-seed (42-46) paired comparison above was underpowered to call (mean
diff +0.0258, paired t-test p=0.35, Wilcoxon p=0.44 -- not significant).
Extended to 30 seeds total (42-46 + 25 additional seeds 47-71, run with
the SAME `configs/qgnn_v4.yaml` -- unchanged quantum circuit config,
unchanged encoder architecture) to get real power. Seeds 47-71 are
explicitly OUTSIDE this project's standard 5-seed protocol (42-46) --
labeled as an extended/ad hoc comparison, not folded into the "standard"
GAT_GCN_EXTENSION_PLAN numbers above.

| | mean | std |
|---|---:|---:|
| Classical control (n=30) | 0.8475 | 0.0507 |
| Quantum head (n=30) | 0.8920 | 0.0628 |
| Paired difference | **+0.0445** | 0.0617 |

Quantum wins 23 of 30 seeds. Paired t-test p=0.0005, Wilcoxon
signed-rank p=0.0004 -- both well below 0.05, a real effect at this
sample size, not an artifact of n=5 noise (confirmed by Monte Carlo
power simulation before running: n=5 pilot effect size d~0.53 implied
~15% power at n=5, ~33% at n=10, ~80% only around n=30 -- the n=30
result lines up with what that simulation predicted, not a surprise).
Per-seed values and the script used:
`experiments/qgnn_v4/*_gat_primary{,_ext_all}_gat_{matched_classical,quantum}_seed<N>/metrics.json`
for seeds 42-46 (tag `gat_primary`) and 47-71 (tag `gat_primary_ext_all`).

This is GAT-specific only -- GCN's classical-vs-quantum gap was not
re-tested at n=30, and this says nothing about GAT/GCN vs. GraphSAGE
(that comparison still has the open determinism-reproducibility caveat
noted elsewhere in this doc).

**Caveats, unresolved**:
- GraphSAGE's own 0.807 +/- 0.066 reference still predates the
  determinism fix and was not regenerated -- a true three-way
  apples-to-apples comparison needs that confirmed first.
  GAT's/GCN's std (0.02-0.05) is also noticeably tighter than
  GraphSAGE's historical std (0.066) -- could be a genuine difference,
  could be an artifact of comparing pre- vs post-determinism-fix runs.
- No significance test performed on GAT/GCN vs. GraphSAGE OR on
  GAT-vs-GCN OR on either encoder's classical-vs-quantum head gap. Do
  not read "GAT's quantum head is highest at 0.9086" as an established
  quantum advantage -- its std (0.041) is also the widest of the three
  GAT numbers.
- Severity/OOD split (Phase 4b, RQ4) not yet run with the fix.

## What this extension has NOT done yet

- **Severity/OOD split** for either encoder (Phase 4b) -- not run.
- **RQ3** (linear-probe diagnostic on GAT/GCN embeddings) -- not built;
  `scripts/run_phase4_stage1_diagnostics.py`'s Track A1 would need an
  encoder argument instead of its hardcoded GraphSAGE-Full checkpoint
  resolution.
- **Statistical significance** (RQ1/RQ2 across encoders) -- no utility
  exists anywhere in this repo (confirmed in Phase 0); needs to be
  written from scratch before any "X beats Y" claim is reported.
- **GraphSAGE reproducibility re-confirmation** under the determinism
  fix -- the historical 0.807 +/- 0.066 reference was never regenerated;
  whether it still holds under `torch.use_deterministic_algorithms(True)`
  is unconfirmed.

## Phase 4b -- severity/OOD split results (executed 2026-11-07)

Run via `prompts/phases/01_SEVERITY_OOD_EVALUATION.md`. Full writeup:
`docs/results/PHASE_01_SEVERITY_OOD_EXPERIMENT_REPORT.md`. Test report:
`docs/results/PHASE_01_TEST_REPORT.md`. Sign-off:
`docs/results/PHASE_01_SIGNOFF.md`.

### Pre-flight: independent severity-split verification

Added `tests/test_severity_split_verification.py` (3 tests) to re-verify,
as a committed test rather than trusting this document's own prior
"zero-mismatch" claim, that `severity_split.csv` for
`scm_v1_black_swan_seed43` matches a from-scratch reconstruction from raw
`events.csv`, and that it is a genuine distribution shift (not equivalent to
`temporal_split.csv`). All 3 pass; full suite 352 passed, 0 failed (349
previously claimed + these 3).

### 5-seed severity-split results (post-determinism-fix, GAT/GCN)

```
python scripts/run_graphsage_experiment.py --config configs/gat_severity.yaml --all-seeds
python scripts/run_graphsage_experiment.py --config configs/gcn_severity.yaml --all-seeds
python scripts/run_qgnn_v4_experiment.py --config configs/qgnn_v4_severity.yaml --encoder gat --tag gat_severity --seeds 42,43,44,45,46
python scripts/run_qgnn_v4_experiment.py --config configs/qgnn_v4_severity.yaml --encoder gcn --tag gcn_severity --seeds 42,43,44,45,46
```

| Encoder | own classical head PR-AUC | QGNN-v4 classical-control PR-AUC | QGNN-v4 quantum (`HybridQuantumHead`) PR-AUC |
|---|---:|---:|---:|
| GAT | 0.4338 +/- 0.0236 | 0.4387 +/- 0.0256 | 0.4173 +/- 0.0317 |
| GCN | 0.4310 +/- 0.0189 | 0.4066 +/- 0.0526 | 0.3551 +/- 0.0753 |

Both encoders drop from their primary-split PR-AUC (GAT 0.88, GCN 0.83) to
roughly half under severity/OOD -- expected, since severity/OOD is designed
to be a genuine distribution shift (confirmed above), not a regression.
Neither encoder's own classical head beats the matched-capacity classical
control by a meaningful margin, and neither classical control clearly beats
its own quantum head at this seed count -- no significance test has been run
on any of these differences yet (Phase 04's job).

Fresh-onset recall collapses to ~0 for both encoders' own heads
(GAT 0.0048 +/- 0.0095, GCN 0.0000 +/- 0.0000) -- under severity/OOD, both
models essentially only recognize already-ongoing disruptions, not newly
emerging ones. This is a negative finding worth keeping, not an artifact:
it held for every one of the 5 seeds for GCN (exactly 0 every time).

Full extended metrics (ROC-AUC, F1, precision, recall, Brier, ECE) are in
`docs/results/PHASE_01_SEVERITY_OOD_EXPERIMENT_REPORT.md`.

### Finding: historical GraphSAGE severity runs carry the same pre-fix non-determinism bug documented above for the primary split

Two separate on-disk historical GraphSAGE severity batches
(`experiments/classical_gnn/20260905T0435*_hetero_graphsage_severity_seed*`
and `..._20260928T1554*_..._seed*`), same seed/config/dataset/split, disagree
by nearly 2x in PR-AUC (0.4487 +/- 0.0131 vs. 0.8478, with the latter batch's
own seed-42 run reproducing bit-identically within itself across two
different invocations on 2026-09-05) -- the exact same class of bug already
documented above for the primary split (non-deterministic CUDA kernels under
a `+cu130` torch build, before `torch.use_deterministic_algorithms(True)`
was added). **Do not use the 0.8478 batch for anything.** The lower,
internally-consistent 0.4487 +/- 0.0131 / ROC-AUC 0.7275 +/- 0.0156 batch
happens to land close to the new, determinism-fix-verified GAT and GCN
numbers above -- suggestive that GraphSAGE/GAT/GCN may *not* differ
dramatically under severity/OOD, in contrast to the primary split where GAT
and GCN now exceed GraphSAGE's reference -- but this remains an informal
read of a pre-fix run, not a confirmed result. **Phase 06 (GraphSAGE
reproducibility) must regenerate this under the determinism fix before any
RQ1/RQ4 claim comparing GraphSAGE against GAT/GCN on the severity split is
made.**

**Resolved by Phase 06 below: both the primary and severity GraphSAGE
references reproduce bit-identically under the determinism fix.** The
0.4487 +/- 0.0131 severity batch above is confirmed correct; the 0.8478
batch is confirmed a non-determinism artifact and should be discarded for
good.

## Phase 06 -- GraphSAGE historical reproducibility (executed 2026-11-07)

Run via `prompts/phases/06_GRAPHSAGE_REPRODUCIBILITY.md`. Full writeup:
`docs/results/PHASE_06_GRAPHSAGE_REPRODUCIBILITY_EXPERIMENT_REPORT.md`.
Sign-off: `docs/results/PHASE_06_SIGNOFF.md`.

### Resolving which historical reference is the target

`docs/results/QGNN_V4_CLASSICAL_BASELINE.md` is the unambiguous, fully
provenanced source for both the primary (PR-AUC 0.8070 +/- 0.0655, ROC-AUC
0.9871 +/- 0.0083) and severity (PR-AUC 0.4487 +/- 0.0131, ROC-AUC 0.7275
+/- 0.0156) GraphSAGE-Full references used throughout this extension --
traced to exact per-seed source run directories
(`experiments/classical_gnn/20260905T0414*-0420*_hetero_graphsage_seed{42-46}`
primary, `20260905T0435*_hetero_graphsage_severity_seed{42-46}` severity).
This is a *different* model/experiment lineage than the "GraphSAGE-Hybrid-
Control" figures in `docs/results/QGNN_V2_DEPTH_BENCHMARK.md` or the
0.7352/0.9808/0.7216/0.9647 figures this prompt library's originating task
quoted -- those remain a separate, still-unresolved question from an older
QGNN-v2-era setup and are out of this phase's scope.

### Reproduction, 5 seeds, under the determinism fix

```
python scripts/run_graphsage_experiment.py --config configs/graphsage.yaml --all-seeds
python scripts/run_graphsage_experiment.py --config configs/graphsage_severity.yaml --all-seeds
```

Configs diffed byte-for-byte against the historical runs' own saved
`config.yaml`: identical except comments/formatting and two fields
(`severity_train_max`, `scenario_test_event_types`) confirmed dead --
absent from the current `SplitConfig` dataclass and not referenced
anywhere in `pipeline.py`.

**Result: bit-identical reproduction on both splits, every seed.** Primary:
PR-AUC/ROC-AUC exact match to 6 decimal places for all 5 seeds; `model.pt`
md5 checksum identical to the historical checkpoint for every seed.
Severity: same -- exact match, every seed, `model.pt` checksum identical.

This confirms the determinism fix works as intended and that GraphSAGE's
reference values are genuinely reproducible, not a one-time lucky run --
closing the open caveat carried since Phase 4a-v1. The three-way
GraphSAGE/GAT/GCN comparison can now proceed on solid footing for both
splits:

| Encoder | primary PR-AUC | severity PR-AUC |
|---|---:|---:|
| GraphSAGE (confirmed, this phase) | 0.8070 +/- 0.0655 | 0.4487 +/- 0.0131 |
| GAT | 0.8809 +/- 0.0216 | 0.4338 +/- 0.0236 |
| GCN | 0.8268 +/- 0.0474 | 0.4310 +/- 0.0189 |

Both GAT and GCN exceed GraphSAGE's confirmed primary-split reference; all
three land within a similar band on severity/OOD, with GraphSAGE's severity
PR-AUC descriptively higher than GAT's/GCN's but well within 1-2 pooled
standard deviations -- no significance test applied yet (Phase 04/05).

## Phase 02 -- linear-probe RQ3 for GAT/GCN (executed 2026-11-07)

Run via `prompts/phases/02_LINEAR_PROBE_RQ3.md`. Full writeup:
`docs/results/PHASE_02_LINEAR_PROBE_RQ3_EXPERIMENT_REPORT.md`. Sign-off:
`docs/results/PHASE_02_SIGNOFF.md`.

Generalized `scripts/run_phase4_stage1_diagnostics.py`'s Track A1 beyond
GraphSAGE: added `--encoder {hetero_graphsage,gat,gcn}` and `--tracks`
CLI arguments, swapping the hardcoded GraphSAGE-only checkpoint
resolver/loader for the already-generic `find_latest_encoder_checkpoint`/
`load_frozen_encoder` (no new production logic). Output now goes to
`experiments/qgnn_v4/phase4_stage1_{gat,gcn}/`, never touching the existing
GraphSAGE diagnostics directory.

```
python scripts/run_phase4_stage1_diagnostics.py --encoder gat --tracks a1
python scripts/run_phase4_stage1_diagnostics.py --encoder gcn --tracks a1
```

**Finding: the GraphSAGE RQ3 pattern replicates for both GAT and GCN, and
only under severity/OOD.** On the severity split, every probe (linear and
non-linear) on frozen embeddings beats the own classical head, the
matched-classical control, and the quantum head, for both encoders:

| Approach (severity split) | GAT PR-AUC | GCN PR-AUC |
|---|---:|---:|
| Own classical head | 0.4338 +/- 0.0236 | 0.4310 +/- 0.0189 |
| Best probe (linear SVM / random forest) | 0.4549 +/- 0.0151 | 0.4538 +/- 0.0057 |

On the primary/temporal split the pattern reverses -- the own end-to-end
head is competitive with (GAT) or clearly beats (GCN) the best probe. This
is a clean RQ3xRQ4 interaction: the "probe beats head" advantage looks
specific to the severity/OOD shift for these two architectures, not a
general property of their embeddings -- consistent with, and now extending,
the original GraphSAGE-only finding in `docs/results/QGNN_V4_PHASE4_RESULTS.md`.

No feature scaling is used by any of the 4 probes (inherited unchanged from
the existing script) and no significance test has been applied to any of
these differences -- both noted as open items, not fixed in this phase.

## Phase 03 -- calibration and post-hoc recalibration (executed 2026-11-07)

Run via `prompts/phases/03_CALIBRATION_RECALIBRATION.md`. Full writeup:
`docs/results/PHASE_03_CALIBRATION_RECALIBRATION_EXPERIMENT_REPORT.md`.
Sign-off: `docs/results/PHASE_03_SIGNOFF.md`.

New module `src/scm_dataset/modeling/recalibration.py`: temperature
scaling (1-parameter NLL fit) and Platt scaling (reuses sklearn's own
`_SigmoidCalibration`), both fit on validation predictions only, applied to
test. Two real bugs were found and fixed while building this (a clipping
epsilon too coarse for this project's own real extreme probabilities
down to ~1e-39, and sklearn's `_SigmoidCalibration` sign convention) --
both are now regression-tested in `tests/test_recalibration.py`.

**Finding: Platt scaling nearly closes the entire classical-vs-quantum
calibration gap under severity/OOD, for all three encoders:**

| | Raw ECE gap (quantum - own head) | Platt-scaled ECE gap |
|---|---:|---:|
| GAT | +0.246 | +0.001 |
| GCN | +0.216 | +0.002 |
| GraphSAGE (context, unconfirmed under det. fix) | +0.254 | +0.006 |

Temperature scaling alone is insufficient (leaves a 2-4x residual gap).
The quantum heads' fitted Platt slope is large and highly unstable across
seeds (std often exceeding the mean) -- the correction's average effect is
real, but its per-seed stability is not, so this should not be read as
"the quantum calibration problem is fully solved."

## Phase 04 -- multiple-comparisons correction (executed 2026-11-07)

Run via `prompts/phases/04_MULTIPLE_COMPARISONS.md`. Full writeup:
`docs/results/PHASE_04_MULTIPLE_COMPARISONS_EXPERIMENT_REPORT.md`.
Sign-off: `docs/results/PHASE_04_SIGNOFF.md`.

**Resolved the n=30 GAT comparison's provenance gap** (flagged unresolved
in Phase 00's audit): no committed script existed for this doc's own
p=0.0005/p=0.0004 figures above, but the raw per-seed artifacts were still
on disk. Recomputing `scipy.stats.ttest_rel`/`wilcoxon` directly from them
reproduces those exact figures (t=3.8850, p=0.00055; W=68.0, p=0.00038),
now a committed, regression-tested script
(`scripts/run_significance_tests.py`).

New module `src/scm_dataset/modeling/significance.py`: paired t-test,
Wilcoxon signed-rank (both wrap scipy), Holm-Bonferroni and Bonferroni
correction (implemented directly, validated against a hand-computed
reference). Four comparison families declared before computing anything:
primary-split RQ2 (A), severity-split RQ2 (B), the n=30 extension (C, kept
separate since it's a power follow-up to one specific Family A row, not
an independent test), and RQ1 cross-architecture ranking (D).

**Finding: most apparent severity-split significance does not survive
correction.** 4 of Family B's 6 raw comparisons had p<0.05 (GAT's did
not; GCN's PR-AUC/ROC-AUC and GraphSAGE's PR-AUC/ROC-AUC did); after
Holm-Bonferroni correction within the family, only GraphSAGE's historical
ROC-AUC comparison survives (adjusted p=0.049) -- and that is the
lower-confidence-tier row (historical, not reconfirmed by Phase 06), not a
GAT/GCN result. Neither Family A (primary, standard protocol) nor Family D
(cross-architecture ranking) has any significant comparison, before or
after correction. The only comparison surviving correction robustly is
Family C's n=30 extension (p=0.0005) -- the one test in this whole
extension deliberately run at the power this project's own simulation
said was needed.

## Phase 05 -- effect sizes and confidence intervals (executed 2026-11-07)

Run via `prompts/phases/05_EFFECT_SIZES_CONFIDENCE_INTERVALS.md`. Full
writeup:
`docs/results/PHASE_05_EFFECT_SIZES_CONFIDENCE_INTERVALS_EXPERIMENT_REPORT.md`.
Sign-off: `docs/results/PHASE_05_SIGNOFF.md`.

New module `src/scm_dataset/modeling/effect_size.py` (Hedges' g for n<20,
Cohen's d above, paired percentile bootstrap CIs -- all seed-level, never
per-example). `scripts/run_effect_sizes.py` imports Phase 04's `FAMILIES`
declaration directly rather than re-deriving it, independently
re-verifies pairing for all 15 comparisons (zero mismatches), and pulls
Phase 04's corrected p-values rather than recomputing them (confirmed
exact match, 0/15 differences).

**Finding: several severity-split comparisons show large nominal effect
sizes (Hedges' g 1.1-1.7) that do not survive Phase 04's correction** --
the 5-seed protocol can produce a striking-looking difference that is not
statistically well-supported once corrected for testing many hypotheses.
The one comparison where a substantial effect size (d=0.71) coincides
with significance that survives correction (p=0.0005, 95% CI [0.022,
0.066] excluding zero) is, again, the separately-powered n=30 extension --
the single most defensible quantitative finding in this entire extension.

A documented limitation: at n=5, bootstrap CIs can disagree with the
corresponding corrected p-value (one Family D comparison's CI excludes
zero while its corrected p=0.362) -- a known small-sample bootstrap
artifact (only ~126 distinct possible resample means at n=5), reported
rather than resolved in favor of either reading.
