# 20 — Missing Integrations & Consolidated Feature Status Matrix

---

## 1. Integration Dependency Graph

```mermaid
flowchart TD
    DB["1. PostgreSQL + Neo4j + Artifact Store\n[MISSING]"] --> Auth["2. Spring Boot Auth, RBAC & Project API\n[MISSING]"]
    DB --> PySvc["3. Python FastAPI ML/Quantum/Data Service\n+ Redis/Celery Workers [MISSING]"]

    PySvc --> DS_API["4. Dataset Generation, Validation & Catalog API\n(Wraps scm_dataset generator/validation/splits)"]
    Auth --> DS_API
    DS_API --> Graph_API["5. Graph Publishing & Neo4j Sync\n(Loads 6 node types, 9 edge types)"]

    DS_API --> Train_API["6. GNN Training & Experiment API\n(Wraps graphsage/gat/gcn + train.py + live telemetry)"]
    Train_API --> Eval_API["7. Evaluation, Stats & Model Registry API\n(Wraps evaluate/significance/effect_size + ModelVersion DB)"]

    Eval_API --> Emb_API["8. Embedding Artifact Publisher\n(Persists extract_supplier_embeddings to Parquet/PT)"]
    Emb_API --> Q_API["9. Quantum Runtime, Circuit & Transpilation API\n(Wraps PennyLane quantum/ + Qiskit transpilation/)"]
    Eval_API --> Inf_API["10. Label-Free Inference & XAI Service\n(Live risk prediction + GNNExplainer/SHAP)"]

    Graph_API --> SME_API["11. SME Control Tower, Propagation & Scenario API\n(Wraps Neo4j traversal + simulation/engine.py)"]
    Inf_API --> SME_API
    Q_API --> SME_API

    Auth --> Ang["12. Angular Standalone Frontend\n(Migrated from 44 prototype HTML pages)"]
    DS_API --> Ang
    Train_API --> Ang
    Eval_API --> Ang
    Q_API --> Ang
    SME_API --> Ang
```

---

## 2. Consolidated Feature Status Matrix

Status Taxonomy: `IMPLEMENTED_AND_WORKING` | `IMPLEMENTED_BUT_UNTESTED` | `PARTIALLY_IMPLEMENTED` | `IMPLEMENTED_NOT_INTEGRATED` | `REQUIRES_REFACTORING` | `MISSING` | `UNKNOWN_OR_NOT_VERIFIABLE`

| Capability | Layer | Persona | Status | Existing Location | Evidence | Required Action | Priority |
|---|---|---|---|---|---|---|---|
| SCM 6-node / 9-edge schema & validation | Data engineering | DE | `IMPLEMENTED_AND_WORKING` | `src/scm_dataset/schema/` | `pytest tests/test_schema.py` passes | Expose via REST & Neo4j schema loader | P0 |
| Synthetic topology & 104w ops simulator | Data engineering | DE | `IMPLEMENTED_AND_WORKING` | `src/scm_dataset/{generator,operations,simulation}/` | `tests/test_topology.py`, `test_simulation.py` pass | Wrap in async job API; reconcile UI 4-tier vs 6-node labels | P0 |
| Real-data WGI/INFORM calibration & NIST stats | Data engineering | DE | `IMPLEMENTED_AND_WORKING` | `src/scm_dataset/real_data/` | `tests/test_real_data.py` passes; `data/processed/` present | Expose opt-in toggle in generator API | P1 |
| Black-swan 5-type events & cascade labels | Data engineering | DE | `IMPLEMENTED_AND_WORKING` | `src/scm_dataset/{events,labels}/` | `tests/test_events.py`, `test_labels.py` pass | Wrap in async generator + validation flow | P0 |
| Post-export dataset validation (4 reports) | Data engineering | DE | `IMPLEMENTED_AND_WORKING` | `src/scm_dataset/validation/`, `scripts/validate_dataset.py` | `tests/test_validation.py` passes | Persist results as `ValidationResult` DB rows; add dup-edge check | P1 |
| Temporal/Scenario/Severity splits & leakage audit | Data engineering | DE, DS | `IMPLEMENTED_AND_WORKING` | `src/scm_dataset/benchmark/splits.py`, `features.py` | `tests/test_benchmark.py`, `test_temporal_features.py` pass | Enforce via Dataset Catalog publish API | P0 |
| Generic CSV/JSON/Parquet upload & DB/REST connectors | Data engineering | DE | `MISSING` | None | `de-data.js` mock only; no `pyarrow`/`psycopg2` | Build upload parser + connector service | P2 |
| Dataset profiling, correlation & outlier detection | Data engineering | DE | `MISSING` | None | `dataset-explorer.html` uses mock `DEData` | Implement Python profiler + cache per `DatasetVersion` | P1 |
| Pipeline DAG builder & runner (retry/cancel/logs) | Data engineering | DE | `MISSING` | None | `pipeline-builder.html` uses `setTimeout` | Implement Celery/RQ DAG chain + `PipelineRun` DB | P1 |
| Dataset Catalog versioning & PSI/KS drift monitor | Data engineering | DE | `PARTIALLY_IMPLEMENTED` / `MISSING` | `benchmark_manifest.json`, `dataset_comparison.py` | Only manifest JSON & structural check exist; no PSI drift | Build `DatasetVersion`/`LineageEdge` DB + drift detector | P1–P2 |
| GraphSAGE, GAT, GCN heterogeneous encoders | ML | DS | `IMPLEMENTED_AND_WORKING` | `src/scm_dataset/modeling/{graphsage,gat,gcn,model_registry}.py` | `tests/test_{graphsage,gat,gcn}.py` pass | Expose architecture schema & optional norm/activation knobs | P0 |
| Leakage-safe feature pipeline & train-only preprocessing | ML | DS | `IMPLEMENTED_AND_WORKING` | `src/scm_dataset/modeling/{features,preprocessing,hetero_graph}.py` | `tests/test_{preprocessing,hetero_graph}.py` pass | Wrap in Python service | P0 |
| Classical GNN training loop & early stopping | ML | DS | `IMPLEMENTED_AND_WORKING` (CPU only) | `src/scm_dataset/modeling/train.py` | `tests/test_training.py` passes; runs CPU only | Add `.to(device)` GPU support, epoch SSE callbacks, grad norms | P0–P1 |
| Evaluation metrics, calibration & Platt/temp recalibration | ML | DS | `IMPLEMENTED_AND_WORKING` | `src/scm_dataset/modeling/{evaluate,metrics,calibration,recalibration}.py` | `tests/test_{evaluation,recalibration}.py` pass | Persist `EvaluationReport` & add dynamic threshold endpoint | P1 |
| Statistical testing & effect sizes (Welch, paired, Holm, CI) | ML | DS, QE | `IMPLEMENTED_AND_WORKING` | `src/scm_dataset/modeling/{significance,effect_size}.py` | `tests/test_{significance,effect_size}.py` pass | Expose `POST /api/v1/stats/compare` replacing JS mock | P1 |
| Hyperparameter Optimization (Optuna / Grid / Random) | ML | DS | `MISSING` | None | `optuna` not installed; 0 matches in `src/`/`scripts/` | Implement Optuna sweep runner + `HPOSweep`/`HPOTrial` DB | P2 |
| Classical Explainability (SHAP / GNNExplainer / GAT attn) | ML | DS, SME | `MISSING` | None | `shap` not installed; `gat.py` ignores attn weights | Implement `GNNExplainer`/SHAP + GAT attention extraction | P2 |
| Label-free live inference & serving API | ML | SME | `MISSING` | `evaluate.py` requires benchmark labels/splits | `pipeline.prepare()` asserts `supplier_labels.csv` | Build label-free `predict_snapshot()` + inference API | P0 |
| Model Registry (staging/prod/rollback) | MLOps | DS | `MISSING` | `model_registry.py` (factory only) | Timestamped folders + `find_latest_encoder_checkpoint()` | Build `RegisteredModel` DB + stage lifecycle + artifact store | P0 |
| Frozen GNN Embedding serialization & publishing | Integration | DS, QE | `REQUIRES_REFACTORING` | `modeling/graph_embedding_reduction.py` | Extracts 128-D DataFrame in RAM only; not saved | Persist Parquet/`.pt` `EmbeddingArtifact` + manifest + DB row | P0 |
| PennyLane Hybrid QGNN v4 & Angle/Amplitude/Basis | Quantum | QE | `IMPLEMENTED_AND_WORKING` | `modeling/quantum/`, `modeling/quantum_encoding/` | `tests/test_quantum_v4.py`, `test_quantum_encoding_*.py` pass | Fix `config.yaml` serialization; wrap in Quantum service | P0–P1 |
| Qiskit circuit costing & transpilation (opt levels 0–3) | Quantum | QE | `IMPLEMENTED_AND_WORKING` | `modeling/quantum_encoding/{costing,transpilation}.py` | `tests/test_quantum_encoding_costing_and_transpilation.py` passes | Generalize to user `CircuitConfig` + add `Operator` equiv check | P1 |
| Interactive circuit sim, Bloch partial trace & statevector | Quantum | QE | `MISSING` | `quantum-visualization.js` (client-only single-qubit math) | QNodes return `PauliZ` expval only | Add PennyLane/Qiskit interactive simulator + density-matrix Bloch API | P1 |
| Shot-based simulation, Aer NoiseModel & ZNE/readout mitigation | Quantum | QE | `MISSING` | None | `qiskit_aer.noise` unused; QNodes have no `shots` | Implement Aer noisy simulation & ZNE/readout mitigation API | P2 |
| CUDA-Q & qBraid backends | Quantum | QE | `IMPLEMENTED_NOT_INTEGRATED` | `experiments/cudaq*`, `experiments/qbraid/` | Not in `.venv`; formally rejected in reports | Keep excluded from training; surface capability status in UI | P3 |
| Spring Boot REST API, Auth/RBAC & Workspace Management | Application backend | All | `MISSING` | None (only `*/docs/*API_MAPPING.md` specs) | 0 Java/Spring files in repo | Bootstrap Spring Boot 3 service + JWT/RBAC + domain APIs | P0 |
| Python ML/Quantum Runtime Microservice (FastAPI) | Application backend | DE, DS, QE, SME | `MISSING` | None (`fastapi` not in `.venv`) | CLI scripts only | Create FastAPI service wrapping `scm_dataset` modules | P0 |
| PostgreSQL, Neo4j, Redis, Object Storage | Database / Infra | All | `MISSING` | None (`psycopg2`/`neo4j`/`redis` not in `.venv`) | Local CSV/JSON/PT files only | Provision Docker Compose stack + Flyway/SQL schemas + Neo4j loader | P0 |
| Async Job Queue & Streaming Telemetry (Celery/RQ + SSE) | Infrastructure | All | `MISSING` | None | Synchronous CLI execution only | Add Redis + Celery/RQ workers (`cpu-quantum` & `gpu-ml`) + SSE | P0–P1 |
| SME Supply Chain Graph Queries & Risk Propagation API | Integration | SME | `IMPLEMENTED_NOT_INTEGRATED` | `schema/graph.py`, `labels/risk_labels.py` | Graph exists in CSV; `sme-data.js` hand-authored | Sync graph to Neo4j + implement wave propagation endpoint | P1 |
| SME Counterfactual Scenario Simulation & Action Center | Application backend | SME | `REQUIRES_REFACTORING` / `MISSING` | `simulation/engine.py` | Simulator runs full synthetic horizon only; no Action DB | Refactor simulator for targeted scenarios; build Action Center DB | P1–P2 |
| Angular Frontend Migration (44 prototype screens) | Frontend | All | `MISSING` (prototype exists) | `UI design/quantum-supply-prototype/` | Static HTML/CSS/JS with 0 HTTP calls | Scaffold Angular workspace, port CSS/shared UI, migrate 4 personas | P0–P1 |
