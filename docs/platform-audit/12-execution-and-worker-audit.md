# 12 — ML & Quantum Execution & Worker Infrastructure Audit

**Audit Scope:** Execution mechanisms, concurrency, job lifecycle, GPU/CPU resource utilization, and async infrastructure across `src/`, `scripts/`, and `.venv`.

---

## 1. Execution Infrastructure Verification

- **Installed task/web libraries in `.venv`:** `fastapi`, `uvicorn`, `celery`, `rq`, `redis` are **all absent** (`ModuleNotFoundError`).
- **Hardware verified on host:**
  - CPU: Intel Core i7-14700K (20 cores / 28 threads), 31 GiB RAM (`docs/cudaq/ENVIRONMENT_AUDIT.md`).
  - GPU: NVIDIA GeForce RTX 5060 Ti (16 GiB VRAM, Blackwell cc 12.0), CUDA 13.0, `torch 2.14.0+cu130` (`torch.cuda.is_available() == True`).
  - PennyLane: `default.qubit` (CPU, `backprop`), `lightning.qubit` (CPU), `lightning.gpu` (RTX 5060 Ti).
  - Qiskit Aer: `0.18.4` CPU-only (`AerSimulator(device="GPU")` fails at `.run()`).

---

## 2. Workload-by-Workload Execution Audit

| Workload | Existing Entry Point | Config Interface | Execution Mode | Worker / Queue / Progress / Cancel / Retry | Needs Async Execution? |
|---|---|---|---|---|---|
| **Dataset Generation** | `scripts/generate_{topology,normal,black_swan}.py` → `generate_graph()`, `run_simulation()` | `GeneratorConfig` YAML | Synchronous CLI (~1s at 2,670 nodes; longer at large scale) | None (`MISSING`) | **Yes** (especially large graphs / full pipeline) |
| **Data Preprocessing & Validation** | `scripts/validate_dataset.py`, `modeling/preprocessing.py` | CLI flags / `GraphSAGEConfig` | Synchronous CLI (~1s) | None (`MISSING`) | Optional / **Yes** inside Pipeline DAG |
| **Graph Construction** | `modeling/hetero_graph.py::HeteroGraphSnapshotBuilder` | In-memory during modeling | Synchronous in-process | None (`MISSING`) | **Yes** (if persisted/indexed into Neo4j/PyG artifact) |
| **GNN Training (GraphSAGE/GAT/GCN)** | `scripts/run_graphsage_experiment.py`, `train.py::train_graphsage()` | `GraphSAGEConfig` YAML | Synchronous CLI on **CPU** (~15–60s/seed) | None (`MISSING`: stdout print per epoch only; no cancel/retry/DB progress) | **Yes** (multi-seed runs & live Training Monitor) |
| **Hyperparameter Optimization** | `MISSING` | `MISSING` | `MISSING` | `MISSING` | **Yes** (multi-trial parallel sweeps) |
| **Embedding Generation** | `modeling/graph_embedding_reduction.py::extract_supplier_embeddings()` | Function args (no standalone CLI) | Synchronous in-process on CPU | None (`MISSING`) | **Yes** (publish job from Model Registry) |
| **Quantum Circuit Transpilation** | `modeling/quantum_encoding/transpilation.py::transpile_and_compare()` | Function args | Synchronous (~10–100ms) | None (`MISSING`) | **No** (fast sync API, <1s) |
| **Quantum Simulation (Interactive)** | `MISSING` (only fixed QNodes in `circuit.py` / `circuit_builder.py`) | `MISSING` | `MISSING` | `MISSING` | **No** for small circuits (≤12q sync); **Yes** for large shots/noisy sweeps |
| **QGNN Training** | `scripts/run_qgnn_v4_experiment.py`, `run_quantum_encoding_experiment.py` | `QuantumV4ExperimentConfig` + CLI flags | Synchronous CLI on **CPU** (`default.qubit`+`backprop`, ~5–30s/seed) | None (`MISSING`) | **Yes** |
| **Model Inference (Batch / Single)** | `scripts/evaluate_graphsage.py` (eval only, requires benchmark labels) | `--run-dir` | Synchronous CLI | None (`MISSING`) | **No** for single/cached predictions; **Yes** for full-network batch scoring |
| **Scenario Simulation (SME)** | `simulation/engine.py::run_simulation()` (coupled to synthetic generator, no live-state API) | `GeneratorConfig` | Synchronous CLI | None (`MISSING`) | **Yes** (for multi-period Monte Carlo / counterfactual cascade sims) |

---

## 3. GPU Resource Sharing & Execution Constraints

1. **Classical GNN CPU Bottleneck:** `modeling/train.py` sets `CUBLAS_WORKSPACE_CONFIG=:4096:8` and enforces `torch.use_deterministic_algorithms(True)`, but **never moves model or `HeteroData` tensors to CUDA** (`.to("cuda")`). Moving classical GNN training/inference to RTX 5060 Ti is an easy opt-in improvement for larger graphs, subject to verifying PyG scatter determinism on CUDA.
2. **Quantum Simulation GPU Paradox:** Benchmarks in `docs/cudaq/FINAL_COMPARISON.md` and `src/scm_dataset/modeling/quantum_encoding/execution_matrix.py` prove that at 3–6 qubits, PennyLane CPU (`default.qubit` + `backprop`, `38,681–114,298` circuits/s at batch=256) is **100×–657× faster** than `lightning.gpu` + `adjoint` (`93.5–173.9` circuits/s) and **36×–218× faster** than CUDA-Q GPU (`523.7–1,064.2`/s).
3. **Recommended Worker Architecture:** Use **Redis + Celery (or RQ)** with separate worker queues:
   - `cpu-quantum` queue: PennyLane `default.qubit`+`backprop` QGNN training, Qiskit transpilation/noise simulation, synthetic data generation.
   - `gpu-ml` queue (concurrency=1): Classical PyTorch/PyG GNN training, HPO trials, SHAP/GNNExplainer computation, and optional `lightning.gpu` if qubit counts exceed ~16–20 qubits.
   - This prevents GPU VRAM contention and keeps small-qubit quantum jobs off the GPU where they run slower.
