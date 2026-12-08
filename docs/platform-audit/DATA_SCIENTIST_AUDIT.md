# Data Scientist Persona Audit

| Workflow | UI | Backend/Python | Status | Evidence |
|---|---|---|---|---|
| Dataset selection | Mock (`dataset-selection.html`) | `GET /api/v1/projects/{id}/datasets` exists (lists real `dataset_versions`), but training's `benchmark_dataset_id` input is a free string naming an on-disk benchmark, not linked to a `dataset_versions` row — see `BLOCKERS_AND_DEPENDENCIES.md` | **PARTIALLY_IMPLEMENTED** | `V4__models_benchmark_dataset_id.sql` |
| GraphSAGE / GAT / GCN configuration | Mock (`architecture-studio.html`) | **Real** — `gnn_training_adapter.build_config` accepts `architecture` + `hyperparameters` (hidden_dim, num_layers, dropout, aggregation, num_heads, learning_rate, epochs, early_stopping_patience) and dispatches via the real, unmodified `model_registry` | **END_TO_END_VERIFIED at the Python-pipeline level** | `gnn_training_adapter.py`, `test_gnn_training_adapter.py` (all 3 architectures, real training run) |
| Experiment creation | Mock (`experiment-manager.html`) | `POST /api/v1/projects/{id}/models/train` creates a real `models` row + submits a real Celery task | **TESTED_IN_ISOLATION** | `ModelController.java`, `ModelTrainingFlowIntegrationTest` |
| Model training | Mock | **Real training** (`modeling.train.train_graphsage`), unmodified, verified against the real `scm_v1_black_swan_seed43` benchmark this session, including the new `hetero_graphsage_residual` variant | **END_TO_END_VERIFIED at the Python-pipeline level** | `gnn_training_adapter.py` |
| Training progress monitoring | Mock (`training-monitor.html`) | Celery `update_state` + `ModelTrainingJobPoller` → `jobs.progress_pct` → `GET /api/v1/jobs/{id}/events` (SSE) — real mechanism, not connected to any UI, and the SSE stream itself has no dedicated test (see `BACKEND_AUDIT.md`) | **IMPLEMENTED**, untested end-to-end | `JobController.java` |
| Experiment history | Mock | `GET /api/v1/projects/{id}/models` returns real `models` rows once any exist | **TESTED_IN_ISOLATION** | `ModelController.java` |
| Model evaluation (PR-AUC, ROC-AUC, precision, recall, F1) | Mock (`evaluation-studio.html`) | **Real** — `modeling.evaluate.evaluate_experiment`, unmodified, feeding real numbers into the `models.metrics` JSONB column via `ModelTrainingJobPoller.applyToModel` | **END_TO_END_VERIFIED at the Python-pipeline level**; the backend-side JSONB write is tested with the Celery response mocked | `ModelTrainingJobPollerTest` |
| Model comparison | Mock (`model-comparison.html`) | No dedicated comparison endpoint; would currently require fetching multiple `models` rows and comparing client-side (not implemented anywhere) | **NOT_STARTED** | — |
| Statistical analysis | Mock (`statistical-analysis.html`) | **Real, unused by the platform**: `modeling.significance` (Welch's t-test, Holm-Bonferroni) and `modeling.effect_size` (Cohen's d, bootstrap CI) are real, tested research modules, reused directly in this session's GNN-diagnostics work (`docs/research/oversmoothing-mitigation/STATISTICAL_ANALYSIS.md`) — but have no platform API exposing them | **IMPLEMENTED (research), NOT_STARTED (platform)** | `modeling/significance.py`, `modeling/effect_size.py` |
| Checkpoint management | Mock | `gnn_training_adapter.train_gnn` saves a real `torch.save` checkpoint + `architecture.json` + `FeaturePreprocessor` to `ARTIFACT_STORAGE_DIR`; `models.checkpoint_path` records the path | **IMPLEMENTED**, tested only to a `tmp_path`, never the production artifact volume | `gnn_training_adapter.py` |
| Model registry | Mock (`model-registry.html`) | `models` table + `stage` field (staging/production/archived) exist; **nothing ever transitions a model's stage** — no promotion endpoint exists | **PARTIALLY_IMPLEMENTED** | `GnnModel.java` |
| Model promotion | Mock | **NOT_STARTED** — no endpoint to change `models.stage` | **NOT_STARTED** | — |
| Embedding generation and publishing | Mock | `src/scm_dataset/modeling/graph_embedding_reduction.py` (real, research-side: `load_frozen_encoder`, `extract_supplier_embeddings`) exists and is exactly what the task's P0-6 embedding artifact needs to wrap — **no platform adapter exists** | **NOT_STARTED** (platform); the research code it would wrap is real and tested | `graph_embedding_reduction.py` |
| Explainability | Mock (`explainability.html`) | No SHAP/GNNExplainer/attention-export code exists anywhere in the repository (confirmed by earlier research-code audits in this session) | **NOT_STARTED** | — |

## Summary

This persona has the **deepest real research-code coverage** of the four
(training, evaluation, statistics, embedding extraction, and — new this
session — oversmoothing diagnostics and a validated mitigation variant are
all real and tested), but **the least of it is exposed as a platform API**:
only training submission + status + resulting metrics are wired through
the backend. Embedding publishing, model promotion, comparison, and
explainability are all `NOT_STARTED` on the platform side despite strong
underlying research code for most of them.
