# Mitigation Implementations

## Technique A — Residual / Skip Connections (IMPLEMENTED, evaluated)

File: `src/scm_dataset/modeling/graphsage_variants.py`, class
`HeteroGraphSAGEResidual`, registered as `model_registry` key
`"hetero_graphsage_residual"`.

### Design decision and why

Inspected both existing architectures before designing this, per the
task's explicit instruction not to assume all three need identical
treatment:

- `SAGEConv` (used by baseline GraphSAGE) already has an internal
  `root_weight=True` default — a learned `Linear(x_dst)` term added
  **inside one conv call**. This is a conv-level residual, not an
  inter-layer one.
- `GATConv(residual=True)` (GAT) and `BipartiteGCNConv`'s `lin_root`
  (GCN) are the *same kind* of conv-level residual, added by this
  project's authors specifically because GAT/GCN underperformed
  GraphSAGE without it (per those files' own docstrings).

None of these three give a layer's output a path back to the
**previous layer's full representation** — only to that layer's own
destination-node input. `HeteroGraphSAGEResidual` adds that different,
complementary connection: `h_l = dropout(relu(conv_l(h_{l-1}))) + h_{l-1}`,
i.e. an inter-layer (ResNet-style) residual, for `l = 1..num_layers`,
with `h_0 = input_proj(x)`.

Since every stage in this encoder (including the input projection) is
already at `hidden_dim`, no dimension-matching projection is needed for
the residual add in this architecture.

### Interfaces preserved

- Same `encode(x_dict, edge_index_dict) -> dict[str, Tensor]` /
  `forward(...) -> Tensor` contract as the original — confirmed a drop-in
  replacement for `graph_embedding_reduction.py`'s frozen-embedding
  extraction path (that module only calls `model_registry.build_model(name, ...)`
  then `model.encode(...)["supplier"]`).
- Added an optional `on_layer` callback to `encode()` (see
  `PHASE3_METHODOLOGY.md`'s "bug found" section) — additive, defaults to
  `None`, zero behavior change for any existing caller.
- Same state_dict key *names and shapes* as the baseline (same submodule
  names: `input_proj`/`convs`/`dropout`/`classifier`) — this means a
  residual checkpoint's weights **can** be loaded into a plain baseline
  model without error (same shapes), even though the resulting model
  would compute something different (no residual add at inference time).
  This is a known, documented risk, covered by
  `test_residual_checkpoint_does_not_silently_load_into_original_architecture`:
  checkpoint **provenance** (the `models` table / `architecture.json`,
  not the state_dict itself) is what prevents this mix-up in practice.

### What was NOT done

- No dimension-changing projection was implemented (not needed at
  constant `hidden_dim`), though the design leaves room for one if a
  future config varies `hidden_dim` across layers.
- GAT and GCN residual variants are not yet implemented — Technique A was
  evaluated on GraphSAGE first per the task's stated priority (GraphSAGE
  collapses fastest and feeds the quantum pipeline).

## Techniques B (PairNorm), C (GraphNorm/BatchNorm), D (Jumping Knowledge), E (DropEdge)

**NOT YET IMPLEMENTED.** Per the task's own instruction ("implement one
technique, test it, run it, and then proceed to the next" / "do not
implement everything in one large rewrite"), this increment covers
Technique A only, now validated with a real pilot experiment (see
`EXPERIMENT_RESULTS.md`). See `LIMITATIONS.md` for what's left.
