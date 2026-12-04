# 02 — Current System Architecture

**Audit Date:** 2026-12-01  
**Status Summary:** Offline Python research monolith + disconnected static HTML/CSS/JS prototype. Zero application backend, zero Angular code, zero database services.

---

## 1. Reality Check: What Actually Exists Today

The current system consists of **two completely disconnected halves** plus **two isolated feasibility sandboxes**:

1. **Research & ML Codebase (`src/scm_dataset/` + `scripts/` + `configs/` + `data/` + `experiments/`):**
   - Executed purely via **synchronous Python CLI scripts** inside `.venv` (Python 3.12.3, PyTorch `2.14.0+cu130`, PyG `2.8.0.post1`, PennyLane `0.45.1`, Qiskit `2.6.2`, `qiskit-aer 0.18.4`).
   - All persistence is **flat-file local filesystem storage** (`.csv`, `.json`, `.yaml`, `.pt`, `.png`).
   - Classical GNNs (`HeteroGraphSAGE`, `HeteroGAT`, `HeteroGCN`) and Quantum Heads (`HybridQuantumHead*`, `QuantumEncodingHead`) execute on **CPU** by default (`train.py` never calls `.to('cuda')`; PennyLane `default.qubit`+`backprop` runs on CPU despite RTX 5060 Ti CUDA being available).
2. **Static UI/UX Prototype (`UI design/quantum-supply-prototype/`):**
   - 44 HTML pages, 12 JS files, 3 CSS files served as static files.
   - Contains **zero HTTP (`fetch`/`XHR`), WebSocket, or SSE calls** (`grep` confirmed 0 occurrences).
   - Populated exclusively by 4 deterministic seeded-PRNG mock JS modules (`de-data.js`, `ds-data.js`, `qe-data.js`, `sme-data.js`).
   - State changes (e.g., "Approve & publish", "Launch experiment", "Promote") mutate in-memory JS variables only and reset on page reload.
3. **Missing Layers:**
   - **Spring Boot Application Backend:** `MISSING` (no Java source, no `pom.xml`/`build.gradle`).
   - **Python ML/Quantum Inference & Job Service (e.g., FastAPI + Celery/RQ):** `MISSING`.
   - **Angular Frontend:** `MISSING`.
   - **Databases (PostgreSQL, Neo4j, Redis, MLflow, S3/MinIO):** `MISSING`.

---

## 2. Current Architecture Diagram

```mermaid
flowchart TB
    subgraph Browser["Browser (Static Prototype Only — UI design/quantum-supply-prototype/)"]
        Login["login.html / index.html"]
        DE_UI["Data Engineer UI (10 HTML pages)\nde-data.js + de-viz.js + QSCGraph"]
        DS_UI["Data Scientist UI (12 HTML pages)\nds-data.js + ds-viz.js + Cytoscape"]
        QE_UI["Quantum Engineer UI (10 HTML pages)\nqe-data.js + qe-viz.js + Three.js"]
        SME_UI["Supply Chain SME UI (10 HTML pages)\nsme-data.js + sme-graph.js + ECharts"]
    end

    subgraph Missing["MISSING APPLICATION & INFRASTRUCTURE LAYERS"]
        Angular["Angular SPA\n[MISSING]"]
        Spring["Spring Boot REST/Auth/Orchestration API\n[MISSING]"]
        PyAPI["Python ML/Quantum Runtime Service (FastAPI)\n[MISSING]"]
        Queue["Job Queue & Workers (Redis / Celery / RQ)\n[MISSING]"]
        DBs["PostgreSQL / Neo4j / MLflow / Object Store\n[MISSING]"]
    end

    subgraph LocalPython["Local Python Research Runtime (.venv — CLI Scripts Only)"]
        CLI_Data["scripts/generate_*.py, calibrate.py,\nvalidate_dataset.py, build_benchmark.py"]
        CLI_ML["scripts/run_graphsage_experiment.py,\ntrain_graphsage.py, evaluate_graphsage.py"]
        CLI_Q["scripts/run_qgnn_v4_experiment.py,\nrun_quantum_encoding_experiment.py, run_stage*.py"]

        Pkg_Data["scm_dataset: schema, generator, simulation,\nreal_data, events, labels, validation, benchmark"]
        Pkg_ML["scm_dataset.modeling: features, preprocessing,\nhetero_graph, graphsage/gat/gcn, train, evaluate"]
        Pkg_Q["scm_dataset.modeling: graph_embedding_reduction,\nquantum/, quantum_encoding/, qgnn_v2..v3"]
    end

    subgraph LocalFS["Local Filesystem Storage"]
        Raw["data/raw/ (WGI, INFORM, NIST)"]
        Gen["data/generated/ & data/benchmark/\n(CSV, JSON, YAML splits)"]
        Exp["experiments/\n(1,726 .pt checkpoints, metrics.json,\npredictions.csv, plots/)"]
    end

    subgraph Isolated["Isolated Research Sandboxes (Outside .venv)"]
        CUDAQ["experiments/cudaq* (CUDA-Q 0.17.0 — REJECTED)"]
        QBRAID["experiments/qbraid (qBraid SDK — REJECTED)"]
    end

    CLI_Data --> Pkg_Data
    CLI_ML --> Pkg_ML
    CLI_Q --> Pkg_Q
    Pkg_Data --> Raw
    Pkg_Data --> Gen
    Pkg_ML --> Gen
    Pkg_ML --> Exp
    Pkg_Q --> Exp

    Browser -. "NO CONNECTION (0 HTTP/WS calls)" .-x Missing
    Missing -. "NOT BUILT" .-x LocalPython
```

---

## 3. Existing vs. Missing Integration Boundaries

| Boundary | Current Mechanism | Status | Gap |
|---|---|---|---|
| **UI ↔ Backend API** | None; static JS mock modules | `MISSING` | Every UI page needs REST/SSE endpoints & Angular HttpClient services |
| **Backend ↔ Data Generator** | Manual CLI execution (`scripts/generate_*.py`) | `IMPLEMENTED_NOT_INTEGRATED` | Need async job wrapper + DatasetVersion persistence |
| **Data Engineer ↔ Data Scientist** | Shared directory `data/benchmark/<dataset_id>` + `benchmark_manifest.json` | `IMPLEMENTED_NOT_INTEGRATED` | File-path coupling (`configs/*.yaml`); no DB catalog or API |
| **Data Scientist ↔ Quantum Engineer** | `find_latest_encoder_checkpoint()` scans `experiments/classical_gnn/` by filesystem mtime + `extract_supplier_embeddings()` in RAM | `REQUIRES_REFACTORING` | Embeddings are **not persisted or versioned** as artifacts; fragile filesystem scan |
| **Quantum Engineer ↔ Circuit Execution** | Direct `qml.qnn.TorchLayer` in training scripts; Qiskit `transpile()` in `transpilation.py` | `IMPLEMENTED_NOT_INTEGRATED` | No unified framework adapter for inference/interactive circuit inspection |
| **ML/QGNN ↔ SME Control Tower** | `evaluate.py` writes `predictions.csv` & `supplier_risk_ranking.csv` per run dir | `IMPLEMENTED_NOT_INTEGRATED` | No production inference/serving endpoint, no DB storage for predictions, no scenario simulator API, no action approval state |
