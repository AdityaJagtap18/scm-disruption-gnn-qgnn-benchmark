# 08 — Quantum Framework & Runtime Audit

**Modules Audited:** `src/scm_dataset/modeling/quantum/`, `src/scm_dataset/modeling/quantum_encoding/`, `src/scm_dataset/modeling/qgnn*.py`, `experiments/cudaq*`, `experiments/qbraid/`, `docs/cudaq/`, `docs/qbraid/`.

---

## 1. Framework Integration Matrix

| Dimension | PennyLane (`0.45.1`) | Qiskit (`2.6.2` + `qiskit-aer 0.18.4`) | CUDA-Q (`0.17.0` — external) |
|---|---|---|---|
| **Installed in `.venv`?** | **Yes** (`pennylane 0.45.1`, `pennylane-lightning 0.45.0`, `pennylane-lightning-gpu 0.45.0`) | **Yes** (`qiskit 2.6.2`, CPU-only `qiskit-aer 0.18.4`) | **No** (installed in separate isolated venv; `cudaq` not in `.venv`) |
| **Execution Entry Points** | `modeling/quantum/circuit.py`, `modeling/quantum_encoding/circuit_builder.py`, `modeling/qgnn*.py` | `modeling/quantum_encoding/transpilation.py` (costing/transpilation only; never trains models) | Standalone scripts in `experiments/cudaq/*.py` and `experiments/cudaq_predictive/*.py` |
| **Circuit Compatibility** | `AngleEmbedding(RY)`, `AmplitudeEmbedding`, custom `RX(pi*bit)` basis, `StronglyEntanglingLayers`, `BasicEntanglerLayers`, custom `hardware_efficient_ring`, `reduced_entanglement`, `PauliZ` expval | `QuantumCircuit` with `ry`, `StatePreparation`, `rx`, `u`, `cx`, `measure_all()`, `transpile()` (`rz, sx, x, cx` + linear `CouplingMap`) | `@cudaq.kernel` (`ry`, `x.ctrl`, `StatePreparation` via amplitude vector with bit-reversal endianness fix) |
| **Simulator Availability** | `default.qubit` (CPU), `lightning.qubit` (CPU), `lightning.gpu` (RTX 5060 Ti verified working) | `AerSimulator` CPU (`device='GPU'` **fails** at `.run()` — `qiskit-aer-gpu` not installed) | `qpp-cpu`, `nvidia` GPU (verified on RTX 5060 Ti Blackwell in Phase 2) |
| **GPU Support** | `lightning.gpu` works (`execution_matrix.py`), but **100×–657× slower** than `default.qubit`+`backprop` at 3–6 qubits | CPU-only in `.venv` | `nvidia` target works (`1,064/s` angle, `524/s` amplitude at batch 256), still **36×–218× slower** than PennyLane CPU |
| **Differentiability & Gradients** | Native PyTorch `qml.qnn.TorchLayer` + `diff_method="backprop"` (vectorized batched autograd) or `"adjoint"` (unbatched) | None used in `scm_dataset` (parameter-shift only used in isolated `experiments/qbraid/`) | `cudaq.gradients.ParameterShift` (2 evals/param, serial, **no PyTorch autograd integration**) |
| **Integration Maturity** | `IMPLEMENTED_AND_WORKING` (sole production training & simulation framework) | `IMPLEMENTED_AND_WORKING` (transpilation/costing only; no noisy Aer sim or interactive runner in `src/`) | `IMPLEMENTED_NOT_INTEGRATED` (formally **rejected** for training in `docs/cudaq/FINAL_COMPARISON.md`) |

> **Note on qBraid:** Evaluated in `experiments/qbraid/` and `docs/qbraid/FINAL_QBRAID_EVALUATION.md` (`qir-sv` CPU, `gpu-sv` remote GH200). Formally **rejected** (`~27–38 days` extrapolated for one batch-2048 optimizer step vs. `26.4 s` for a full PennyLane run). `qbraid` is not installed in `.venv`.

---

## 2. Embedding-to-Quantum Pipeline & Circuit Configurations

Exact transformation implemented across `modeling/quantum/heads.py` and `modeling/quantum_encoding/{encodings,circuit_builder,heads}.py`:

1. **Input:** Frozen GNN supplier embedding `h` of shape `[batch, 128]` (`hidden_dim=128`).
2. **Projection:**
   - Default (`HybridQuantumHead`, `QuantumEncodingHead`): Trainable `nn.Linear(128, 6)` (`in_dim -> n_qubits` or `N_REDUCED_FEATURES=6`).
   - Optional v4 variants (`HybridQuantumHeadLayerNorm`): Optional `LayerNorm(128)` (`pre_projection_norm=True`), optional nonlinear MLP `Linear(128, 32) -> GELU -> Linear(32, 6)`.
3. **Feature Mapping & Encoding:**
   - **Angle encoding (6 qubits):** `angles = encoding_scale * tanh(reduce(h))` (default `pi * tanh(...)` in `[-pi, pi]`, or `clip` mode `clamp(reduce(h), -1, 1) * scale`), fed to `qml.AngleEmbedding(..., rotation="Y")`. Optional `data_reuploading=True` repeats `AngleEmbedding` before every variational layer.
   - **Amplitude encoding (3 qubits native, or configurable in `controlled_qubit_budget.py`):** `l2_normalize_for_amplitude_encoding(reduce(h))` computed in `float64` with `ZERO_VECTOR_EPSILON=1e-12` uniform fallback `[1/sqrt(n), ...]`, zero-padded to $2^3=8$ slots via `qml.AmplitudeEmbedding(..., pad_with=0.0, normalize=False)`.
   - **Basis encoding (6 qubits):** Hard sign threshold `bits = (reduce(h) > 0).to(int64)` implemented via `RX(pi * bit)` per wire for native batch broadcasting. *(Note: hard threshold zeroes gradients to `self.reduce`, leaving projection weights frozen at random init.)*
4. **Variational Ansatz (`n_layers=2` default):**
   - `strongly_entangling` (`qml.StronglyEntanglingLayers`, 3 params/qubit/layer = 36 params at 6q/2L)
   - `basic_entangler` (`qml.BasicEntanglerLayers`, RX + ring CNOT)
   - `hardware_efficient_ring` (`RY + RZ` + ring CNOT, `quantum/circuit.py` only)
   - `reduced_entanglement` (`RY` + linear CNOT chain, `quantum/circuit.py` only)
   - *Gap:* No literal `"all-to-all"` option exists in `quantum/` or `quantum_encoding/` (only in legacy `qgnn_v3.py`).
5. **Initialization strategies (`quantum/circuit.py`):** `default` (Uniform $[0, 2\pi]$), `small_gaussian` ($\sigma=0.01$), `identity_like` (zeros on rotations; fixed CNOTs still execute), `gaussian` (configurable $\sigma$).
6. **Measurement & Classical Readout:** Exact analytic expectation `[qml.expval(qml.PauliZ(i)) for i in range(n_qubits)]` → optional `LayerNorm(n_qubits)` or scalar `alpha`/`beta` → `Linear(n_qubits, 1)` → raw logit.

---

## 3. Quantum Execution, Metrics & Explainability Data Gaps

| Capability | Status | Evidence & Gap |
|---|---|---|
| Analytic statevector training & inference | `IMPLEMENTED_AND_WORKING` | PennyLane `default.qubit` + `diff_method="backprop"`. |
| Shot-based simulation (`shots > 0`) | `MISSING` | `circuit.py` and `circuit_builder.py` construct `qml.device(device_name, wires=n_qubits)` with **no `shots` parameter**. `backprop` does not support finite shots (requires `parameter-shift`). |
| Noise models & error mitigation (depolarizing, amplitude damping, ZNE, readout mitigation) | `MISSING` | Zero noise-model or mitigation code exists in `src/scm_dataset/` (`qiskit_aer.noise` is never imported; UI `noise-analysis.html` is 100% mock). |
| Real QPU execution (IBM Eagle, IonQ Aria) | `MISSING` | Neither `qiskit-ibm-runtime` nor `pennylane-ionq` is installed or implemented. |
| Circuit costing & Qiskit transpilation metrics | `IMPLEMENTED_AND_WORKING` | `quantum_encoding/costing.py` (`qml.specs` gate counts, depth, theoretical statevector memory `2^n * 16 B`) & `transpilation.py` (opt levels 0–3, linear `CouplingMap`, basis `["rz","sx","x","cx"]`, SWAP count). |
| Single-qubit Bloch vectors (partial trace) & joint measurement histograms | `MISSING` | QNodes return `[qml.expval(qml.PauliZ(i))]` only, never `qml.state()`, `qml.probs()`, or `qml.density_matrix(wires=[q])` needed for `circuit-designer.html`'s Bloch sphere, state vector table, reduced-state marginals, and shot histogram. |
| Interactive circuit-builder API (custom gate sequence H/X/Y/Z/RX/RY/RZ/CNOT/CZ) | `MISSING` | Existing modules construct fixed templates (`AngleEmbedding` + ansatz), not arbitrary gate-by-gate user-built circuits from `circuit-designer.html`. |
