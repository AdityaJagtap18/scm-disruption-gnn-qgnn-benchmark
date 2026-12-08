# 04 — GNN & ML Research Audit

**Modules Audited:** `src/scm_dataset/modeling/{graphsage,gat,gcn,model_registry,baselines,metrics,calibration,calibration_analysis,recalibration,significance,effect_size,early_warning_metrics,risk_ranking_metrics,representation_analysis,dataset_comparison}.py`, `src/scm_dataset/modeling/qgnn_research_validation/{statistics,nonlinear_control}.py`, `configs/*.yaml`, `experiments/classical_gnn/`.

---

## 1. GNN Architecture Implementations

All three classical GNN encoders share an identical integration contract (`encode(x_dict, edge_index_dict)` and `forward(x_dict, edge_index_dict) -> raw logits [num_suppliers]`) and are dispatched via `modeling/model_registry.py::build_model(name, **kwargs)`.

| Attribute | GraphSAGE (`modeling/graphsage.py`) | GAT (`modeling/gat.py`) | GCN (`modeling/gcn.py`) |
|---|---|---|---|
| **Model Class** | `HeteroGraphSAGE(nn.Module)` | `HeteroGAT(nn.Module)` | `HeteroGCN(nn.Module)` + custom `BipartiteGCNConv(MessagePassing)` |
| **Framework** | PyTorch 2.14 + PyG 2.8 (`HeteroConv`, `SAGEConv`) | PyTorch 2.14 + PyG 2.8 (`HeteroConv`, `GATConv`) | PyTorch 2.14 + PyG 2.8 (`HeteroConv`, custom `MessagePassing`) |
| **Input Requirements** | `x_dict` (6 node types), `edge_index_dict` (18 bipartite relations: 9 fwd + 9 `rev_*`) | Same | Same |
| **Node Feature Dims** | Dynamic per preprocessed node type (`supplier` full = 60-dim in benchmark; projected via `ModuleDict` `Linear(dim, hidden_dim)`) | Same | Same |
| **Edge Handling** | Unweighted `SAGEConv` per relation, `HeteroConv(..., aggr="mean")` across relations | `GATConv(..., add_self_loops=False, concat=False, residual=True)` per relation; `HeteroConv(..., aggr="mean")` | Custom `BipartiteGCNConv` (`deg(src)^-0.5 * deg(dst)^-0.5`, `lin_root(x_dst)`, `aggr="add"` per relation, `aggr="mean"` across relations). Stock `GCNConv` fails on bipartite relations |
| **Hidden Dims & Layers** | `hidden_dim=128`, `num_layers=2` (configurable) | `hidden_dim=128`, `num_layers=2` (configurable) | `hidden_dim=128`, `num_layers=2` (configurable) |
| **Aggregation / Attention** | `aggregation="mean"` (`SAGEConv` root weight enabled) | `num_heads=4`, `concat=False` (averaged), attention dropout `0.20` | Symmetric degree normalization + `lin_root` |
| **Dropout & Normalization** | `Dropout(0.20)` + `ReLU` after each conv layer; **no BatchNorm/LayerNorm** | Same | Same |
| **Output & Head** | `Linear(128, 64) -> ReLU -> Dropout(0.20) -> Linear(64, 1)` on `readout_node_type="supplier"` (raw logit) | Same | Same |
| **Loss & Optimizer** | `BCEWithLogitsLoss(pos_weight=neg/pos)` (`losses.py`), `Adam(lr=1e-3, wd=1e-4)` | Same | Same |
| **Training Entry Point** | `train.train_graphsage()` / `scripts/run_graphsage_experiment.py` | Same (via `configs/gat*.yaml`) | Same (via `configs/gcn*.yaml`) |
| **Inference / Checkpoint** | `evaluate.generate_predictions()` / `model.pt` (`state_dict`) | Same | Same |
| **Reusability** | `IMPLEMENTED_AND_WORKING` — cleanly decoupled `nn.Module` | `IMPLEMENTED_AND_WORKING` — cleanly decoupled `nn.Module` | `IMPLEMENTED_AND_WORKING` — cleanly decoupled `nn.Module` |

> **Important Gap vs. UI (`ds-data.js`):** The UI Architecture Studio exposes knobs for `activation` (`GELU`, `LeakyReLU`, `ELU`), `norm` (`BatchNorm`, `LayerNorm`), `residual` toggle, `concatHeads` toggle, `sampleSize` (`NeighborLoader`), and `output` embedding dim (`32`/`64`). In actual code, activation (`ReLU`), no norm, `residual=True` (GAT), `concat=False` (GAT), and full-graph message passing (no neighbor sampling) are hardcoded in `graphsage.py`, `gat.py`, and `gcn.py`.

---

## 2. Complete ML Pipeline Diagram

```mermaid
flowchart LR
    B["Benchmark Dir\n(data/benchmark/<id>)"] --> Load["data.py::load_benchmark()\nValidates CSVs & graph"]
    Load --> Audit["features.py::audit_feature_sources()\nChecks feature_audit.csv"]
    Audit --> Feat["features.py::build_feature_frames()\nStatic + 4/8/12w rolling + t-1 lag"]
    Feat --> Ex["features.py::build_prediction_examples()\nY = max(disrupted[t+1..t+4])"]
    Ex --> Split["pipeline.py::build_split_assignment()\ntemporal | scenario | severity"]
    Split --> Prep["preprocessing.py::FeaturePreprocessor\nTrain-only median/z-score/onehot"]
    Prep --> Snap["hetero_graph.py::HeteroGraphSnapshotBuilder\nStatic edges + per-t HeteroData"]
    Snap --> Train["train.py::train_graphsage()\nFull-snapshot epoch loop (CPU)\nAdam + weighted BCE + Val PR-AUC ES"]
    Train --> Eval["evaluate.py::evaluate_experiment()\nVal threshold + metrics + calibration\n+ onset_breakdown + ranking"]
    Eval --> Save["Run Dir (experiments/classical_gnn/<run_id>/)\nmodel.pt, preprocessing/, metrics.json,\npredictions.csv, supplier_risk_ranking.csv"]
    Save --> Frozen["graph_embedding_reduction.py\nextract_supplier_embeddings() -> 128-D (RAM)"]
```

---

## 3. Evaluation, Statistical Analysis & Explainability Audit

### 3.1 Classification, Calibration & Operational Metrics (`IMPLEMENTED_AND_WORKING`)

- **Classification & Thresholding (`metrics.py`):** PR-AUC (`average_precision_score`), ROC-AUC, precision, recall, F1, balanced accuracy, accuracy, Brier score, confusion matrix (`tp/fp/fn/tn`). Validation-only threshold selection supports `fixed`, `f1_optimal`, `recall_constrained`, `precision_constrained`.
- **Calibration & Post-Hoc Recalibration (`calibration.py`, `recalibration.py`, `calibration_analysis.py`):** ECE (10-bin), Brier score, reliability curve bins (`curve`), temperature scaling (`fit_temperature_scaling`), Platt scaling (`fit_platt_scaling` via `sklearn._SigmoidCalibration` with `_EPS = 1e-300`), severity-grouped calibration, Spearman rank correlation.
- **Operational & Early-Warning Diagnostics (`evaluate.py`, `early_warning_metrics.py`, `risk_ranking_metrics.py`):**
  - `disruption_onset_breakdown` (separates `already_ongoing` vs `fresh_onset` positives — central research diagnostic showing `fresh_onset` recall ≈ 0%).
  - `temporal_variation_summary` (detects degenerate static-feature predictions).
  - `compute_warning_times`, `precision_at_recall`, `recall_at_precision`, `false_alarms_per_window`, `precision_recall_at_k_percent`.

### 3.2 Research-Grade Statistical Analysis (`IMPLEMENTED_AND_WORKING`)

- **Multi-seed aggregation:** `scripts/run_graphsage_experiment.py`, `run_significance_tests.py`, `run_effect_sizes.py`, `run_stage1_statistical_validation.py`.
- **Hypothesis tests (`significance.py`, `qgnn_research_validation/statistics.py`):** Paired t-test (`ttest_rel`), Wilcoxon signed-rank (`wilcoxon`), Welch's unpaired t-test (`ttest_ind(equal_var=False)`), paired sign-flip permutation test (`paired_permutation_test`), Holm-Bonferroni (`holm_bonferroni_correction`), Bonferroni (`bonferroni_correction`).
- **Effect sizes & CIs (`effect_size.py`):** Paired Cohen's d, Hedges' g (`n < 20`), unpaired Cohen's d, Cliff's delta, bootstrap CIs (10,000 resamples, paired & unpaired), median/IQR, jackknife leave-one-out sensitivity.
- **Reproducibility of published results:** Experiment run directories preserve `config.yaml`, `run_metadata.json` (`git_commit`, `seed`, `config_hash`, software versions), `preprocessing/*.json`, and `model.pt`. Re-running `evaluate_graphsage.py --run-dir <dir>` deterministically reproduces metrics.

### 3.3 Explainability (`MISSING` for Classical GNN / Node-Level XAI)

| Explainability Capability | Status | Evidence |
|---|---|---|
| Feature importance (SHAP / Permutation) | `MISSING` | `shap` is not installed; zero SHAP code exists. |
| Node-level explanations & neighborhood ego-graph contributions | `MISSING` | `GNNExplainer` / `PGExplainer` are not implemented. |
| Attention weights extraction (GAT) | `MISSING` | `HeteroGAT` uses `GATConv`, which supports `return_attention_weights=True`, but `gat.py::encode()`/`forward()` never requests or returns attention weights. |
| Prediction confidence / calibration | `IMPLEMENTED_AND_WORKING` | Raw probabilities + Platt/temperature recalibration scripts (`scripts/run_recalibration*.py`), though not exposed as an inference service. |
| Quantum intermediate representation inspection | `IMPLEMENTED_AND_WORKING` | `qgnn_research_validation/representation_extraction.py` extracts `reduced_embedding`, `encoded_quantum_input`, `quantum_expectation_values`, `prediction_logit/probability` for research scripts. |
