# Data & API Mapping — Data Scientist Workspace

For each module: required database entities, model configuration schema,
experiment configuration, execution lifecycle, metrics schema, artifact
requirements, API endpoints, required Python functionality, model registry
interactions, and the Data Scientist → Quantum Engineer handoff where
relevant. Endpoints are illustrative REST shapes; long-running work
(training, sweeps, SHAP computation) is assumed to run as async jobs with
a polling or streaming status contract, consistent with the rest of the
platform's documentation.

## Core entities

| Entity | Key fields |
|---|---|
| **Architecture** | `key (sage/gat/gcn), name, archFieldSchema[{key,label,type,options|min/max,default}], layerSchema[{title,dims,desc}], approxParamCount` |
| **ExperimentGroup** | `id, name, architecture, datasetVersionId, hyperparams{}, trainingConfig{}, status (queued/running/completed/failed/cancelled), createdAt, seeds:[SeedRun]` |
| **SeedRun** | `id, experimentGroupId, seed, metrics{prauc,rocauc,precision,recall,f1}, trainingTimeMin, checkpointRef, trainingCurve{epoch,trainLoss,valLoss,...}[]` |
| **HPOTrial** | `id, sweepId, trial, hyperparams{}, objectiveValue, status` |
| **HPOSweep** | `id, strategy (grid/random/bayesian/optuna), searchSpace{}, objective, trialBudget, parallelWorkers, status, trials:[HPOTrial]` |
| **EvaluationReport** | `id, seedRunId, confusionMatrix{tp,fp,tn,fn}@threshold, prCurve[], rocCurve[], calibrationCurve[], perSampleScores[{nodeId,trueLabel,score}]` |
| **StatisticalComparison** | `id, groupAId, groupBId, delta, cohensD, pValue, holmAdjP, significant` |
| **ExplanationRecord** | `id, modelId, nodeId, baseValue, featureContributions{feature:value}, predictedProbability, neighborInfluences:[{neighborId,influence}]` |
| **RegisteredModel** | `id, experimentGroupId or seedRunId, architecture, datasetVersionId, hyperparams, seed, metrics, checkpointRef, stage (staging/production/archived), registeredAt, embeddingsPublished, embeddingArtifactId` |
| **EmbeddingArtifact** | `id, modelId, datasetVersionId, dim, storageRef, publishedAt, consumedBy[]` (the record the Quantum Engineer workspace reads) |

## A. ML Overview

- **Entities**: aggregates across `RegisteredModel`, `ExperimentGroup`, `HPOTrial`.
- **API**: `GET /api/v1/ml/overview` → counts + best PR-AUC + GPU gauge + recent activity feed.
- **Python**: a scheduled aggregation job (or a live query with caching) — no model training logic here.

## B. Dataset & Graph Selection

- **Entities**: reads `DatasetVersion` from the Data Engineer's catalog (shared entity, not owned here).
- **Config parameters**: none mutate data; selection only.
- **API**: `GET /api/v1/datasets` (proxy/read of the Data Engineer catalog), `GET /api/v1/datasets/{version}/compatibility?task=disruption_classification` → `{compatible, reasons[]}`.
- **Python**: a compatibility check — correct label column present, schema version supported by the current model code, minimum node/edge counts for the chosen architecture.
- **Artifacts**: none produced; this module only reads.

## C. GNN Architecture Studio

- **Model configuration schema** (per architecture, matches `archFieldSchema`):
  ```
  {
    "architecture": "sage" | "gat" | "gcn",
    "layers": int, "hidden": int, "output": int,
    "aggregator"?: "mean"|"max_pool"|"lstm",       // sage only
    "heads"?: int, "concatHeads"?: bool,            // gat only
    "selfLoops"?: bool,                             // gcn only
    "activation": str, "dropout": float, "norm": str, "residual": bool
  }
  ```
- **Training configuration schema**: `{learningRate, optimizer, weightDecay, batchSize, epochs, loss, classWeighting, earlyStoppingPatience, lrScheduler, seed}`.
- **API**: `GET /api/v1/architectures` (schema catalog, drives the dynamic form); `POST /api/v1/architectures/{key}/validate` (body=config) → parameter validation before an experiment is created.
- **Python**: the actual `torch_geometric.nn` layer construction (`SAGEConv`/`GATConv`/`GCNConv` stacks) from a validated config dict — this module's config IS that dict.
- **Artifact outputs**: none yet — a `ModelConfig` object passed into Experiment Manager.

## D. Architecture Visualization

- **Entities**: none persisted — this is a read-only, illustrative rendering of how `C`'s configured architecture processes one example node.
- **API**: none required beyond `GET /api/v1/architectures/{key}` (already covered in C) to get the stage list/layer descriptions; optionally `GET /api/v1/nodes/{id}/embedding-preview?modelId=` if a real model is available to visualize real intermediate activations instead of the prototype's mock bars.
- **Python**: for a "real" version, forward hooks on the PyG model to capture per-layer activations for a chosen node + its sampled neighborhood.

## E. Experiment Manager

- **Entities**: `ExperimentGroup`, `SeedRun`.
- **Experiment configuration**: `{datasetVersionId, architectureConfig, trainingConfig, seeds:[int], schedule: "now"|"queued"|{cron}}`.
- **Execution lifecycle**: `queued → running → (completed | failed | cancelled)`, one `SeedRun` per seed, group status derived from its seeds (e.g. `running` while any seed is running, `completed` when all seeds finish).
- **API**: `POST /api/v1/experiments` → `ExperimentGroup` id; `GET /api/v1/experiments?status=`; `GET /api/v1/experiments/{id}/logs` (stream); `POST /api/v1/experiments/{id}/cancel`; `POST /api/v1/experiments/{id}/reproduce` (clones the config into a new group with a fresh id, same seeds — this is what makes a run reproducible, not just re-describable).
- **Python**: the training loop itself (standard PyG training loop: forward, loss, backward, optimizer step, per-epoch validation), orchestrated by a job queue (Celery/Ray/Kubernetes Jobs) with one worker per seed so multi-seed runs parallelize.
- **Artifacts**: a checkpoint file + training-curve log per `SeedRun`.

## F. Hyperparameter Optimization

- **Entities**: `HPOSweep`, `HPOTrial`.
- **Config parameters**: `{strategy, searchSpace: {param: {type, range|choices}}, objective, trialBudget, parallelWorkers, resourceAllocation}`.
- **Execution lifecycle**: `HPOSweep` orchestrates N `HPOTrial`s (each is effectively one `ExperimentGroup` with a single seed); `running → completed` once `trialBudget` trials finish or an early-termination rule fires.
- **API**: `POST /api/v1/sweeps` → sweep id; `GET /api/v1/sweeps/{id}/trials`; `GET /api/v1/sweeps/{id}/best`; `GET /api/v1/sweeps/{id}/importance` (parameter importance, e.g. via fANOVA).
- **Python**: Optuna (or Ray Tune) as the actual search driver — the UI's "strategy" dropdown selects an Optuna sampler (`TPESampler` for Bayesian, `GridSampler`, `RandomSampler`).
- **Artifacts**: the best trial's config feeds directly into a new `ExperimentGroup`/`RegisteredModel` candidate.

## G. Training Monitor

- **Entities**: reads `SeedRun.trainingCurve` live while `status=running`.
- **Metrics schema** (per epoch): `{epoch, trainLoss, valLoss, prauc, rocauc, precision, recall, f1, learningRate, gpuUtil, gpuMemMB, cpuUtil, ramMB, elapsedSec}`.
- **API**: `GET /api/v1/runs/{seedRunId}/stream` (SSE/websocket) for live updates; `GET /api/v1/runs/{seedRunId}/curve` for the full history once complete.
- **Python**: the training loop (from E) emits these metrics per epoch to a message bus/log the API streams from; resource metrics come from `nvidia-smi`/`psutil` sampling alongside training.

## H. Evaluation Studio

- **Entities**: `EvaluationReport`.
- **API**: `POST /api/v1/runs/{seedRunId}/evaluate` (runs inference on the test split) → `EvaluationReport`; `GET /api/v1/runs/{seedRunId}/evaluate?threshold=` to recompute the confusion matrix at an arbitrary threshold without re-running inference (the UI's slider should hit this, not recompute client-side against a full prototype-only mock array as it does here).
- **Python**: `sklearn.metrics` (precision_recall_curve, roc_curve, confusion_matrix, calibration_curve) against stored `perSampleScores` — scores are computed once at evaluation time and thresholding is then a pure function over them.
- **Validation rules**: PR-AUC (not just ROC-AUC) must be reported given the dataset's class imbalance; a calibration check should accompany any threshold recommendation shown to the Supply Chain SME workspace.

## I. Model Comparison

- **Entities**: reads multiple `ExperimentGroup`/`SeedRun` sets; no new entity beyond a derived `ComparisonView`.
- **API**: `GET /api/v1/experiments/compare?ids=a,b,c` → per-group stats + per-seed arrays for charting; `GET /api/v1/experiments/{id}/cost` → `{trainingTimeMin, paramCount, gpuHoursUsed}` for the performance-vs-cost view.
- **Python**: no new computation beyond aggregating already-stored `SeedRun` metrics and `RegisteredModel.checkpointRef` file sizes/param counts.

## J. Statistical Analysis

- **Entities**: `StatisticalComparison`.
- **API**: `POST /api/v1/stats/compare` (body=`{groupIds, test: "welch"|"mannwhitney", correction: "holm"|"bonferroni"|"none"}`) → `StatisticalComparison[]`.
- **Python**: `scipy.stats.ttest_ind(..., equal_var=False)` for Welch's t-test (replacing the prototype's normal approximation), `statsmodels.stats.multitest.multipletests(method="holm")` for correction, Cohen's d computed from the same per-seed arrays.
- **Validation rules**: refuse to report "significant" without a minimum seed count (e.g. n≥5 per group) and without the correction applied when more than one comparison is shown at once — exactly the Holm-correction behavior this module demonstrates.

## K. Explainability

- **Entities**: `ExplanationRecord`.
- **API**: `POST /api/v1/models/{modelId}/explain` (body=`{nodeId}`) → `ExplanationRecord`; `GET /api/v1/models/{modelId}/feature-importance` (global, aggregated across the test set).
- **Python**: a real SHAP integration (`shap.GradientExplainer` or a GNN-specific method like `GNNExplainer`/`PGExplainer` from PyG) for `featureContributions`; neighbor `influence` would come from the same explainer's edge-importance output (GNNExplainer natively supports edge masks) rather than the prototype's seeded mock.
- **Validation rule enforced by the UI, to carry into the real implementation**: `baseValue + sum(featureContributions) == predictedProbability` (within floating-point tolerance) — i.e. the explanation must always reconcile with the headline prediction it explains, which was a real bug this session's prototype build hit and fixed.

## L. Model Registry

- **Entities**: `RegisteredModel`, `EmbeddingArtifact`.
- **Model registry interactions**: register (from a completed `SeedRun`), promote (`staging`/`archived` → `production`, demoting the prior production model), rollback (`production` → `archived`), compare (delegates to module I).
- **API**: `POST /api/v1/registry` (register from a `SeedRun`); `POST /api/v1/registry/{id}/promote`; `POST /api/v1/registry/{id}/rollback`; `POST /api/v1/registry/{id}/publish-embeddings` → generates and stores `EmbeddingArtifact`.
- **Python**: embedding generation = a forward pass of the registered checkpoint over every node in the dataset version, stopping at the penultimate layer (the model's `embed()` method, not its classifier head), written to a versioned embedding store (e.g. a `.pt`/Parquet file keyed by `(modelId, datasetVersionId)`).
- **Data Scientist → Quantum Engineer handoff**: exactly one artifact crosses this boundary — `EmbeddingArtifact` (a per-node frozen vector, typically 64-dim per this prototype's architectures). It must carry `modelId`, `datasetVersionId` and `seed` so the Quantum Engineer workspace's circuit runs stay reproducible against a specific classical encoder. The Quantum Engineer never re-trains or fine-tunes this encoder — quantum circuit configuration (angle encoding, ansatz, entanglement topology) is entirely that workspace's own concern, consuming `EmbeddingArtifact` as a fixed input.

## Cross-cutting notes

- **`SeedRun` is the atomic unit of truth** — every chart in Training Monitor, Evaluation Studio and Statistical Analysis is a view over one or more `SeedRun`s, never a value computed fresh per screen. The prototype's `ds-data.js` models this correctly (one `experimentGroups[].seeds[]` array read everywhere); the real backend should preserve that single-source-of-truth shape.
- **Reproducibility chain**: `RegisteredModel` → `SeedRun` → `ExperimentGroup.hyperparams` → `DatasetVersion` (Data Engineer) → `Architecture` config schema (this workspace). Every node in that chain must be resolvable from a `RegisteredModel` id alone.
- **PR-AUC, not just accuracy or ROC-AUC, should be the default-sorted metric everywhere** given the dataset's class imbalance — Evaluation Studio, Model Comparison and ML Overview all treat it as primary in this prototype, and a real implementation should keep that default.
