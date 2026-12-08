# Data Scientist Workspace — README

A static HTML/CSS/JS UI/UX prototype of the Data Scientist workspace for the
Quantum Supply Chain Intelligence platform — a research-grade environment
for classical GNN experimentation (GraphSAGE, GAT, GCN) on the
SupplierRisk-QGNN dataset. **No backend is implemented.** All experiment
results, training curves, HPO trials and statistical tests are illustrative
mock data generated deterministically in-browser (seeded PRNGs), clearly
labeled as such throughout.

## Workspace structure

| # | Module | File | Purpose |
|---|---|---|---|
| A | ML Overview | `index.html` | Cross-module status: registered models, active/queued experiments, best PR-AUC, GPU utilization, recent activity. |
| B | Dataset & Graph Selection | `dataset-selection.html` | Pick a published dataset version, inspect its graph metadata, splits, class imbalance and a structure preview before training. |
| C | GNN Architecture Studio | `architecture-studio.html` | Choose GraphSAGE/GAT/GCN and configure it — each architecture exposes its own relevant fields (e.g. attention heads only for GAT), plus a shared training-config panel. |
| D | Architecture Visualization | `architecture-visualization.html` | Step through 9 stages of how a prediction is produced, with an animated message-passing diagram and operational/technical explanations per stage. |
| E | Experiment Manager | `experiment-manager.html` | Create, queue, monitor, reproduce and cancel training experiments; multi-seed support. |
| F | Hyperparameter Optimization | `hyperparameter-optimization.html` | Search-space configuration (grid/random/Bayesian/Optuna), trial history, best trial, parameter importance. |
| G | Training Monitor | `training-monitor.html` | Live(-looking) loss/metric/gradient/LR curves, epoch progress, GPU/CPU/RAM usage, convergence and early-stopping status. |
| H | Evaluation Studio | `evaluation-studio.html` | Confusion matrix, PR/ROC curves, an interactive classification-threshold slider, a calibration curve, and FP/FN error analysis. |
| I | Model Comparison | `model-comparison.html` | Architecture-vs-architecture comparison, the ablation study, and a performance-vs-training-cost view. |
| J | Statistical Analysis | `statistical-analysis.html` | Per-seed distributions (box/violin), mean/std/95% CI, Welch's t-test + Holm correction, effect sizes, a significance matrix. |
| K | Explainability | `explainability.html` | Per-node SHAP-style feature contributions, an ego-graph of influential neighbors, global feature importance, error-by-risk-subgroup. |
| L | Model Registry | `model-registry.html` | Model versions with full provenance, promotion/rollback, and publishing frozen embeddings to the Quantum Engineer workspace. |

Shared assets (`../assets/`):
- `js/ds-data.js` — the single source of mock data every DS screen reads
  from: architecture config schemas (field lists per architecture, so
  Architecture Studio's form is generated, not hand-duplicated per
  architecture), 5 experiment groups each with a full array of per-seed
  metrics (so Statistical Analysis's numbers are the same seeds shown
  everywhere else), 40 HPO trials, 6 model registry entries, 3 dataset
  versions.
- `js/ds-viz.js` — `renderDistributionPlot` (box plot with per-seed jittered
  points, or a violin/KDE-silhouette mode), `renderMessagePassing` (the
  animated SVG diagram), and `welchTTest`/`holmCorrection` (the statistics
  behind Statistical Analysis's significance table).
- Reused from elsewhere in the prototype: `graph-visualization.js`
  (`QSCGraph`, the tiered graph renderer, for Dataset & Graph Selection's
  structure preview), `charts.js` (`QSCCharts`, the Chart.js wrapper),
  `sme-viz.js` (`SMEViz.initHeatmap`, for the significance matrix).
- Cytoscape.js (CDN) powers Explainability's neighborhood ego-graph.

## Primary workflows

### 1. Select Dataset → Inspect Graph → Configure GNN → Run Training → Monitor → Evaluate → Compare Seeds → Statistical Analysis → Register → Publish Embeddings

1. **Dataset & Graph Selection** — pick a version, confirm it's
   "Compatible", review the split/class-imbalance/graph preview.
2. **GNN Architecture Studio** — pick an architecture, configure its fields
   (only the fields relevant to that architecture appear), set training
   hyperparameters, inspect individual layers.
3. **Architecture Visualization** — optionally step through how that
   architecture turns a node's neighborhood into a prediction before
   committing to a run.
4. **Experiment Manager** — launch the experiment (optionally with
   multiple seeds), track it in the queue.
5. **Training Monitor** — watch loss/metric curves, resource usage and
   convergence live.
6. **Evaluation Studio** — once complete, inspect the confusion matrix,
   PR/ROC curves, adjust the classification threshold, check calibration,
   and look at specific false positives/negatives.
7. **Model Comparison** and **Statistical Analysis** — compare this run
   against other architectures/configs, and — critically — treat a single
   run's PR-AUC as a single data point: Statistical Analysis's per-seed
   distributions, confidence intervals and Holm-corrected significance
   tests are what actually support a "architecture A beats architecture B"
   claim.
8. **Model Registry** — register the model with its full provenance
   (architecture, dataset version, seed(s), hyperparameters, metrics,
   checkpoint), promote it to production if it's the new best.
9. **Publish embeddings** — from the registry, publish the production
   model's frozen 64-dim node embeddings; this is the artifact the
   **Quantum Engineer** workspace's Embedding Inspector / Circuit Designer
   consumes for angle encoding. The Data Scientist does not configure any
   quantum circuit — that functionality lives entirely in the Quantum
   Engineer workspace.

### 2. Select GraphSAGE Model → Generate Frozen Embeddings → Version → Publish to Quantum Engineer

A narrower version of the above, for when the architecture choice is
already settled (GraphSAGE is the production baseline in this prototype's
mock data) and the goal is specifically to hand off embeddings:

1. **Model Registry** — find the GraphSAGE production model.
2. Its drawer shows **Embeddings published: Yes/No** — if not yet
   published, **Publish embeddings to Quantum Engineer** does so.
3. A direct link from the drawer (**View in Quantum Engineer**) jumps to
   that workspace's Embedding Inspector, which is the explicit, visible
   cross-persona handoff point the prototype demonstrates.

### 3. Explain a prediction → Investigate an error

1. **Explainability** — pick a node, read its SHAP-style feature
   contributions and influential-neighbor ego-graph.
2. **Evaluation Studio**'s Error Analysis tab is where the same kind of
   node would show up if it were a false positive/negative, with an
   error-rate-by-tier breakdown for spotting systematic weaknesses (e.g.
   the model erring more often on one supplier tier than another).

## What this prototype does not do

- No real backend, training job, or GPU — every chart is seeded mock data,
  and "Run training"/"Launch sweep"/"Promote" buttons update in-page state
  only, which resets on reload.
- No real statistics library — Welch's t-test uses a normal approximation
  to the t-distribution (fine for illustrating the Holm-correction
  workflow, not for real small-sample inference).
- No real SHAP/GNNExplainer — Explainability's feature contributions are a
  seeded mock shaped to sum consistently to the node's displayed
  prediction, not a real attribution computation.
- No real checkpoint storage — "Checkpoint" filenames/sizes in the
  registry are illustrative strings, not actual files.

See `DATA_API_MAPPING.md` in this folder for what a real backend would need
to provide per module.
