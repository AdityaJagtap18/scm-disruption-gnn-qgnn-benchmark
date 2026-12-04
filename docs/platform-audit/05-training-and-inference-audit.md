# 05 — Training, Hyperparameter Optimization & Inference Audit

**Modules Audited:** `src/scm_dataset/modeling/{train,evaluate,baselines,pipeline,losses,qgnn,qgnn_v2,quantum/train}.py`, `scripts/{train_graphsage,evaluate_graphsage,run_graphsage_experiment}.py`.

---

## 1. Model Training Pipeline Audit (`src/scm_dataset/modeling/train.py`)

| Feature | Status | Code Evidence & Constraints |
|---|---|---|
| Training & validation loops | `IMPLEMENTED_AND_WORKING` | `train_graphsage(prepared, seed)` iterates over train snapshots `t` (shuffled per epoch via `random.Random(seed)`), evaluates full validation split every epoch. |
| Test evaluation isolation | `IMPLEMENTED_AND_WORKING` | Test split is never read in `train.py`; evaluated once in `evaluate.py::evaluate_experiment()`. |
| Full-batch vs. mini-batch | `IMPLEMENTED_AND_WORKING` | Classical GNNs run **full-graph snapshot per timestep `t`** (`HeteroGraphSnapshotBuilder.build(t)` -> 2,670 nodes). Flat quantum/classical heads (`qgnn_v2.train_v2_head`, `quantum/train.py`) use **mini-batching** (`batch_size=2048`) over `(supplier, time)` rows. |
| Early stopping | `IMPLEMENTED_AND_WORKING` | Watches `validation_pr_auc` with `early_stopping_patience=10`; restores `best_state = copy.deepcopy(model.state_dict())`. |
| Learning-rate scheduling | `MISSING` | Uses `torch.optim.Adam(lr=0.001, weight_decay=0.0001)` with **no LR scheduler** (despite `ReduceLROnPlateau` appearing in UI `ds-data.js`). |
| Loss & class imbalance handling | `IMPLEMENTED_AND_WORKING` | `losses.py::build_loss("balanced", train_targets)` computes `pos_weight = negatives / positives` on train split only for `BCEWithLogitsLoss`. |
| Checkpoint saving & model loading | `IMPLEMENTED_AND_WORKING` | Saves `model.pt` (`state_dict`), `config.yaml`, `preprocessing/*.json`, `training_history.csv`, `run_metadata.json`. Reloaded by `evaluate_graphsage.py` and `graph_embedding_reduction.py::load_frozen_encoder()`. |
| Training resumption | `MISSING` | Only `model.state_dict()` is saved at end of training; optimizer state, epoch counter, and RNG states are not checkpointed mid-run. |
| Random seed determinism | `IMPLEMENTED_AND_WORKING` | `set_seed(seed)` sets `random`, `np.random`, `torch.manual_seed`, `torch.use_deterministic_algorithms(True)`, and `CUBLAS_WORKSPACE_CONFIG=:4096:8`. |
| GPU execution & CPU fallback | `REQUIRES_REFACTORING` | **Classical GNN training runs strictly on CPU.** `train.py` and `evaluate.py` never call `.to(device)` even though `torch.cuda.is_available() == True` (`NVIDIA GeForce RTX 5060 Ti`, `torch 2.14.0+cu130`). |
| Programmatic invocation | `IMPLEMENTED_AND_WORKING` | Yes — `load_config()` -> `prepare()` -> `train_graphsage()` -> `evaluate_experiment()` can be called directly from Python without notebooks. However, it has no async progress callback/hook, no cancellation token, and prints to stdout. |

---

## 2. Hyperparameter Optimization (HPO) Audit

| Capability | Status | Evidence |
|---|---|---|
| Grid search / Random search | `MISSING` | No automated search loop exists (`configs/` has manual per-experiment YAMLs only). |
| Bayesian optimization / Optuna | `MISSING` | `optuna` is not installed in `.venv`, not in `pyproject.toml`, and has 0 references in `src/` and `scripts/`. |
| Search-space definitions, trial scheduling, trial persistence, best-trial selection, failed-trial handling | `MISSING` | Only exists as seeded mock array `DSData.hpoTrials` in `UI design/quantum-supply-prototype/assets/js/ds-data.js`. |

---

## 3. Inference & Prediction Serving Audit

| Capability | Status | Evidence & Gap |
|---|---|---|
| Offline batch evaluation on saved run | `IMPLEMENTED_AND_WORKING` | `scripts/evaluate_graphsage.py --run-dir <dir>` loads `config.yaml`, `preprocessing/`, and `model.pt`, runs `evaluate_experiment()`, and outputs `predictions.csv` + `supplier_risk_ranking.csv`. |
| Standalone inference on new / live snapshot data (without full benchmark labels) | `MISSING` | `evaluate.py::generate_predictions()` requires `PreparedData` built via `pipeline.prepare()`, which calls `_check_supplier_label_alignment()` and requires `labels/supplier_labels.csv`, `splits/*.csv`, and `feature_audit.csv` on disk. **There is no label-free inference pipeline (`predict(graph, operations_window)`)** for production SME usage! |
| Model serving endpoint (REST/gRPC) | `MISSING` | No FastAPI/Flask/Spring service loads `model.pt` for online/on-demand inference. |
| Prediction persistence & versioning | `PARTIALLY_IMPLEMENTED` | Saved only as flat `predictions.csv` and `supplier_risk_ranking.csv` inside timestamped `experiments/*/<run_id>/` folders. Not stored in PostgreSQL or tied to an operational prediction version ID. |
| Threshold configuration & model selection | `PARTIALLY_IMPLEMENTED` | `ThresholdConfig` (`fixed`, `f1_optimal`, `recall_constrained`, `precision_constrained`) works at evaluation time; dynamic threshold re-slicing via API (`GET /runs/{id}/evaluate?threshold=`) does not exist. |
| Prediction explanations (per-supplier why) | `MISSING` | No SHAP, GNNExplainer, or feature-attribution output is attached to predictions. |
