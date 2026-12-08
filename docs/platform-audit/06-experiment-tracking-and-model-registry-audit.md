# 06 — Experiment Tracking & Model Registry Audit

**Modules Audited:** `src/scm_dataset/modeling/{experiment,model_registry}.py`, `experiments/`, `.venv` packages.

---

## 1. Experiment Management & Tracking Audit (`src/scm_dataset/modeling/experiment.py`)

No centralized experiment tracker (MLflow, Weights & Biases, ClearML, or database) is installed or used (`mlflow` is not in `pyproject.toml` or `.venv`). Instead, `experiment.py` provides a **deterministic, append-only file-based run recorder**.

| Metadata / Artifact Field | Recorded? | Status | Evidence |
|---|---|---|---|
| Experiment configuration (`config.yaml`) | Yes | `IMPLEMENTED_AND_WORKING` | `experiment.save_config()` dumps full `GraphSAGEConfig` dataclass. |
| Architecture & hyperparameters | Yes | `IMPLEMENTED_AND_WORKING` | `build_run_metadata()` records `model_architecture`, `hyperparameters.{training,features}`. |
| Dataset version (`dataset_id`) | Yes | `IMPLEMENTED_AND_WORKING` | Recorded in `run_metadata.json` (`benchmark.dataset_id`), though not verified against an immutable DB dataset hash. |
| Preprocessing artifacts | Yes | `IMPLEMENTED_AND_WORKING` | Saved as JSON per node type under `<run_dir>/preprocessing/*.json`. |
| Random seed & config hash | Yes | `IMPLEMENTED_AND_WORKING` | `seed`, `config_hash` (16-char SHA-256), `model_git_commit`, `dataset_git_commit`, `generator_version`. |
| Training duration | Yes | `IMPLEMENTED_AND_WORKING` | `training_duration_seconds` measured via `time.time()`. |
| Resource utilization (CPU/GPU/RAM telemetry) | Partial / Missing in main loop | `PARTIALLY_IMPLEMENTED` | `run_metadata.json` records static hardware flags (`cuda_available`, `torch_num_threads`), **not** live GPU utilization, VRAM peak, or RAM RSS during training. (Only `quantum_encoding` / `cudaq` benchmark scripts record `resource.getrusage` RSS.) |
| Metrics & plots | Yes | `IMPLEMENTED_AND_WORKING` | `metrics.json`, `classification_report.json`, `calibration.json`, `onset_breakdown.json`, `temporal_variation.json`, `confusion_matrix.csv`, `training_history.csv`, `plots/*.png`. |
| Model checkpoints | Yes | `IMPLEMENTED_AND_WORKING` | `model.pt` (`torch.save(model.state_dict(), ...)`). 1,726 `.pt` files currently exist under `experiments/`. |
| Execution logs & live status (`queued`/`running`/`failed`) | No | `MISSING` | Runs only write artifacts on completion; no live status machine (`queued -> running -> completed/failed`), no captured log stream, no experiment group DB entity tying multi-seed runs together beyond filename tags and optional `multiseed_summary_*.json`. |

---

## 2. Model Registry & Lifecycle Audit (`src/scm_dataset/modeling/model_registry.py`)

**Crucial Finding:** Despite its name, `src/scm_dataset/modeling/model_registry.py` (34 LOC) is **NOT a model registry or lifecycle manager** — it is solely an in-memory **Python encoder architecture factory** (`_BUILDERS = {"hetero_graphsage": graphsage.build_model, "gat": gat.build_model, "gcn": gcn.build_model}`).

| Model Registry Capability | Status | Evidence & Gap |
|---|---|---|
| Architecture factory dispatch | `IMPLEMENTED_AND_WORKING` | `model_registry.py::build_model(name, **kwargs)` |
| Model registration & semantic versioning (`v1`, `v2`, ...) | `MISSING` | Checkpoints sit in timestamped `experiments/*/<run_id>/model.pt` directories; discovered via `scripts/_analysis_common.py::find_latest_encoder_checkpoint()` (filesystem glob + sort by timestamp). |
| Model stage promotion (`staging` → `production` → `archived`) | `MISSING` | No promotion state, no single-production-model constraint, no rollback mechanism. |
| Model validation gate (before promotion) | `MISSING` | No automated promotion gate checking PR-AUC, calibration ECE, or dataset compatibility. |
| Dataset & experiment provenance linkage | `PARTIALLY_IMPLEMENTED` | `run_metadata.json` stores `dataset_id` and `config_hash` locally, but there is no cross-run queryable index (PostgreSQL) linking `RegisteredModel -> SeedRun -> DatasetVersion -> EmbeddingArtifact`. |
| MLflow Model Registry integration | `MISSING` | `mlflow` not installed; UI `model-registry.html` uses mocked `DSData.modelRegistry`. |
