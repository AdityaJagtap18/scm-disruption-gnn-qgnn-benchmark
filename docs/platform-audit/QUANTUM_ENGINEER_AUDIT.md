# Quantum Engineer Persona Audit

## Library verification (run directly in this audit, not assumed)

| Library | Installed in this environment? |
|---|---|
| PennyLane | **Yes** (`pennylane 0.45.1`) |
| Qiskit | **Yes** (`qiskit 2.6.2`) |
| CUDA-Q | **No** (`ModuleNotFoundError`) |
| qBraid | **No** (`ModuleNotFoundError`) |

This confirms, by direct check rather than by trusting `docs/cudaq/`'s own
framing, that **CUDA-Q and qBraid are evaluation/feasibility documents
only** (`docs/cudaq/*.md`, `docs/qbraid/*.md` — 11 and 6 files
respectively) with **no installed, runnable integration** in this
repository. PennyLane is the only library this project's research code
actually trains a model with (per `pyproject.toml`'s own comment);
Qiskit's optional dependency group is explicitly scoped to "circuit
costing/transpilation metrics only," confirmed by the `modeling/quantum_encoding/`
module existing separately from `modeling/quantum/` (the trainable path).

## Workflow audit

| Workflow | UI | Backend/Python | Status | Evidence |
|---|---|---|---|---|
| Quantum framework selection | Mock (`framework-backend-manager.html`) | No platform adapter selects a framework; the research code hardcodes PennyLane for the trainable path | **NOT_STARTED** (platform) | — |
| Quantum backend selection | Mock | No platform adapter | **NOT_STARTED** | — |
| Embedding ingestion | Mock (`embedding-studio.html`) | `graph_embedding_reduction.py`'s `extract_supplier_embeddings` is the real mechanism this would need; no platform adapter wraps it (same gap noted in `DATA_SCIENTIST_AUDIT.md` for publishing) | **NOT_STARTED** (platform); real code exists research-side | `graph_embedding_reduction.py` |
| Embedding dimensionality reduction | Mock | `modeling/reduction.py` (`PCASupplierReducer`, `fit_supplier_reducer`) is real, tested research code | **NOT_STARTED** (platform) | `modeling/reduction.py` |
| Quantum encoding (angle/amplitude) | Mock | `modeling/quantum_encoding/encodings.py` is real (Qiskit-based, costing-only path per the library verification above) | **NOT_STARTED** (platform) | `quantum_encoding/encodings.py` |
| Circuit design and visualization | Mock, visually rich (`circuit-designer.html`, Three.js Bloch sphere, SVG circuit diagram) | `modeling/quantum/circuit.py`, `modeling/quantum_encoding/circuit_builder.py` are real circuit-construction code (not visualization — no backend produces data for the UI's visualizations) | **NOT_STARTED** (integration) | — |
| Qubit configuration / circuit depth / entanglement | Mock | Real research code supports configuring these (`qgnn.py`/`qgnn_v2.py`/`qgnn_v3.py`/`qgnn_v2_reupload.py` — successive iterations varying exactly these knobs), never exposed via any adapter | **NOT_STARTED** (platform) | `modeling/qgnn*.py` |
| Parameter optimization | Mock | `modeling/quantum/train.py` is real training code for the quantum model, unwrapped | **NOT_STARTED** (platform) | `modeling/quantum/train.py` |
| Quantum execution | Mock | `run_quantum_experiment_task` in `python-runtime/app/workers/tasks.py` **deliberately raises `NotImplementedError`** — explicitly not stubbed-to-succeed | **NOT_STARTED**, honestly marked as such in code | `tasks.py` |
| Execution logs | Mock (`execution-manager.html` — note: this is the Quantum Engineer's own execution manager page, distinct from the platform's generic `jobs` SSE mechanism) | No real log stream exists for quantum jobs | **NOT_STARTED** | — |
| Circuit metrics (depth, gate count, transpilation) | Mock (`circuit-optimization.html`, `metrics-dashboard.html`) | `modeling/quantum_encoding/{costing,transpilation}.py` are real, Qiskit-based, and genuinely compute these metrics for a given circuit — this is the most "ready to wrap" quantum capability in the repository | **NOT_STARTED** (platform); real, working research code | `quantum_encoding/costing.py`, `transpilation.py` |
| Quantum/classical comparison | Mock (`experiment-comparison.html`) | `docs/results/QGNN_V4_CLASSICAL_BASELINE.md` documents real research comparisons; no platform mechanism exists to reproduce or serve them | **NOT_STARTED** (platform); documented research results exist | — |
| Quantum noise simulation | Mock (`noise-analysis.html`) | No noise-model code found wrapping a platform-callable interface; research-side noise modeling (if any) was not located in a dedicated, reusable module during this audit | **NOT_STARTED / UNKNOWN_OR_NOT_VERIFIABLE** | Needs a deeper, dedicated pass through `qgnn_research_validation/` if this becomes a priority |
| Error mitigation | Mock | Not located in research code during this audit | **UNKNOWN_OR_NOT_VERIFIABLE** | — |
| Experiment reproducibility | Mock | The research code has strong reproducibility conventions generally (seeded RNGs throughout the project) but no quantum-specific experiment-reproduction adapter exists at the platform level | **NOT_STARTED** (platform) | — |

## Summary

This persona's UI is the most functionally rich of the four (verified and
bug-fixed this session), and its research-code foundation genuinely
exists and is real (PennyLane-trained QGNN, Qiskit-based circuit
costing) — but it has **zero platform integration of any kind**, the
largest gap of the four personas relative to what its UI implies. The
quantum execution task is honestly stubbed rather than faked, which is
the correct state for `NOT_STARTED` work, but it means this persona
cannot currently do anything beyond what its standalone HTML demo shows.
