# 09 — Hybrid QGNN Integration Audit

**Modules Audited:** `src/scm_dataset/modeling/{qgnn,qgnn_v2,qgnn_v2_reupload,qgnn_v3,graph_embedding_reduction}.py`, `src/scm_dataset/modeling/quantum/{circuit,heads,model,train}.py`, `src/scm_dataset/modeling/quantum_encoding/{encodings,circuit_builder,heads}.py`, `scripts/run_qgnn_v4_experiment.py`, `scripts/run_quantum_encoding_experiment.py`.

---

## 1. Hybrid QGNN Pipeline Diagram (Current v4 / Quantum Encoding Architecture)

```mermaid
flowchart LR
    subgraph Stage1["Stage 1: Frozen Classical GNN (Offline Prerequisite)"]
        Bench["BenchmarkData\n(data/benchmark/<id>)"] --> Prep["FeaturePreprocessor\n(loaded from run_dir)"]
        Prep --> Enc["Frozen Encoder\n(GraphSAGE / GAT / GCN)\nrequires_grad=False"]
        Enc --> Emb["extract_supplier_embeddings()\n128-D per (supplier, week) [IN RAM]"]
    end

    subgraph Stage2["Stage 2: Trainable Hybrid Quantum Head (PennyLane TorchLayer)"]
        Emb --> Red["Projection Layer\nLinear(128, 6) [+ optional LayerNorm/GELU]"]
        Red --> Map["Feature Mapping\nAngle: pi*tanh(x) -> 6q\nAmplitude: L2 norm -> 3q\nBasis: (x>0) -> 6q"]
        Map --> Q["Variational Circuit (PennyLane default.qubit)\nAngle/Amp/Basis + StronglyEntanglingLayers (2L)\nPauliZ expval -> [batch, n_qubits]"]
        Q --> Post["Post-Quantum Head\n[Optional LayerNorm] -> Linear(n_qubits, 1)"]
    end

    subgraph Stage3["Stage 3: Loss, Autograd & Eval"]
        Post --> Logit["Raw Risk Logit [batch]"]
        Logit --> Loss["BCEWithLogitsLoss (pos_weight)\nPyTorch Autograd + PennyLane backprop"]
        Logit --> Eval["evaluate_v2()\nVal threshold + PR-AUC + Calibration + Risk Ranking"]
    end
```

---

## 2. End-to-End Boundary & Lifecycle Analysis

| Pipeline Aspect | Current Implementation | Status |
|---|---|---|
| **Can Hybrid QGNN run end-to-end via CLI?** | **Yes** — provided a classical GNN checkpoint already exists in `experiments/classical_gnn/`. `run_qgnn_v4_experiment.py` and `run_quantum_encoding_experiment.py` execute extraction → head training → evaluation → artifact saving end-to-end. | `IMPLEMENTED_AND_WORKING` (CLI only) |
| **Joint End-to-End GNN + Quantum Training?** | **No (by design).** Classical GNN encoder is **frozen** (`requires_grad=False`). Earlier `qgnn.py` (v1) bypassed GNN message passing entirely on reduced raw supplier features; v2/v4/quantum_encoding intentionally freeze the 128-D GNN encoder to isolate head expressiveness under matched parameter budgets (~796–817 params). | Architectural design choice (`IMPLEMENTED_AND_WORKING` as two-stage frozen hybrid) |
| **Gradient Flow** | Exact analytic backpropagation (`diff_method="backprop"`) flows through `Linear(n_qubits, 1)` ← `LayerNorm` ← `TorchLayer` (PennyLane) ← `pi * tanh` (or `l2_normalize`) ← `Linear(128, 6)`. *(Exception: `basis` encoding uses hard `(x > 0)` threshold, blocking gradient to `Linear(128, 6)`.)* | `IMPLEMENTED_AND_WORKING` |
| **Data Formats & Serialization** | In-memory `pandas.DataFrame` `(supplier_id, time)` converted to dense `torch.Tensor` (`[N, 128]`) via `qgnn_v2._flatten()`. Head weights saved as `model.pt` (`state_dict`). **Note:** loading a saved quantum head `model.pt` requires knowing the exact CLI flags (`--head-variant`, `--encoding`, `--ansatz`, `--n-qubits`, `--n-layers`) because `config.yaml` saved by `save_config()` only serializes `GraphSAGEConfig`, dropping `quantum_v4` / `quantum_encoding` fields! | `REQUIRES_REFACTORING` |
| **Inference Requirements** | To serve a QGNN prediction on live supply-chain data, the runtime must load **two** models + **one** preprocessor: (1) `FeaturePreprocessor`, (2) frozen GNN checkpoint (`model.pt`), and (3) quantum head checkpoint (`model.pt`) + exact quantum head config. No unified inference bundle exists. | `MISSING` |
| **Execution Bottlenecks** | 1. Re-extracting 128-D GNN embeddings across all 89 weeks on every quantum run (~10–20s wasted per run).<br>2. Selecting `lightning.gpu` or `cudaq` causes 100×–6,050× slowdown at 3–6 qubits due to lack of native batch broadcasting.<br>3. `default.qubit`+`backprop` runs fast (~5–30s for 100 epochs at batch 2048), but scaling beyond ~16–20 qubits will hit exponential $2^n$ memory/compute limits. | `IMPLEMENTED_AND_WORKING` (within 3–8 qubit CPU regime) |

---

## 3. Multi-Generation Consolidation Note

The repo contains **4 overlapping QGNN generations**:
- `modeling/qgnn.py` (v1: reduced raw supplier features, linear CNOT)
- `modeling/qgnn_v2.py` & `qgnn_v2_reupload.py` (v2: frozen GNN + PCA + `ClassicalHybridHead` + shared `train_v2_head` / `evaluate_v2` / `V2PreparedData`)
- `modeling/qgnn_v3.py` (v3: ring/all-to-all entanglement + trainable input scaling)
- `modeling/quantum/` (v4: raw 128-D embedding, `TorchLayer`, 4 ansätze, LayerNorm/Scale/Init variants, diagnostic grad-norm trainer)
- `modeling/quantum_encoding/` (v4 extension: Angle / Amplitude / Basis + Qiskit costing/transpilation)

For the production application, `modeling/quantum/` + `modeling/quantum_encoding/` + `qgnn_v2.{train_v2_head,evaluate_v2}` should be exposed through a unified Quantum Head service, with full config serialization fixed so `config.yaml` (or `quantum_config.json`) captures all quantum hyperparameters needed to reload any saved `model.pt`.
