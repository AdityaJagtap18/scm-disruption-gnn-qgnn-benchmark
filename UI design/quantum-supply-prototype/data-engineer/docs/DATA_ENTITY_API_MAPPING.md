# Data Entity & API Mapping — Data Engineer Workspace

For each module (A–J) and its visualizations: required data entities and
fields, relationships, configuration parameters, the backend operation it
implies, a future API sketch, artifact outputs, and validation rules.
Endpoints are illustrative (REST-shaped); a job-queue + webhook model is
assumed for anything long-running (generation, pipeline runs).

## Core entities (used across modules)

| Entity | Key fields | Notes |
|---|---|---|
| **DataSource** | `id, name, type (generated/file/api/db), format, connectionConfig, lastSyncAt, status, recordCount` | `connectionConfig` is a discriminated union per `type` (file path, API base URL + auth, DB connection string). |
| **DatasetVersion** | `id, version, parentVersionId, nodeCount, edgeCount, periodCount, status (in-review/active/archived), publishedAt, generatorConfig, schemaVersion, consumerCount` | Immutable once `status=active`. `generatorConfig` is the full JSON used to reproduce it (network/temporal/disruption/dataset params + seed). |
| **SchemaColumn** | `name, dtype, nullable, role (identifier/feature/derived/label), missingPct, mean, std, min, max` | One row per column per `schemaVersion`, not per dataset version — schema and data version are tracked separately so schema drift can be detected independently of a data refresh. |
| **GraphNode / GraphEdge** | Node: `id, tier, features{}`. Edge: `source, target, kind, directed, features{}` | Produced by Graph Construction from the raw tabular `DatasetVersion`. |
| **PipelineRun** | `id, pipelineId, steps[{key, name, status, startedAt, durationMs, logs[]}], status, triggeredBy` | A run belongs to exactly one `DatasetVersion` once Publishing completes. |
| **ValidationResult** | `id, datasetVersionId, rule, category, severity (pass/warning/info/fail), affectedCount, detail, remediation` | Many rows per `DatasetVersion`; re-run produces a new set, old sets retained for audit. |
| **DriftAlert** | `id, type (feature/schema/label/graph-structural), metric, baselineVersionId, currentVersionId, severity, detectedAt, status (investigating/acknowledged/resolved)` | |
| **EngineeredFeature** | `name, sourceColumn, transform, importance` | `importance` populated after a downstream model (GraphSAGE) reports permutation importance back — this is the one entity whose values originate outside Data Engineering. |

---

## A. Data Engineering Overview

- **Entities**: aggregates of all of the above (no new entity).
- **Backend operation**: a materialized summary view/endpoint, refreshed on
  a schedule or on every pipeline completion — not computed live from raw
  tables on each page load.
- **API**: `GET /api/v1/overview/summary?project=` → counts, latest
  `PipelineRun` status, quality score, drift-alert count, resource gauges.
- **Artifacts**: none produced here; read-only.
- **Validation**: n/a (aggregation only).

## B. Data Source Management

- **Entities**: `DataSource`, plus an `ImportRun` entity (`id, sourceId, rowCount, durationMs, status, startedAt`).
- **Config parameters**: source type, name, connection string / API
  endpoint / file path, sync frequency, CSV delimiter, header-row flag,
  schema auto-inference toggle.
- **Backend operation**: connection testing (`TCP`/HTTP handshake + auth
  check), schema inference (sample N rows, infer dtypes), scheduled sync
  jobs.
- **API**: `POST /api/v1/sources`, `POST /api/v1/sources/{id}/test`,
  `GET /api/v1/sources/{id}/schema`, `POST /api/v1/sources/{id}/import`
  (multipart for file upload; returns an `ImportRun` id to poll),
  `GET /api/v1/imports?sourceId=`.
- **Artifacts**: raw ingested rows staged for Cleaning; an `ImportRun` log.
- **Validation rules**: file format/size limits (CSV/JSON/Parquet, ≤500MB
  in the prototype's copy), delimiter/encoding detection, required-column
  presence check before accepting an import.

## C. Synthetic Data Generator Studio

- **Entities**: a `GeneratorConfig` value object (not persisted on its own —
  it becomes part of a `DatasetVersion` once generation completes) and
  `GeneratorPreset` (`key, name, description, config`).
- **Config parameters** (network): supplier/manufacturer/distributor/
  retailer counts, tier count, graph density, connectivity/topology,
  geographic distribution. (temporal): period count, demand variability,
  seasonal-pattern flag, lead-time variation, inventory-behavior policy.
  (disruption): supplier/transportation/manufacturing disruption
  probabilities, disruption duration, multi-simultaneous-disruption flag,
  Black Swan toggle + frequency. (dataset): class imbalance ratio,
  risk-label method, feature selection, train/val/test split, random seed.
- **Backend operation**: this is the heaviest compute in the workspace — a
  graph/time-series simulation job. Should run as an async job
  (`generation_job`) with progress reported per internal stage (sampling
  topology → simulating demand → injecting disruptions → assigning labels
  → writing dataset), matching the Execution Monitor tab's 5 steps.
- **API**: `POST /api/v1/generate` (body = full `GeneratorConfig`) →
  `{jobId}`; `GET /api/v1/generate/{jobId}/status` (poll or SSE/websocket
  for live step progress); on completion, a new `DatasetVersion` id.
  `GET /api/v1/generate/presets`, `POST /api/v1/generate/presets`.
  `GET /api/v1/generate/estimate` (body = config) → `{estimatedNodes,
  estimatedEdges, estimatedDurationSec, estimatedSizeMB, warnings[]}` for
  the live estimates/validation panel — this should be a cheap, fast
  endpoint distinct from the generation job itself.
- **Artifacts**: the generated graph + feature table (pre-cleaning), and
  reproducibility metadata (`seed`, `configHash`, `generatorVersion`,
  `frameworkVersion`, `generatedAt`) attached to the resulting
  `DatasetVersion`.
- **Validation rules**: parameter-range checks (e.g. tier counts > 0,
  split percentages sum to 100), the prototype's illustrative warnings
  (suppliers < manufacturers, class imbalance < 1:5, node count exceeding
  a size threshold) should become real pre-flight checks before the job
  is enqueued, not just UI hints.

## D. Dataset Explorer

- **Entities**: `SchemaColumn` (+ per-column computed stats), sample rows
  (not a persisted entity — a query result).
- **Config parameters**: none mutate data here; this module is read/query
  only (column selection, filters, search, pagination are query
  parameters, not stored config).
- **Backend operation**: profiling (mean/std/min/max/missing % per column),
  correlation matrix computation, outlier detection (z-score or IQR),
  duplicate-row detection, paginated row retrieval.
- **API**: `GET /api/v1/datasets/{version}/profile` → per-column stats;
  `GET /api/v1/datasets/{version}/correlation`; `GET /api/v1/datasets/{version}/outliers?column=`;
  `GET /api/v1/datasets/{version}/rows?page=&pageSize=&search=&sort=`.
  Profiling and correlation are expensive at scale — compute once per
  published version and cache, not on every page view.
- **Artifacts**: a cached `DatasetProfile` object (stats + correlation
  matrix + outlier summary) attached to the `DatasetVersion`.
- **Validation rules**: none produced here; this module *displays* the
  signals that Data Quality & Validation (module G) judges pass/fail.

## E. Graph Construction Studio

- **Entities**: `NodeTypeDef` (`type, countExpected, nodeFeatures[]`),
  `EdgeTypeDef` (`type, sourceType, targetType, directed, edgeFeatures[]`),
  `GraphNode`/`GraphEdge` (as above).
- **Config parameters**: directionality (directed/undirected/bidirectional),
  temporal graph mode (static/per-period/sliding-window), edge
  construction rule (explicit transactions / kNN / threshold), skip-tier
  edge toggle, self-loop toggle, per-type feature selection.
- **Backend operation**: the actual tabular→graph transform; connectivity
  analysis (degree distribution, union-find for connected components,
  duplicate-edge and isolated-node detection, missing-relationship checks
  against an expected edge-type schema).
- **API**: `POST /api/v1/datasets/{version}/graph/construct` (body = the
  construction-rule config) → graph artifact id; `GET /api/v1/datasets/{version}/graph/connectivity`
  → `{isolatedNodes, duplicateEdges, components:[sizes], degreeHistogram}`;
  `GET /api/v1/datasets/{version}/graph/preview?limit=` for the interactive
  preview (a sampled subgraph, not the full graph, once it's large).
- **Artifacts**: the constructed graph (e.g. a PyTorch Geometric `Data`/
  `HeteroData` object, or an edge-list + node-feature Parquet pair) — this
  is the artifact the Data Scientist and Quantum Engineer workspaces
  actually consume.
- **Validation rules**: referential integrity (every edge endpoint resolves
  to a known node), isolated-node = 0 (or within tolerance), duplicate-edge
  = 0 after cleaning, every declared edge type has ≥1 instance
  ("missing relationship detection").

## F. Feature Engineering Studio

- **Entities**: `EngineeredFeature` (as above), a `FeatureTransformConfig`
  (missing-value strategy, encoding strategy, normalization strategy,
  rolling-window size, temporal feature set, graph-aggregation method).
- **Backend operation**: the actual transform execution (imputation,
  encoding, scaling, rolling-window computation over the time axis,
  graph-structural feature computation like degree/betweenness/PageRank),
  plus permutation-importance computation (requires a trained model, so
  this step depends on the Data Scientist workspace's model artifact).
- **API**: `POST /api/v1/datasets/{version}/features/engineer` (body =
  `FeatureTransformConfig`) → new feature table artifact;
  `GET /api/v1/datasets/{version}/features/{name}/distribution?stage=before|after`;
  `GET /api/v1/features/importance?modelId=` (importance is attributed to
  a specific trained model, not just a dataset version).
- **Artifacts**: the engineered feature table (joined to `GraphNode`/
  `GraphEdge` features), a before/after distribution snapshot per
  transformed column for the comparison view.
- **Validation rules**: no-leakage check (a feature must not be computed
  using label information or future time steps), schema consistency
  between the raw and engineered tables, range checks post-normalization
  (e.g. min-max output truly within [0,1]).

## G. Data Quality & Validation

- **Entities**: `ValidationResult` (as above), a `ValidationRuleDef`
  registry (`rule, category, checkFn-reference, severityIfFailed`).
- **Config parameters**: which rule set to run (could be environment- or
  project-specific), tolerance thresholds (e.g. class-balance ±2%).
- **Backend operation**: running the registered rule set against a
  `DatasetVersion` and persisting the resulting `ValidationResult` rows.
- **API**: `POST /api/v1/datasets/{version}/validate` → job id;
  `GET /api/v1/datasets/{version}/validation` → `ValidationResult[]`.
- **Artifacts**: the validation report (persisted `ValidationResult[]`),
  which gates whether a version can move from `in-review` to `active` in
  the Catalog.
- **Validation rules**: this module *is* the validation-rules list —
  schema conformance, null checks, range/type validation, referential and
  graph integrity, temporal consistency, class-distribution tolerance,
  feature-leakage checks, duplicate detection. Each should be independently
  toggleable and independently re-runnable.

## H. Pipeline Builder & Monitoring

- **Entities**: `PipelineDef` (`id, name, steps[{key, name, dependsOn[]}]`),
  `PipelineRun` (as above).
- **Config parameters**: which `PipelineDef` to run, trigger type
  (manual/scheduled/on-source-sync), retry policy per step.
- **Backend operation**: a DAG orchestrator (e.g. Airflow/Dagster-style) —
  step sequencing respecting `dependsOn`, per-step log capture, retry of a
  single failed step without re-running upstream steps, run-level
  cancel.
- **API**: `POST /api/v1/pipelines/{id}/run` → `PipelineRun` id;
  `GET /api/v1/runs/{id}` (poll or SSE for live step status);
  `POST /api/v1/runs/{id}/steps/{key}/retry`; `POST /api/v1/runs/{id}/cancel`;
  `GET /api/v1/runs?pipelineId=&limit=` for history.
- **Artifacts**: on success, a new `DatasetVersion`; always, the
  `PipelineRun` log record (used by Data Monitoring's failure-trend chart).
- **Validation rules**: step-dependency integrity (no cycles), idempotent
  retry (retrying a step must not duplicate already-written output).

## I. Dataset Catalog & Versioning

- **Entities**: `DatasetVersion` (as above, this module's primary entity),
  a `LineageEdge` (`fromVersionId or stage, toVersionId or stage, kind`)
  for the lineage graph.
- **Config parameters**: none — this module acts on existing versions
  (compare, approve, publish, archive).
- **Backend operation**: version comparison (field-by-field diff including
  nested `generatorConfig`), lineage graph traversal, the
  approve/publish state transition (which should be gated on
  `ValidationResult` severity — e.g. no `fail`-severity results present).
- **API**: `GET /api/v1/datasets` (catalog list); `GET /api/v1/datasets/compare?a=&b=`;
  `GET /api/v1/datasets/{version}/lineage`; `POST /api/v1/datasets/{version}/approve`;
  `POST /api/v1/datasets/{version}/publish` → emits the artifacts other
  workspaces consume (PyTorch Geometric export, Parquet export, etc.) and
  flips `status` to `active`.
- **Artifacts**: the published dataset's downloadable exports, plus the
  catalog record itself (what the Data Scientist and Quantum Engineer
  workspaces list as available datasets). A published version carries its
  `schemaVersion`, `generatorConfig` (incl. seed), graph metadata (node/
  edge/type counts) and full lineage forward — this is the "reproducibility
  contract" the rest of the platform depends on.
- **Validation rules**: cannot publish a version with unresolved
  `fail`-severity `ValidationResult`s; cannot delete/mutate a published
  (`active`) version (immutability).

## J. Data Monitoring

- **Entities**: `DriftAlert` (as above), time-series snapshots per metric
  (`metric, versionOrDate, value`) for the trend charts.
- **Config parameters**: drift-detection thresholds per metric/method
  (e.g. population stability index threshold for feature drift, a schema
  diff for schema drift), alerting channel config (out of scope here).
- **Backend operation**: scheduled or on-publish statistical comparison of
  a new version's distributions/schema/label-rate against a baseline
  (typically the previous `active` version); this is real statistical
  testing in production (PSI, KS-test, chi-squared for categorical drift),
  not the prototype's mock deltas.
- **API**: `GET /api/v1/monitoring/alerts?status=`; `POST /api/v1/monitoring/alerts/{id}/acknowledge`;
  `GET /api/v1/monitoring/drift?metric=&from=&to=`; `GET /api/v1/monitoring/freshness`
  (per `DataSource`, derived from `lastSyncAt` vs. expected cadence).
- **Artifacts**: `DriftAlert` records; a drift report attached to the
  triggering `DatasetVersion`, useful context the next time that version
  is reviewed in the Catalog.
- **Validation rules**: alert de-duplication (don't re-raise an
  already-`investigating` alert for the same metric/version pair),
  freshness thresholds per source (e.g. "stale" after 2× expected cadence).

---

## Cross-cutting notes

- **Every `DatasetVersion` is the join point** between this workspace and
  the rest of the platform: the Data Scientist workspace selects a
  `DatasetVersion` for classical GNN training, and the Quantum Engineer
  workspace's embeddings pipeline ultimately depends on the same graph
  artifact. The Catalog's `generatorConfig` + `schemaVersion` + lineage is
  what makes a Data Scientist's or Quantum Engineer's experiment
  reproducible against the exact data that produced it.
- **Graph and feature artifacts should be stored once, referenced
  everywhere** — Graph Construction Studio's preview, Feature Engineering
  Studio's before/after view, and the Data Scientist's training input
  should all read the same underlying artifact rather than each
  recomputing it.
- **Long-running operations (generation, pipeline runs, validation) should
  all be async jobs with a consistent status-polling or event-streaming
  contract** — the prototype's `setTimeout`-driven step animations are
  standing in for this.
