# 22 — Prioritized Implementation Roadmap & Final Assessment

---

## 1. Prioritized Implementation Roadmap (P0 → P3)

### P0 — Foundation (Establishes Functioning End-to-End Platform)

| Task ID | Task & Description | Existing Code to Reuse | Dependencies | Affected Layers / Personas | Complexity | Acceptance Criteria |
|---|---|---|---|---|---|---|
| **P0-1** | **Infrastructure & Schemas:** Provision PostgreSQL, Neo4j, Redis, Docker Compose; create Flyway SQL schema for Users, Projects, DatasetVersions, Models, Embeddings, Jobs, Predictions. | None (greenfield) | Docker | Database, Infra (All) | Medium | `docker compose up` healthy; migrations pass |
| **P0-2** | **Spring Boot Core & Auth/RBAC:** Scaffold Spring Boot 3 (Java 17), JWT auth, 4 persona roles, Project CRUD, Job entity & SSE relay. | API specs in `*/docs/*_API_MAPPING.md` | P0-1 | Application backend (All) | Medium | Authenticated `/api/v1/auth/me`, `/projects`, `/jobs/{id}` work |
| **P0-3** | **Python FastAPI + Celery Runtime:** Wrap `src/scm_dataset` in FastAPI + Redis/Celery workers (`cpu-quantum` & `gpu-ml`). | `src/scm_dataset/` | P0-1 | Application backend, Infra (All) | Medium | Sync healthcheck + async test job updates PostgreSQL status |
| **P0-4** | **Dataset Generation & Catalog Integration:** Wrap `generate_graph`, `run_simulation`, `events`, `labels`, `splits` as async pipeline job; sync published graph to Neo4j; persist `DatasetVersion` metadata. | `generator/`, `simulation/`, `events/`, `labels/`, `benchmark/` | P0-2, P0-3 | Data Eng, Integration (DE, DS, SME) | Medium | Generate & publish `scm_v1` dataset via API; Neo4j populated |
| **P0-5** | **GNN Training & Model Registry Bridge:** Wrap `prepare()`, `train_graphsage()`, `evaluate_experiment()` in Celery GPU/CPU worker; persist `RegisteredModel` + `SeedRun` + `model.pt` + `preprocessing/`. | `modeling/{pipeline,train,evaluate,graphsage,gat,gcn}.py` | P0-4 | ML, MLOps (DS) | Medium | Train GraphSAGE/GAT/GCN via API; promote model to `production` |
| **P0-6** | **Embedding Publisher & Quantum Head Serialization Fix:** Persist `extract_supplier_embeddings()` to Parquet/`.pt` with `EmbeddingArtifact` provenance; fix `quantum_v4`/`quantum_encoding` config saving so `model.pt` reloads cleanly. | `graph_embedding_reduction.py`, `quantum/`, `quantum_encoding/` | P0-5 | Integration, Quantum (DS, QE) | Medium | DS publishes embedding artifact; QE loads & runs QGNN training via API |
| **P0-7** | **Label-Free Inference Service:** Extract label-free `predict_snapshot()` from `evaluate.py` so SMEs can score live/latest snapshots using promoted Classical or QGNN checkpoints without needing `supplier_labels.csv`. | `modeling/{features,preprocessing,hetero_graph,evaluate}.py` | P0-5, P0-6 | ML, Integration (SME) | Medium | `POST /api/v1/inference/run` returns ranked supplier risk probabilities |
| **P0-8** | **Angular Workspace Shell & Auth:** Scaffold Angular 18+ standalone workspace, port `design-system.css`, `components.css`, `layouts.css`, build `WorkspaceShellComponent`, `LoginComponent`, auth/role guards, HTTP interceptors. | `UI design/quantum-supply-prototype/{assets/css,login.html,index.html}` | P0-2 | Frontend (All) | Medium | Login + persona switching + shared shell match prototype visually |

### P1 — Core Persona Workflows

| Task ID | Task & Description | Existing Code to Reuse | Dependencies | Personas | Complexity | Acceptance Criteria |
|---|---|---|---|---|---|---|
| **P1-1** | **DE Core Pages & APIs:** Synthetic Generator Studio (aligned to 6-node ontology or explicit tier mapping), Dataset Explorer (profiler/outliers/correlations), Graph Studio (connectivity + dup-edge check), Data Quality (`validate_dataset`), Catalog & Versioning. | `validation/`, `export/csv.py`, `de-viz.js` | P0-4, P0-8 | DE | High | DE can generate, explore, validate, compare, and publish a dataset in Angular |
| **P1-2** | **DS Core Pages & APIs:** Dataset Selection, Architecture Studio, Experiment Manager, Live Training Monitor (SSE + grad norm + GPU telemetry), Evaluation Studio (dynamic threshold slider), Model Comparison, Statistical Analysis (`significance.py`, `effect_size.py`), Registry. | `modeling/{metrics,calibration,recalibration,significance,effect_size}.py` | P0-5, P0-8 | DS | High | DS executes full train → monitor → evaluate → Holm stats → register → publish embeddings flow |
| **P1-3** | **QE Core Pages & APIs:** Framework/Backend Manager (`execution_matrix.py`), Embedding Studio (PCA + preview), Circuit Designer (interactive QNode + partial-trace Bloch + statevector + versions), Circuit Optimization (`transpilation.py` + `Operator` equiv), Execution Manager, Metrics Dashboard, Experiment Comparison. | `quantum/`, `quantum_encoding/{costing,transpilation,execution_matrix}.py`, `quantum-visualization.js` | P0-6, P0-8 | QE | High | QE consumes DS embeddings, designs/optimizes/runs PennyLane/Qiskit circuits, compares vs classical |
| **P1-4** | **SME Core Pages & APIs:** Executive Control Tower, Network Explorer (5 Neo4j-backed Cytoscape views), Supplier Intelligence (real risk + criticality + downstream Neo4j impact), Risk Propagation waves, Inventory & Procurement views, Historical Analytics. | `schema/graph.py`, `labels/risk_labels.py`, `sme-graph.js`, `sme-viz.js` | P0-4, P0-7, P0-8 | SME | High | SME views real predicted supplier risks & traverses Neo4j supply chain graphs |

### P2 — Advanced Research & Operational Capabilities

| Task ID | Task & Description | Existing Code to Reuse | Dependencies | Personas | Complexity |
|---|---|---|---|---|---|
| **P2-1** | **Optuna HPO Sweeps:** Implement `HPOSweep`/`HPOTrial` runner wrapping `train_graphsage()` + fANOVA parameter importance + Angular `HpoSweepsComponent`. | `modeling/train.py` | P1-2 | DS | Medium |
| **P2-2** | **Explainability (SHAP / GNNExplainer / GAT Attention):** Add PyG `GNNExplainer` + `shap` + `GATConv(..., return_attention_weights=True)` to power DS Explainability & SME Supplier Drawer. | `graphsage.py`, `gat.py`, `gcn.py` | P0-5, P1-2, P1-4 | DS, SME | High |
| **P2-3** | **Counterfactual Scenario Simulation & Action Center:** Refactor `simulation/engine.py` for targeted "what-if" disruption + mitigation runs; build Recommendation generator & Approval/Audit trail in Spring Boot. | `simulation/engine.py`, `events/` | P1-4 | SME | High |
| **P2-4** | **Quantum Noise & Error Mitigation:** Implement `qiskit_aer.noise.NoiseModel` (depolarizing, amplitude/phase damping), shot simulation, readout mitigation, and ZNE + Resource Estimator calibrated fit. | `qiskit_aer`, `costing.py` | P1-3 | QE | Medium |
| **P2-5** | **Data Sources Upload, Pipeline DAG & Drift Monitoring:** Add CSV/JSON/Parquet upload ingestion, Celery DAG builder with step retry, and PSI/KS drift alert monitor. | `real_data/`, `dataset_comparison.py` | P1-1 | DE | High |
| **P2-6** | **GPU Acceleration for Classical GNNs & Geographic Geocoding:** Enable `.to('cuda')` option in `train.py` (verifying determinism) and add country/plant lat-lng coordinates for Plants & Logistics map. | `train.py`, `real_data/calibrator.py` | P0-5 | DS, SME | Low–Medium |

### P3 — Future Enhancements

- External QPU provider connectors (IBM Quantum Runtime / IonQ / optional qBraid hardware validation post-training) and optional MLflow tracking server sync.
- Multi-horizon inventory/risk time-series forecasting with confidence intervals (`inventory-intelligence.html`).
- Multi-user collaboration, scheduled cron data/retraining pipelines, and Kubernetes Helm deployment manifests.

---

## 2. Final Assessment — Direct Answers to the 16 Audit Questions

1. **How much of the application already exists?**  
   **~100% of the core offline ML/Data/Quantum research Python library exists (`src/scm_dataset/`, 10,840 LOC, 513 passing tests) and 100% of the static UI/UX visual prototype exists (44 HTML pages),** while **0% of the application backend, databases, job queues, serving APIs, and Angular code exists.**
2. **Which HTML UI features are currently mock-only?**  
   **All 44 HTML pages (`100%`).** Zero `fetch`, `XMLHttpRequest`, `WebSocket`, or `EventSource` calls exist anywhere in `UI design/quantum-supply-prototype/`. Every chart, table, KPI, progress bar, and button mutates deterministic seeded-PRNG JS data (`de-data.js`, `ds-data.js`, `qe-data.js`, `sme-data.js`) in memory only.
3. **Which Spring Boot APIs already exist?**  
   **None (0).** No Java files, `pom.xml`, `build.gradle`, controllers, entities, or Spring Boot services exist in the repository.
4. **Which Python modules can be integrated immediately?**  
   `schema/`, `generator/`, `operations/`, `simulation/engine.py`, `events/`, `labels/`, `real_data/`, `validation/`, `export/`, `benchmark/splits.py`, and `modeling/{data,features,preprocessing,hetero_graph,graphsage,gat,gcn,model_registry,losses,metrics,calibration,calibration_analysis,recalibration,significance,effect_size,early_warning_metrics,risk_ranking_metrics,quantum/,quantum_encoding/}` can all be wrapped immediately by a Python service.
5. **Which GNN implementations are reusable?**  
   All three — `HeteroGraphSAGE` (`graphsage.py`), `HeteroGAT` (`gat.py`), and `HeteroGCN` + `BipartiteGCNConv` (`gcn.py`) — are clean, modular PyTorch/PyG `nn.Module`s with a uniform `encode()` / `forward()` contract and `model_registry.build_model()` factory.
6. **Can existing training pipelines be invoked programmatically?**  
   **Yes.** `load_config()` → `prepare()` → `train_graphsage()` → `evaluate_experiment()` (and `build_v4_prepared()` + `train_v2_head()` / `train_v4_head_with_diagnostics()` for QGNN) are clean Python functions. However, they execute synchronously on CPU, print to stdout, lack progress/cancellation hooks, and lack live GPU/RAM telemetry.
7. **Can existing trained models serve predictions?**  
   **Only offline on full benchmark directories that include ground-truth `labels/supplier_labels.csv` and `splits/*.csv`.** There are 1,726 saved `.pt` checkpoints, and `scripts/evaluate_graphsage.py` can re-score benchmark runs, **but** no label-free inference pipeline (`predict_snapshot()`) or HTTP serving endpoint exists for live SME predictions, and saved quantum head `model.pt` files lack full `quantum_v4` / `quantum_encoding` config serialization in `config.yaml`.
8. **Are embeddings versioned and transferable?**  
   **No.** `graph_embedding_reduction.extract_supplier_embeddings()` computes 128-D embeddings in memory only and discards them after the script exits. There is no persisted `EmbeddingArtifact` file, version ID, or DS→QE handoff store.
9. **Can the quantum implementations execute end-to-end?**  
   **Yes for offline variational QGNN training & Qiskit transpilation costing via CLI** (PennyLane `default.qubit`+`backprop` and `qiskit.transpile()`). **No for interactive circuit designer features** (arbitrary gate sequences, partial-trace Bloch vectors, statevector readback, shot-based sampling, Aer noise models, ZNE/readout mitigation, or hardware QPU execution). CUDA-Q and qBraid exist only in isolated rejected benchmark scripts and are absent from `.venv`.
10. **Can the hybrid QGNN pipeline run end-to-end?**  
    **Yes via CLI** (`scripts/run_qgnn_v4_experiment.py` and `scripts/run_quantum_encoding_experiment.py`), provided a classical GNN checkpoint already exists on disk. **No via any web API/UI**, and it is a two-stage frozen-encoder pipeline (by research design), not joint end-to-end GNN+quantum backpropagation.
11. **What ML capabilities are missing?**  
    Optuna/automated HPO, SHAP / `GNNExplainer` / GAT attention-weight export, label-free live inference API, model registry DB with promotion/rollback, GPU execution in `train.py`, LR scheduling, mid-training checkpoint resumption, live epoch telemetry streaming, and multi-horizon SME inventory/risk forecasting.
12. **What quantum capabilities are missing?**  
    Interactive arbitrary-gate circuit executor, partial-trace single-qubit Bloch vectors & statevector/probability readback API, finite-shot simulation, Qiskit Aer `NoiseModel` + ZNE/readout error mitigation, `CircuitVersion` persistence, full `quantum_v4`/`quantum_encoding` config serialization, calibrated resource runtime model, and real QPU adapters.
13. **What backend integrations are missing?**  
    The entire Spring Boot REST/Auth/RBAC/Project/Catalog/Registry/Orders/Actions API (~86+ endpoints), the Python FastAPI ML/Quantum runtime wrapper, Celery/RQ async worker queues, SSE/WebSocket progress streaming, and Neo4j graph synchronization.
14. **What database changes are required?**  
    Databases do not exist yet (`MISSING`) — full greenfield provisioning of PostgreSQL (relational metadata, jobs, registry, predictions, actions, audit logs), Neo4j (multi-tier SCM graph queries), Redis (broker + pub/sub), and structured Artifact/Object storage is required.
15. **What is required to migrate the UI to Angular?**  
    Scaffold an Angular 18+ standalone workspace; import `design-system.css`, `components.css`, `layouts.css` verbatim; replace `shared.js` DOM manipulation with Angular components/Reactive Forms; replace `lucide` CDN with `lucide-angular`; wrap Chart.js, ECharts, Cytoscape.js, and Three.js in lifecycle-managed Angular components; discard `de-data.js`/`ds-data.js`/`qe-data.js`/`sme-data.js` mock files in favor of typed Spring Boot `HttpClient`/SSE services; and reconcile UI schema discrepancies (4-tier vs 6-node SCM ontology, 64-D vs 128-D embeddings).
16. **What must be built first to enable an end-to-end workflow?**  
    **(1)** Docker Compose (PostgreSQL + Neo4j + Redis) → **(2)** Spring Boot Core + Auth/Job API → **(3)** Python FastAPI + Celery service wrapping `scm_dataset` → **(4)** Dataset Publish + Neo4j Sync → **(5)** GNN Training + Model Registry + `EmbeddingArtifact` Publisher → **(6)** Label-Free Inference & Quantum Head Runtime → **(7)** Angular Shell + incremental persona route migration.

---

## 3. Recommended Implementation Sequence

1. **Sprint 1 (P0 Foundation):** Provision PostgreSQL/Neo4j/Redis; stand up Spring Boot skeleton (JWT, Projects, Jobs) and Python FastAPI + Celery worker wrapping `scm_dataset`.
2. **Sprint 2 (P0 Data → ML → Quantum → Inference Spine):** Implement Dataset Publish + Neo4j sync, GNN Training + Model Registry, `EmbeddingArtifact` persistence + QGNN config serialization fix, and label-free `predict_snapshot()` inference.
3. **Sprint 3 (P0/P1 Angular Shell & DE/DS Integration):** Scaffold Angular workspace preserving CSS tokens, migrate DE (Generator/Explorer/Quality/Catalog) and DS (Experiments/Monitor/Eval/Stats/Registry) pages onto live APIs.
4. **Sprint 4 (P1 QE & SME Integration):** Migrate QE (Framework/Embedding/Circuit Designer/Optimization/Execution/Comparison) and SME (Control Tower/Network Explorer/Supplier Intelligence/Risk Propagation) pages onto live Neo4j + Python/Spring APIs.
5. **Sprint 5 (P2 Research & Operational Depth):** Add Optuna HPO, `GNNExplainer`/SHAP, Counterfactual Scenario Simulation + SME Action Center, Aer Noise/Mitigation, and PSI/KS Data Drift Monitoring.
