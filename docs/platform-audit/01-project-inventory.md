# 01 — Complete Project Inventory

**Audit Date:** 2026-12-01  
**Workspace Audited:** `/home/aditya/Desktop/MtechProjectWork` (branch `UI-addition`, HEAD `08dbe49`)  
**Scope:** End-to-end discovery of all code modules, UI prototypes, configuration files, datasets, experiment artifacts, tests, notebooks, and missing platform layers.

---

## 1. Executive Inventory Summary

The repository at `/home/aditya/Desktop/MtechProjectWork` is a **research-first Python package (`scm-dataset`) plus a static HTML/CSS/JS UI/UX prototype (`UI design/quantum-supply-prototype/`)**. Contrary to what a full multi-persona enterprise application requires, **no Spring Boot backend, no Angular frontend, no database schemas/containers, no workflow/task queue, and no REST/WebSocket API layer exist in the repository**.

| Asset Category | Count / Size | Present? | Location |
|---|---|---|---|
| Core Python package (`scm_dataset`) | ~72 `.py` files (10,840 LOC) | Yes | `src/scm_dataset/` |
| Experiment & utility CLI scripts | 82 `.py` scripts | Yes | `scripts/` |
| Automated pytest suite | 46 test files (`513 passed, 2 skipped`) | Yes | `tests/` |
| YAML experiment/generator configs | 21 `.yaml` files | Yes | `configs/` |
| Jupyter notebooks | 1 (`walkthrough.ipynb`) | Yes | `notebooks/` |
| Datasets (raw, processed, generated, benchmark) | 4 benchmark datasets + 3 raw sources | Yes | `data/` |
| Experiment runs & checkpoints | 1,726 `.pt` checkpoints across 18 dirs | Yes | `experiments/` |
| Standalone quantum backend feasibility scripts | 33 `.py` scripts (CUDA-Q / qBraid) | Yes | `experiments/cudaq*`, `experiments/qbraid/` |
| Static HTML/CSS/JS UI prototype | 44 `.html`, 12 `.js`, 3 `.css` (12,297 LOC) | Yes | `UI design/quantum-supply-prototype/` |
| Persona API/Entity design docs (prototype sketches) | 11 `.md` files | Yes | `UI design/quantum-supply-prototype/*/docs/` |
| Research & phase reports | 80+ `.md` / `.docx` files | Yes | `docs/` |
| Spring Boot Java backend (`pom.xml`, `*.java`) | 0 files | **No (MISSING)** | — |
| Angular TypeScript frontend (`angular.json`, `*.ts`) | 0 files | **No (MISSING)** | — |
| Databases / Docker / Compose / SQL | 0 files | **No (MISSING)** | — |
| MLflow / Optuna / Celery / RQ / FastAPI | 0 files, not in `.venv` | **No (MISSING)** | — |

---

## 2. Repository & Module Inventory Table

| Repository / Module | Technology | Purpose | Entry Points | Inputs | Outputs | Dependencies | Execution Status | Reusability | Integration Status |
|---|---|---|---|---|---|---|---|---|---|
| `src/scm_dataset/schema/` | Python 3.12 (`dataclasses`, `enum`) | 6-node / 9-edge SCM ontology, event dataclass, referential integrity validator | Imported by generator, export, modeling | Python objects | Validated `SupplyChainGraph`, `Event` | stdlib | `IMPLEMENTED_AND_WORKING` (`tests/test_schema.py` passes) | High — canonical domain schema | Connected to Python pipeline; disconnected from UI/DB |
| `src/scm_dataset/generator/` | Python, `numpy`, `pyyaml` | Config-driven synthetic supply chain topology generator (preferential attachment) | `scripts/generate_topology.py`, `generate_graph()` | `GeneratorConfig` YAML | `SupplyChainGraph` (2,670 nodes, 7,675 edges default) | `numpy`, `pyyaml` | `IMPLEMENTED_AND_WORKING` (`tests/test_topology.py`) | High — clean Python API | Connected to simulation & export; disconnected from DE UI |
| `src/scm_dataset/operations/` & `simulation/` | Python, `numpy` | Discrete-time (104-week) demand, production, inventory, procurement simulator | `scripts/generate_normal.py`, `run_simulation()` | `SupplyChainGraph`, `GeneratorConfig` | `OperationsResult` (6 time-series record tables + events) | `numpy` | `IMPLEMENTED_AND_WORKING` (`tests/test_simulation.py`) | High — clean Python API | Connected to events & labels; disconnected from SME Scenario UI |
| `src/scm_dataset/real_data/` | Python, `pandas`, `openpyxl` | Downloads/calibrates WGI & INFORM country risks; maps NIST structural stats | `scripts/download_real_data.py`, `scripts/calibrate.py` | `data/raw/{wgi,inform,nist}` | `data/processed/region_risk_calibration.csv`, `nist_structural_stats.json` | `pandas`, `openpyxl` | `IMPLEMENTED_AND_WORKING` (`tests/test_real_data.py`) | High — opt-in via `RealDataConfig` | Connected to topology generator |
| `src/scm_dataset/events/` | Python, `numpy` | 5 black-swan event types (severity 1–5) + duration/delay/recovery curves | `scripts/generate_black_swan.py`, `maybe_generate_events()` | `SupplyChainGraph`, `EventsConfig` | `list[Event]` | `numpy` | `IMPLEMENTED_AND_WORKING` (`tests/test_events.py`) | High — pluggable into simulator | Connected to `simulation/engine.py` |
| `src/scm_dataset/labels/` | Python, `pandas`, `numpy` | Post-simulation ground-truth labels for suppliers, materials, plants, products, event impact | Called by `scripts/generate_{normal,black_swan}.py` | `SupplyChainGraph`, `OperationsResult` | 4 label CSVs + `event_impact.csv` | `pandas`, `numpy` | `IMPLEMENTED_AND_WORKING` (`tests/test_labels.py`) | High | Connected to benchmark export |
| `src/scm_dataset/validation/` | Python, `pandas`, `networkx`, `scipy` | Post-export constraints, topology Gini/clustering, KS/Wasserstein, event monotonicity checks | `scripts/validate_dataset.py` | Exported dataset CSV dir | 4 JSON reports in `<dataset>/validation/` | `pandas`, `networkx`, `scipy` | `IMPLEMENTED_AND_WORKING` (`tests/test_validation.py`) | High — reusable validation engine | Connected to CLI; disconnected from DE Data Quality UI |
| `src/scm_dataset/export/` & `benchmark/` | Python, `pandas`, `pyyaml` | CSV serialization, provenance metadata, temporal/scenario/severity splits, `feature_audit.csv` | `scripts/build_benchmark.py` | `data/generated/*` | `data/benchmark/*`, `benchmark_manifest.json` | `pandas`, `pyyaml` | `IMPLEMENTED_AND_WORKING` (`tests/test_benchmark.py`) | High | Connected to modeling `data.py` |
| `src/scm_dataset/modeling/` (Classical GNN) | PyTorch 2.14, PyG 2.8, scikit-learn | Leakage-audited feature builder, `HeteroGraphSAGE`, `HeteroGAT`, `BipartiteGCNConv`/`HeteroGCN`, training, eval, recalibration, significance | `scripts/run_graphsage_experiment.py`, `train_graphsage.py`, `evaluate_graphsage.py` | `data/benchmark/<id>`, YAML config | `model.pt`, `preprocessing/`, `predictions.csv`, `metrics.json`, `supplier_risk_ranking.csv`, plots | `torch`, `torch_geometric`, `sklearn`, `matplotlib` | `IMPLEMENTED_AND_WORKING` (513 pytest pass) | High — modular `prepare()`, `train_graphsage()`, `evaluate_experiment()` | Disconnected from DS UI & SME UI; no HTTP serving |
| `src/scm_dataset/modeling/qgnn*.py`, `quantum/`, `quantum_encoding/`, `qgnn_research_validation/` | PennyLane 0.45.1, Qiskit 2.6.2, PyTorch | Hybrid QGNN v1–v4, Angle/Amplitude/Basis encodings, Qiskit transpilation/costing, 30-seed validation & controls | `scripts/run_qgnn*_experiment.py`, `run_quantum_encoding_experiment.py`, `run_stage*.py` | Frozen GNN checkpoint + `BenchmarkData` | `model.pt`, metrics, circuit metrics JSON, transpilation JSON | `pennylane`, `qiskit`, `qiskit-aer`, `torch` | `IMPLEMENTED_AND_WORKING` (CPU `default.qubit`+`backprop`) | High for PennyLane/Qiskit; `qgnn.py` v1–v3 legacy vs `quantum/` v4 | Disconnected from QE UI; no live circuit API |
| `experiments/cudaq/`, `cudaq_predictive/`, `qbraid/` | CUDA-Q 0.17.0 (isolated), qBraid SDK (external) | Backend feasibility benchmarks & numerical equivalence validation | Standalone `.py` scripts (`experiments/cudaq/*.py`, `experiments/qbraid/*.py`) | Representative circuits / embeddings | JSON/CSV benchmarks & docs (`docs/cudaq/`, `docs/qbraid/`) | `cudaq` (NOT in `.venv`), `qbraid` (NOT in `.venv`) | `IMPLEMENTED_NOT_INTEGRATED` (`experiments/qbraid/smoke_test.py` breaks root `pytest`) | Reference only — formally **rejected** for training | Explicitly isolated; not part of `scm_dataset` |
| `UI design/quantum-supply-prototype/` | Static HTML5, CSS3, Vanilla JS, Chart.js 4.4.1, ECharts 5.5.0, Cytoscape 3.28.1, Three.js 0.128.0, Lucide 0.344.0 | 44-page interactive prototype across 4 personas + `login.html` + `index.html` | Open via static file server (`.claude/launch.json`) | Hardcoded/seeded JS mock modules (`de-data.js`, `ds-data.js`, `qe-data.js`, `sme-data.js`) | Interactive browser prototype | CDN scripts (`Chart.js`, `ECharts`, `Cytoscape`, `Three.js`, `Lucide`, Google Fonts) | `IMPLEMENTED_AND_WORKING` (as static mock UI) | High visual/UX & CSS token reuse (`design-system.css`); JS data is 100% mock | **0% connected** to Python or any backend (`0` `fetch`/WS/SSE calls) |
| `notebooks/walkthrough.ipynb` | Jupyter | Interactive walkthrough of Phases 1–3 (graph, topology, normal sim) | `jupyter notebook` | `configs/base.yaml` | Inline matplotlib plots | `jupyter`, `matplotlib` | `IMPLEMENTED_BUT_UNTESTED` (in this audit) | Educational/demo only | Logic already lives in `src/scm_dataset/`; notebook wraps it |
| `report_build/`, `MSE_Phase1/` | Node.js (`package.json`), Python | Academic report `.docx` and presentation diagram generation | `build_report.js`, `make_diagrams.py` | `docs/`, `experiments/` CSVs | `QGNN_V4_Final_Research_Report.docx`, figures | Node `docx` | Ancillary research tooling | Not part of runtime application | N/A |

---

## 3. Notable Disconnected / Orphaned / Duplicate Artifacts Found

1. **Orphaned DataCo artifacts (`data/processed/dataco_graph{,_base,_enriched}.pt`, ~111 MB total):** Left over from an exploratory check; explicitly flagged as orphaned and unused in `docs/results/PHASE_11_GENERALIZATION_REPORT.md` (`L22`, `L262`). No code in `src/` or `scripts/` loads them.
2. **Duplicate / Evolving QGNN Implementations:** Four generations exist side-by-side (`qgnn.py`, `qgnn_v2.py`, `qgnn_v2_reupload.py`, `qgnn_v3.py`, `quantum/`, `quantum_encoding/`, `qgnn_research_validation/controlled_qubit_budget.py`) because research policy forbade modifying earlier phases. Production integration should consolidate on `quantum/` + `quantum_encoding/` while preserving v1–v3 for archival reproducibility if needed.
3. **CUDA-Q & qBraid Pytest Collection Issue:** Running bare `pytest` at repo root fails collection (`experiments/qbraid/smoke_test.py` raises `ModuleNotFoundError: No module named 'qbraid'`). Running `pytest tests/` passes **513 passed, 2 skipped** (`test_phase14_cudaq_benchmark.py` and `test_phase15_cudaq_cross_target.py` skip when `cudaq` is absent).
4. **Prototype Schema Divergence from Real Backend (`scm_dataset`):** The UI prototype's mock data (`de-data.js`, `sme-data.js`, `ds-data.js`, `qe-data.js`) uses simplified/different domain abstractions compared to `src/scm_dataset/`:
   - Prototype DE/SME assumes 4 homogeneous-ish tiers (`Supplier → Manufacturer → Distributor → Retailer`) and 13 named suppliers with string IDs (`meridian`), whereas `scm_dataset` has **6 node types** (`Supplier`, `ProcurementOrder`, `Material`, `Plant`, `Product`, `Region`) and **9 typed edges** (`300` suppliers, `2,000` orders, `100` materials, `50` plants, `200` products, `20` regions = `2,670` nodes).
   - Prototype DS assumes 64-dim output embeddings (`sage-3l-h128-v12`), whereas `scm_dataset` uses `hidden_dim=128` 2-layer encoders (`128`-D frozen embeddings).
   - Prototype QE assumes 8-qubit ring circuits with IBM Eagle / IonQ Aria / CUDA-Q / PennyLane GPU, whereas actual validated research uses 6-qubit angle (`strongly_entangling`, 2 layers) and 3-qubit amplitude encoding on PennyLane `default.qubit` + `backprop`.
5. **Uncommitted Working Tree State on `UI-addition`:** `git status` shows modified/deleted/untracked files under `UI design/quantum-supply-prototype/data-scientist/` and `quantum-engineer/` (refactoring old DS/QE pages into the 10–12 module structure with `ds-data.js`, `ds-viz.js`, `qe-data.js`, `qe-viz.js`).
6. **External Sibling Folders on Desktop (`/home/aditya/Desktop/`):** Folders such as `ClassicalGNN`, `QMLRepo`, `CudaQ`, `SCM-AI-AGENT`, `MtechProject` exist outside `MtechProjectWork` as separate historical/exploratory directories; none are imported or referenced by `MtechProjectWork`.
