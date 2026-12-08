# 21 — Proposed Target Architecture

**Important:** This document describes the **proposed target architecture** required to operationalize existing research implementations (`src/scm_dataset/`) and prototype screens (`UI design/quantum-supply-prototype/`). None of the backend/DB/Angular services shown below exist today.

---

## 1. Proposed Target Architecture Diagram

```mermaid
flowchart TB
    subgraph Client["1. Angular Standalone SPA (4 Persona Workspaces)"]
        ANG_Auth["Auth & Workspace Shell\n(JWT + Role Guards)"]
        ANG_DE["Data Engineer Feature\n(Reactive Forms, Chart.js, ECharts, SVG)"]
        ANG_DS["Data Scientist Feature\n(Cytoscape, SSE Monitor, Stats, Registry)"]
        ANG_QE["Quantum Engineer Feature\n(Three.js Bloch, Circuit SVG, Optim, Noise)"]
        ANG_SME["Supply Chain SME Feature\n(Cytoscape, Sankey, Scenarios, Actions)"]
    end

    subgraph Gateway["2. Spring Boot 3 Application Backend (Java 17+)"]
        SB_Auth["Security & RBAC\n(JWT / Users / Projects)"]
        SB_Core["Domain REST Controllers\n(Catalog, Registry, Circuits, Orders, Actions)"]
        SB_Job["Job Orchestration & SSE Relay\n(Job Status, Audit Events)"]
        SB_Proxy["Typed WebClient -> Python Runtime"]
    end

    subgraph DataLayer["3. Persistence & Graph Layer"]
        PG["PostgreSQL\n(Users, Projects, DatasetVersions, Models,\nEmbeddings, Executions, Predictions, Actions)"]
        NEO["Neo4j Graph DB\n(6 SCM Node Types, 9 Edge Types,\nFast Multi-Hop Propagation Queries)"]
        OBJ["Artifact / Object Store (Local Volume / MinIO)\n(CSVs, .pt Checkpoints, Embeddings.parquet, Plots)"]
        MLF["MLflow (Optional Phase 2)\nOR PG-backed Run Tracking"]
        RED["Redis\n(Celery Broker + Pub/Sub Telemetry)"]
    end

    subgraph PyRuntime["4. Python ML, Data & Quantum Runtime (FastAPI + Celery)"]
        FAST["FastAPI Internal API\n(Sync Inference, Stats, Transpile, Profiles)"]
        W_CPU["Celery CPU/Quantum Workers\n(Generator, Validation, PennyLane default.qubit,\nQiskit Transpile/Aer Noise, Scenario Sim)"]
        W_GPU["Celery GPU Worker (RTX 5060 Ti)\n(PyG GNN Training, HPO Optuna, GNNExplainer/SHAP)"]
        SCM["Reused Core: src/scm_dataset/\n(schema, generator, simulation, features,\ngraphsage/gat/gcn, quantum/, quantum_encoding/)"]
    end

    ANG_Auth & ANG_DE & ANG_DS & ANG_QE & ANG_SME -->|"HTTPS REST + SSE"| SB_Auth & SB_Core & SB_Job
    SB_Core --> PG & NEO
    SB_Job --> RED
    SB_Proxy --> FAST
    FAST --> RED
    FAST --> SCM
    W_CPU & W_GPU --> RED & PG & OBJ & SCM
    W_CPU --> NEO
```

---

## 2. Responsibility Boundaries (Why This Split Works)

1. **Angular Frontend:** Preserves `design-system.css`, `components.css`, `layouts.css`, Chart.js, ECharts, Cytoscape.js, and Three.js verbatim in visual style while replacing `*-data.js` mock files with typed Spring Boot REST/SSE services.
2. **Spring Boot Application Backend:** Owns authentication/RBAC, multi-tenant project isolation, transactional CRUD (DataSources, DatasetCatalog approvals, ModelRegistry stages, Purchase Orders, SME Action Center approvals, AuditEvents), Neo4j operational graph queries, and job lifecycle tracking. Does **not** reimplement ML, PyTorch, or PennyLane in Java.
3. **Python FastAPI + Celery Workers (`scm_dataset` runtime):** Wraps existing validated Python modules directly without rewriting `HeteroGraphSAGE`, `HeteroGAT`, `BipartiteGCNConv`, `HybridQuantumHead`, `QuantumEncodingHead`, or `run_simulation()`.
   - FastAPI handles low-latency synchronous requests (<1s): single-supplier inference, Qiskit transpilation preview, interactive small-qubit statevector/Bloch inspection, Welch/Holm statistical tests, dataset preview.
   - Celery workers handle long-running jobs: synthetic dataset generation, validation suites, classical GNN training, Optuna HPO sweeps, embedding publishing, QGNN training, noisy Aer sweeps, counterfactual scenario simulations.
4. **Databases:**
   - **PostgreSQL:** System of record for all relational entities, provenance links, job states, predictions, and audit logs.
   - **Neo4j:** Mirrors published `DatasetVersion` graphs for fast SME multi-hop downstream impact (`Supplier → Material → Plant → Product → Order`), risk propagation waves, and DS neighborhood ego-graphs.
   - **Artifact Store (filesystem volume or MinIO):** Stores large binary/tabular artifacts (`model.pt`, `preprocessing/*.json`, `embeddings.parquet`, dataset CSV/Parquet exports, `plots/*.png`), referenced by URI in PostgreSQL.
   - **Redis:** Task broker + real-time epoch/log pub-sub channel streamed via SSE to Angular.
