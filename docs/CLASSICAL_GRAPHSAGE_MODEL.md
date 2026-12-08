# Classical GraphSAGE Model — Full Reference

This document covers the classical (non-quantum) GraphSAGE pipeline in
`src/scm_dataset/modeling/`: what it predicts, exactly how raw node data
becomes model input, the model architecture itself, how it trains, and
real measured results. Every number here is traced to source code or to
an actual experiment run, not estimated.

---

## 1. What the model predicts

**Task**: for every supplier, at every usable time step `t`, predict
whether that supplier will be disrupted in the near future.

Exact target definition, from `features.py::build_prediction_examples`:

```
Y(supplier, t) = 1  if supplier_disrupted[t+1 .. t+H] is 1 for ANY week in that window
               = 0  otherwise
```

where `H` = `prediction_horizon` (a config value; the real experiment run
used **H = 4**, i.e. "will this supplier be disrupted at some point in
the next 4 weeks?"). `supplier_disrupted` itself is read straight from
`labels/supplier_labels.csv` — ground truth computed during dataset
generation (event membership), not derived by the model.

This is **binary classification per (supplier, time) pair** — one
prediction, one logit, one label per row. It is a leakage-safe
*forecast*, not a same-time description: the label window always starts
at `t+1`, strictly after the features used to make the prediction.

Usable prediction times are restricted to
`[min_history_periods - 1, horizon_periods - 1 - H]` so that (a) every
rolling-window dynamic feature has enough history to be fully populated
and (b) every target window of length `H` fits inside the recorded
simulation horizon. This is enforced by a hard `ValueError` if the config
doesn't leave any valid `t` — not a silent truncation.

---

## 2. From raw node fields to a feature vector: the six node types

The graph has 6 node types (Region, Supplier, Material, Plant, Product,
Procurement Order). Each gets its own feature vector, built in two
parts:

- **Static numeric/categorical fields** — one value per node, fixed at
  generation time (e.g. a supplier's `tier`, `industry`).
- **Dynamic rolling-window fields** — computed per node *per time step*
  from the weekly simulation history (e.g. a supplier's mean order
  volume over the last 4/8/12 weeks). Only Supplier, Material, Plant,
  Product have these; Region and Procurement Order are static-only.

These raw fields then go through a **`FeaturePreprocessor`**
(`preprocessing.py`) that turns them into the actual numbers the model
sees. Two fixed rules, applied column by column:

1. **Every numeric column → 2 output columns.** The z-scored value
   `(imputed_value - train_mean) / train_std`, plus a `{col}_missing`
   0/1 flag — always, whether or not that particular column ever
   actually has a missing value in this dataset. This is what the code
   literally does (`output_dim += len(numeric_columns) * 2`), not an
   approximation.
2. **Every categorical column → (vocabulary size seen in training data)
   + 1 output columns.** One one-hot column per distinct category value
   observed in the *train split only*, plus one extra, always-present
   `__UNKNOWN__` bucket column reserved for any category value the model
   might see later that it never saw during training.

So: `output_dim = (num_numeric_columns) × 2 + Σ over categorical columns (train_vocab_size + 1)`.

### 2.1 Full arithmetic, verified against the real documented dims

| Node type | Static numeric | Dynamic numeric | Numeric → ×2 | Categorical column(s) → vocab+1 | **Total** | Real doc value |
|---|---|---|---|---|---|---|
| Region | 6 | 0 | 12 | — | **12** | 12 ✓ |
| Procurement Order | 8 | 0 | 16 | — | **16** | 16 ✓ |
| Plant | 7 | 12 (see below) | 38 | — | **38** | 38 ✓ |
| Product | 7 | 12 (see below) | 38 | `product_category`: 6+1=7 | **45** | 45 ✓ |
| Supplier | 14 | 12 (see below) | 52 | `industry`: 7+1=8 | **60** | 60 ✓ |
| Material | 9 | 9 (see below) | 36 | `material_category`: 7+1=8, `procurement_type`: 3+1=4 | **48** | 48 ✓ |

**Dynamic column counts, from `features.py`'s panel builders, each over
3 rolling windows `[4, 8, 12]` weeks:**

- **Plant** (`_plant_panel`): `production_mean, production_std, production_trend` (3 cols) + `inventory_mean` (1 col) = 4 cols/window × 3 windows = **12**
- **Product** (`_product_panel`): `demand_mean, demand_std, demand_trend` (3 cols) + `backlog_mean` (1 col) = 4 cols/window × 3 windows = **12**
- **Supplier** (`_supplier_panel`): `order_volume, orders_count, delivery_volume, fulfillment_ratio` (4 cols) × 3 windows = **12**
- **Material** (`_material_panel`): `inventory_mean, inventory_std, inventory_trend` (3 cols) × 3 windows = **9**

**Static field lists**, from `STATIC_NUMERIC_FIELDS`/`STATIC_CATEGORICAL_FIELDS` per `NodeType`:

- Region (6 numeric, 0 categorical): the 6 risk-dimension scores.
- Procurement (8 numeric, 0 categorical): `order_quantity, order_value, order_frequency, promised_lead_time, actual_lead_time, urgency, contract_duration, priority`.
- Plant (7 numeric, 0 categorical): `production_capacity, utilization, operating_cost, inventory_capacity, resilience_score, downtime_cost, recovery_rate`.
- Product (7 numeric, 1 categorical): `demand, revenue_per_unit, margin, material_dependency, criticality, substitution_score, backlog`; categorical = `product_category`.
- Supplier (14 numeric, 1 categorical): `tier, capacity, capacity_utilization, reliability, financial_health, lead_time_mean, lead_time_variability, quality_score, inventory_buffer, substitution_availability, geopolitical_exposure, disaster_exposure, cyber_exposure, criticality`; categorical = `industry`.
- Material (9 numeric, 2 categorical): `criticality, substitutability, demand, unit_cost, inventory_level, safety_stock, supplier_count, concentration, required_quantity_per_product`; categoricals = `material_category`, `procurement_type`.

### 2.2 A real subtlety worth knowing cold: `procurement_type`'s vocab is 3, not 2

`procurement_type` can be `None` for a material. `features.py` replaces
that `None` with the literal string `"UNKNOWN"` (no underscores) before
the preprocessor ever sees the column. But the preprocessor's *own*
reserved bucket name is `"__UNKNOWN__"` (double underscores) — a
different string. So that stand-in `"UNKNOWN"` value is **not** absorbed
into the reserved bucket; it is counted as its own ordinary category
alongside `"MTS"` and `"OTS"`. That gives `procurement_type` a real
training vocabulary of **3** categories, which then gets its own `+1`
reserved bucket on top = 4 columns total. This is the one piece of the
arithmetic that isn't obvious from reading either file in isolation — it
only falls out of running both rules together — and it's exactly the
kind of thing worth being able to say precisely in an exam rather than
guessing "2 categories, so 3 columns."

---

## 3. Graph construction (`hetero_graph.py`)

- **Topology is static, features are time-indexed.** The node set and
  edge set are built once from `graph/nodes.csv`/`graph/edges.csv` and
  reused for every prediction time `t`; only the per-node feature
  tensors change between snapshots. This matches the project's design
  choice of "static topology + time-indexed features" rather than
  rebuilding a different graph per week.
- **Node id → tensor index mapping** is a deterministic *natural sort*
  (sorts by each id's trailing integer, so `supplier_2` comes before
  `supplier_10`), so the same benchmark always produces the same mapping
  regardless of row order in the CSV.
- **Reverse edges are added only for the PyG representation returned
  here**, never written back to disk. For each of the graph's 9 real
  edge types, a `rev_<edge_type>` relation is added with source/target
  swapped, so a 2-layer GraphSAGE can propagate information in *both*
  directions — e.g. not just supplier → material → plant, but also
  plant → material → supplier. This adds no new semantic information
  (every reverse edge is implied by an existing forward edge); it's
  purely so message passing isn't one-directional.
- **`HeteroGraphSnapshotBuilder.build(t)`** returns one `HeteroData`
  object: for Region/Procurement it reuses the one precomputed static
  feature tensor; for Supplier/Material/Plant/Product it slices the
  precomputed dynamic feature table at time `t`, reindexes to the
  canonical node order, and raises a hard `ValueError` if that produces
  any `NaN` (i.e. if a node/time combination the snapshot needs wasn't
  actually present in the feature frame — never silently filled).

---

## 4. Model architecture (`graphsage.py::HeteroGraphSAGE`)

```
type-specific input projection (nn.Linear per node type, dim_type -> 128)
            |
HeteroGraphSAGE layer 1  (SAGEConv per relation, mean aggregation)
            |          ReLU + Dropout(0.2)
HeteroGraphSAGE layer 2  (SAGEConv per relation, mean aggregation)
            |          ReLU + Dropout(0.2)
      supplier embeddings only          <- readout_node_type="supplier"
            |
           MLP   (Linear 128->64, ReLU, Dropout(0.2), Linear 64->1)
            |
     raw logit (no sigmoid inside the model)
```

Key real implementation facts:

- **Input projection** (`nn.ModuleDict`): one separate `nn.Linear(dim, 128)` per node type — 6 independent weight matrices, because each node type arrives with a different raw dimensionality (12, 16, 38, 45, 60, 48) and all 6 need to land in the *same* 128-dimensional space before message passing can mix them.
- **Each conv layer is a `HeteroConv`** wrapping one `SAGEConv(128, 128, aggr="mean")` *per edge relation* (forward + reverse, so 18 relation-specific SAGEConv modules per layer, each with its own weights). Within one relation, a node's new representation is: linear-transform(own current embedding) + linear-transform(mean of neighbor embeddings arriving via that relation). `HeteroConv`'s own `aggr="mean"` then controls how a node type combines the (possibly several) messages that arrive via *different* relations into one updated embedding.
- **2 layers total** → a node's final embedding has aggregated information from neighbors up to 2 hops away (e.g. supplier ← material ← plant).
- **No attention, no gating, no per-relation weighting** — explicitly, per the module's own docstring, "to keep this a clean classical baseline." This is a deliberate simplicity choice, not an oversight, and matters if asked "why not GAT?" (GAT/GCN variants do exist in `model_registry.py` as separate, later extensions — this file documents the GraphSAGE baseline specifically).
- **Readout is supplier-only.** After 2 layers of message passing (which does use every node type — the whole graph — to inform every embedding), only the final *supplier* embeddings are passed into the classifier. This matches the task: the label is "is this supplier disrupted," not a label for every node type.
- **MLP classifier**: `Linear(128→64) → ReLU → Dropout(0.2) → Linear(64→1)`. Output is a single raw logit per supplier, not a probability — `forward()` deliberately returns logits (no `sigmoid`) so the training loop can use `BCEWithLogitsLoss` directly (which is more numerically stable than applying sigmoid yourself and then a plain BCE). A probability is only computed later, by explicitly calling `torch.sigmoid` on the logits (done in evaluation code, not inside the model).
- **Real parameter count at `hidden_dim=128, num_layers=2`: 1,221,377** (from `docs/phases/GRAPHSAGE_NEXT_PHASE_SPEC.md` — documented, not re-derived here).

### 4.1 Why `hidden_dim = 128` — the defensible, exam-safe reasoning

- It must be **at least as large as the richest node type's raw input
  dimension** (Supplier = 60) — if `hidden_dim` were smaller than 60, the
  very first `nn.Linear` projection would be a lossy bottleneck, throwing
  away information before message passing even starts.
- 128 is comfortably above that floor while staying a conventional
  power-of-2 size, which keeps the model's total parameter count
  (~1.22M) proportionate to the amount of training data available,
  rather than wildly over-parameterized for a dataset of this size.
- What should **not** be overclaimed in an exam: this value was not
  found by a hyperparameter sweep in this project — it's a reasoned
  default consistent with the data's shape, not an empirically-tuned
  optimum. Say "chosen for architectural reasons" (the two bullets
  above), not "the result of tuning."

### 4.2 `nn.Linear` mechanics (the mechanism behind every projection/MLP step)

Each `nn.Linear(in_dim, out_dim)` stores a weight matrix `W` of shape
`[out_dim, in_dim]` and a bias vector `b` of shape `[out_dim]`, and
computes `output = W @ x + b` for an input vector `x` of shape
`[in_dim]`. Every output value is a weighted sum of *every* input value
plus one bias term — the weights are what training actually learns.
Projecting a 60-dim supplier vector to 128 dims, concretely, means
multiplying it by a `[128, 60]` matrix: 128 independent weighted sums of
the same 60 input numbers, each producing one of the 128 output
coordinates. This is the same operation, just with different matrix
shapes, at every `nn.Linear` in the model — the 6 input projections, the
18×2 SAGEConv internal linears, and the 2 MLP linears.

---

## 5. Loss function and class imbalance handling (`losses.py`)

Supplier disruption is rare — a typical classification imbalance
problem. Handled with:

```python
pos_weight = negative_training_examples / positive_training_examples   # train split ONLY
loss_fn = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(pos_weight))
```

- `pos_weight` up-weights the loss contribution of every positive
  (disrupted) example by that ratio, so the rare positive class isn't
  drowned out by the much more common negative class.
- Computed **strictly from the training split** — never from validation
  or test targets — to avoid leaking split-specific class balance into
  the loss.
- Falls back to `pos_weight = 1.0` (no reweighting) only in the
  degenerate case of zero positives in train — a split-sanity guard, not
  a real modeling choice, and the raw counts are always printed so this
  is never silent.
- The real experiment run used `class_weighting = "balanced"` (i.e. this
  reweighting was actually turned on), not `"none"`.

---

## 6. Training loop mechanics (`train.py::train_graphsage`)

- **One epoch = one forward/backward pass per distinct training-time
  snapshot**, not per individual (supplier, time) row. Each snapshot
  already contains predictions for *every* supplier the label table has
  an example for at that `t` in a single forward call, so looping over
  `t` values (shuffled each epoch) is looping over all training examples
  exactly once.
- **Validation** runs after every epoch, no gradient (`torch.no_grad()`),
  over every validation-time snapshot, concatenating all supplier
  logits/targets across those times before computing metrics —
  `torch.sigmoid` (not a hand-rolled `1/(1+exp(-x))`) converts logits to
  probabilities, chosen specifically to avoid overflow instability for
  large-magnitude logits.
- **Early stopping watches validation PR-AUC** (precision-recall AUC —
  appropriate for an imbalanced task, unlike plain accuracy or ROC-AUC).
  If PR-AUC doesn't improve for `early_stopping_patience` consecutive
  epochs, training stops early and the model's **best-epoch weights**
  (deep-copied the moment they were the new best, not the final epoch's
  weights) are restored before returning. **Test data is never touched
  anywhere in this training module** — only train and validation.
- **A documented nondeterminism pitfall**: `torch.manual_seed` alone does
  **not** make results reproducible on this project's environment,
  because PyTorch ships nondeterministic-by-default implementations for
  some ops (`scatter_add_`/`index_add_` on CPU, used internally by
  `torch_geometric`'s `HeteroConv` aggregation and every encoder's
  `propagate()` step) that this training loop depends on every forward
  pass. This was discovered the hard way: the *same* seed, config, and
  code produced three different results after the project's torch build
  changed from a CPU-only build to a CUDA-enabled build — the CPU-only
  build happened to take torch's deterministic path by chance, not
  because determinism was ever actually enforced. The fix,
  `torch.use_deterministic_algorithms(True)` plus setting
  `CUBLAS_WORKSPACE_CONFIG` before any CUDA context initializes, is now
  baked into `set_seed()`.

---

## 7. Real measured results (from an actual experiment run)

Source: `experiments/classical_gnn/20260905T100856Z_crossdataset_seed43_to_seed44_seed42/` — real artifacts, not estimates.

**Real hyperparameters used** (`config.yaml`): `hidden_dim=128`,
`num_layers=2`, `dropout=0.2`, `aggregation=mean`, `lr=0.001`,
`weight_decay=0.0001`, `epochs=2`, `class_weighting=balanced`,
`split.strategy=temporal`, `rolling_windows=[4,8,12]`,
`min_history_periods=12`, `prediction_horizon=4`.

**Within-seed performance** (train/val/test all drawn from the same
generated dataset, split only by time — `metrics_within_seed.json`):
a healthy PR-AUC, precision, and recall on held-out *future weeks of the
same world*.

**Cross-dataset generalization** (model trained on one seed, evaluated
on data generated with different seeds — `metrics_cross_dataset.json`):
**PR-AUC collapsed from 0.717 to 0.052** — a dramatic drop. This is the
real, measured answer to "does this generalize to a different random
world, not just a different time window in the same one?" — it does
not, at least not with this setup. This result is exactly why the
project's seed-based generalization testing methodology exists: a
within-seed number alone would have overstated how well the model
actually works, and this is the concrete evidence for that claim rather
than an assumption.

---

## 9. The 2-hop receptive field limit — what it means for disruptions farther away, and whether more time changes that

A natural follow-up question (the kind an examiner would ask): *"this model only has a 2-hop receptive field — what about a disruption that originates farther away than that? Does the simulation running over more weeks let the model eventually catch it?"* This section is the complete, honest answer.

### 9.1 The real hop-distance table for this graph (corrected)

Treating the 9 real edge types as undirected connections (information can travel either way, via the forward relation or its added reverse), a breadth-first search from Supplier gives:

| Node type | Shortest distance from Supplier | Path |
|---|---|---|
| Material | 1 hop | `supplier_material` |
| Procurement | 1 hop | `supplier_procurement` |
| Region | 1 hop | `supplier_region` |
| Plant | 2 hops | via Material (`material_plant`) — also via Procurement or via Region |
| Product | 2 hops | via Region (`product_region`) |

**Region acts as a hub**: it connects directly to Supplier, Plant, *and* Product (`supplier_region`, `plant_region`, `product_region` are all 1-hop-from-Region edges). Because of this hub role, every one of the 6 node types in this specific graph happens to land within exactly 2 hops of Supplier — there is no node type here that a 2-layer model structurally cannot reach. (An earlier, less careful pass at this only traced the `Supplier → Material → Plant → Product` path and concluded Product was 3 hops away and unreachable — that was wrong; the shorter `Supplier → Region → Product` path, 2 hops, was missed. This is a useful cautionary example of why a receptive-field claim needs a full BFS over *all* edges, not just the most obvious path.)

### 9.2 Why the 2-hop limit is still worth discussing, even though nothing here exceeds it

The limit is a general, architecture-level property — `num_layers=2` means *any* graph given to this model has a hard 2-hop ceiling, regardless of whether this particular 6-node-type graph happens to fit inside it. If this project's ontology ever grew a 7th node type sitting one step past Product (e.g. a hypothetical "customer" node connected only to Product), that new node type would be exactly the kind of "farther than 2 hops" case this section discusses — genuinely unreachable by message passing, by construction.

### 9.3 Does running the simulation for more weeks expand this reach? No — and here is exactly why

Each prediction time `t` is an **independent forward pass**. `train.py` builds one `HeteroData` snapshot per `t` and calls `model(data.x_dict, data.edge_index_dict)` fresh every time — there is no recurrence, no LSTM, no hidden state carried from week `t` into week `t+1`. The model has no memory of previous weeks *inside the network itself*. So the 2-hop ceiling does not erode, accumulate, or loosen with time — it is exactly as tight in week 100 of the simulation as it is in week 1. This must be stated with confidence, not hedged: it is a direct, verifiable consequence of the training loop's structure, not a subtle approximation.

### 9.4 The one real channel through which a farther disruption can still leave a trace — and its limits

This is a *separate* mechanism from message passing, and it is the honest, complete answer to "but surely something farther away still matters eventually":

The dataset is not a static graph — it is a running weekly **operations simulation** with real cause-and-effect: a shortage reduces a plant's production → reduces its material consumption → changes its reorder volume → changes what it orders from its material's supplier (`operations/production.py`, `operations/procurement.py`). If a disruption occurs farther away than the model's receptive field, and it is severe enough to alter these real operational quantities, that alteration can eventually show up **directly in the target node's own recorded history** — not because the graph carried it that far, but because the node's own data already absorbed it before the model ever runs. This is a genuine, legitimate channel, but it is conditioned on three things all being true simultaneously:

1. **The cascade has to move one of the specific tracked dynamic statistics.** For Supplier, that is only `order_volume, orders_count, delivery_volume, fulfillment_ratio` (§2.1 above). A real, severe disruption that does not move one of these four numbers is invisible to the model no matter how real it is.
2. **It has to arrive within the rolling window actually used** — `[4, 8, 12]` weeks (`min_history_periods` etc.). A ripple that takes longer than 12 weeks to reach the target node's own order history falls outside every window the model ever looks at.
3. **This is not the GNN "learning to see further."** The network's own spatial reach stays fixed at exactly 2 hops forever (§9.3). What changes over time is only the *raw input data* — the simulation's own physics quietly carrying a trace of a distant event back through real orders and deliveries, independent of the model's architecture.

### 9.5 If the goal were to make the architecture itself reach farther (forward-looking, not implemented)

Three standard options, none of which were implemented here, since this model is deliberately kept a "clean classical baseline" (§4):

- **Add a 3rd message-passing layer** (`num_layers=3`) — receptive field grows to 3 hops, at the cost of the over-smoothing and parameter-count tradeoffs already discussed in §4.1.
- **Add a "virtual global node"** connected to every other node — a common trick for long-range dependencies in GNNs, letting any two nodes exchange information in 2 hops via the hub regardless of their real graph distance.
- **Explicitly engineer a distance-weighted feature** that summarizes graph-wide risk and feed it directly into the node's input vector, rather than relying on message passing to discover it on its own.

### 9.6 One-paragraph version for an oral exam

"The model's message passing has a hard receptive field of exactly 2 hops, every single week, and this never expands with time — each week's prediction is an independent forward pass with no memory of previous weeks. A disruption farther away than that is invisible to the graph-structural channel, full stop. The only way a farther disruption can still leave a trace is indirectly, through the simulation's own real operational feedback loop — if it is severe enough to alter the target node's own tracked order/delivery statistics within the rolling window used, that trace shows up in the node's own input data before the model ever runs, which is a data phenomenon, not the network compensating for its own limitation. In this specific 6-node-type graph, this limitation turns out not to bite, because Region acts as a hub connecting Supplier, Plant, and Product all within 2 hops — but the underlying constraint is real and would matter immediately if the graph ever grew a node type sitting farther out."

---

## 10. One-paragraph summary (for a verbal exam answer)

The model is a 2-layer heterogeneous GraphSAGE: each of the 6 node
types' raw, preprocessed feature vector (sizes 12/16/38/45/60/48,
produced by always doubling numeric columns into value+missing-flag
pairs and one-hot-plus-UNKNOWN-encoding categoricals) is projected by
its own `nn.Linear` into a shared 128-dimensional space; two rounds of
mean-aggregated SAGEConv message passing (over both real and added
reverse edges, so information flows in both directions) then let every
node type influence every other connected node type's embedding; only
the resulting supplier embeddings are read out, through a small MLP,
into one raw logit per supplier per time step, trained with a
class-imbalance-corrected `BCEWithLogitsLoss` to predict whether that
supplier will be disrupted at any point in the next 4 weeks — with early
stopping on validation PR-AUC, test data held out entirely. The real,
measured result is strong within-seed (same generative world, future
time window) but collapses under cross-dataset evaluation (a genuinely
different random world), which is the actual, demonstrated limitation
of this classical baseline — not a hypothetical one.
