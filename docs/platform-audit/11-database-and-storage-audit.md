# 11 — Database & Storage Infrastructure Audit

**Audit Scope:** Inspection for PostgreSQL, Neo4j, Redis, MLflow, Docker/Compose, SQL migrations, and file/object storage across `/home/aditya/Desktop/MtechProjectWork`.

---

## 1. Infrastructure & Storage Verification

| Technology | Installed in `.venv` / OS? | Config / Schema in Repo? | Status | Actual Current Usage |
|---|---|---|---|---|
| **PostgreSQL** | No (`psql` not found, `psycopg2` not in `.venv`) | None (0 `.sql` files) | `MISSING` | Not used anywhere |
| **Neo4j** | No (`neo4j` driver not in `.venv`) | None (0 `.cypher` files) | `MISSING` | Graph stored in CSV (`nodes.csv`/`edges.csv`) and NetworkX/PyG in-memory |
| **Redis** | No (`redis-cli` not found, `redis` not in `.venv`) | None | `MISSING` | Not used anywhere |
| **MLflow** | No (`mlflow` not in `.venv`) | None | `MISSING` | Experiment tracking is local JSON/CSV files in `experiments/` |
| **Docker / Docker Compose** | `docker` binary not found; 0 `Dockerfile*` / `docker-compose*` | None | `MISSING` | Local `.venv` execution only |
| **Object Storage (MinIO / S3)** | No (`boto3`/`minio` not in `.venv`) | None | `MISSING` | Local filesystem paths (`data/`, `experiments/`) |
| **Local Filesystem** | Active | `data/`, `experiments/`, `configs/` | `IMPLEMENTED_AND_WORKING` | Stores raw sources (`data/raw/`), generated datasets (`data/generated/`), benchmarks (`data/benchmark/`), processed tables (`data/processed/`), and 1,726 `.pt` checkpoints + metrics/plots (`experiments/`) |

---

## 2. Domain Entity Support Audit

Checking which core platform entities exist on disk (JSON/CSV) vs. in a relational/graph database:

| Entity | Relational DB Support | File-Based Representation Today | Status | Gaps for Multi-Persona App |
|---|---|---|---|---|
| **Users / Roles / Workspaces / Projects** | `MISSING` | None | `MISSING` | Needed for auth, RBAC, multi-project isolation |
| **Datasets & DatasetVersions** | `MISSING` | `data/benchmark/benchmark_manifest.json`, `metadata/*.json` | `PARTIALLY_IMPLEMENTED` | No parent-child version graph, no `in-review`/`active`/`archived` lifecycle, no immutability lock |
| **Graph Artifacts (Nodes / Edges)** | `MISSING` | `graph/{nodes,edges,edge_features}.csv` + in-memory `HeteroData` | `IMPLEMENTED_NOT_INTEGRATED` | Need Neo4j or PostgreSQL adjacency/indexed query layer for sub-second SME traversal (`downstreamImpact`, multi-hop risk propagation) |
| **Feature Configurations** | `MISSING` | Embedded in `configs/*.yaml` + `preprocessing/*.json` | `PARTIALLY_IMPLEMENTED` | Need persisted `FeatureTransformConfig` & `EngineeredFeature` catalog |
| **Models & ModelVersions** | `MISSING` | `experiments/*/<run_id>/model.pt` + `run_metadata.json` | `PARTIALLY_IMPLEMENTED` | Need `RegisteredModel` table with `stage` (`staging`/`production`/`archived`), metrics summary, provenance foreign keys |
| **Embeddings (`EmbeddingArtifact`)** | `MISSING` | Ephemeral in-memory DataFrames only | `MISSING` | Need versioned `.pt`/Parquet storage + DB metadata table (`model_id`, `dataset_version_id`, `dim`, `stage`) |
| **Quantum Circuits & Versions** | `MISSING` | Hardcoded in Python `circuit.py` / `circuit_builder.py`; `config.yaml` drops `quantum_v4` fields! | `MISSING` | Need persisted `CircuitConfig`, `CircuitVersion`, and `OptimizationRun` records |
| **Quantum Experiments, Runs & Metrics** | `MISSING` | `experiments/qgnn_v4/`, `experiments/quantum_encoding/` CSV/JSON | `PARTIALLY_IMPLEMENTED` | Need DB tables for `ExperimentGroup`, `SeedRun`, `HPOSweep`, `HPOTrial`, `Execution` |
| **Execution Jobs (Async)** | `MISSING` | None (synchronous CLI) | `MISSING` | Need `Job` / `PipelineRun` / `Execution` state tables (`queued`, `running`, `completed`, `failed`, `cancelled`, logs, progress) |
| **Predictions** | `MISSING` | `predictions.csv` & `supplier_risk_ranking.csv` per run dir | `PARTIALLY_IMPLEMENTED` | Need indexed `Prediction` & `ExplanationRecord` tables keyed by `(model_version_id, dataset_version_id, supplier_id, time)` |
| **Scenarios, Actions, Approvals, Audit Events** | `MISSING` | None (`sme-data.js` mock only) | `MISSING` | Need transactional PostgreSQL tables for SME orders, scenario runs, mitigation recommendations, approvals, and audit trail |
