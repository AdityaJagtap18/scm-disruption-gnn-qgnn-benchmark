# Data & API Mapping — Quantum Engineer Workspace

For each module: required database entities, circuit/config schema,
execution lifecycle, metrics schema, artifact requirements, API
endpoints, required Python/framework-adapter functionality, backend
capability requirements, and the Data Scientist → Quantum Engineer
embedding handoff where relevant. Endpoints are illustrative REST shapes;
circuit execution is assumed to run as an async job with a polling or
streaming status contract, consistent with the rest of the platform's
documentation (see the Data Scientist workspace's `DATA_API_MAPPING.md`
for the same convention applied to training jobs).

## Core entities

| Entity | Key fields |
|---|---|
| **Framework** | `key (pennylane/qiskit/cudaq), name, supports:[capability], lacks:[capability]` — capability lists are explicit per framework; no module assumes identical functionality across frameworks. |
| **Backend** | `key (cpu/gpu/shots/ibm-eagle/ionq-aria), name, type (simulator/hardware), qubitLimit, status (available/unavailable), connectionInfo` |
| **EmbeddingArtifact** | `id, sourceModelId, architecture, datasetVersionId, dim, publishedAt, stage (staging/production/archived)` — **owned by the Data Scientist workspace**; read-only here. |
| **CircuitConfig** | `id, qubits, variationalBlocks, entanglement (linear/ring/all), encoding (angle/amplitude), frameworkKey, backendKey` |
| **CircuitVersion** | `version, qubits, depth, entanglement, encoding, createdAt, note` — a saved snapshot of a `CircuitConfig`, listed in Circuit Designer's Versions tab. |
| **OptimizationRun** | `id, circuitConfigId, optimizationLevel (0-3), routingMethod, targetBasisGates, hardwareAware:bool, depthBefore/After, gatesBefore/After, twoQGatesBefore/After, swapCount, compilationTimeS, unitaryEquivalent:bool` |
| **Execution** | `id, circuitConfigId, backendKey, shots, status (draft\|validated\|queued\|running\|completed\|failed\|cancelled), progress, submittedAt, startedAt, completedAt, result:{prauc,rocauc,execTimeS,memMB}, errorDetail:{stage,shotsCompleted,log[],hint}` |
| **NoiseModel** | `key (none/depolarizing/amplitude/phase/device), oneQubitGateError, twoQubitGateError, readoutError, t1, t2` |
| **MitigationConfig** | `readoutErrorMitigation:bool, zeroNoiseExtrapolation:bool` → applied to a fidelity/measurement-distribution estimate, never silently folded into the noise model itself. |
| **Experiment** | `id, framework, backend, qubits, depth, encoding, entanglement, shots, prauc, rocauc, execTimeS, memMB, status` — the unit compared in Experiment Comparison. |
| **ClassicalBaseline** | `id, prauc, rocauc, execTimeS, memMB` — the Data Scientist's classical model, used only as a comparison point, never to claim quantum superiority. |
| **StatisticalComparison** | `groupA, groupB, nA, nB, meanA, meanB, t, cohensD, holmAdjP, significant` |
| **ResourceEstimate** | `qubits, depth, shots, backendKey, estimatedMemoryBytes, estimatedTimeS, estimatedCostUsd, feasible:bool` — always paired with the closest actual `Experiment` for an estimate-vs-actual comparison, never shown as if it were measured. |

## A. Quantum Overview

- **Entities**: aggregates across `CircuitVersion`, `Experiment`, `Backend`.
- **API**: `GET /api/v1/quantum/overview` → counts + best PR-AUC + GPU gauge + recent experiments + framework/backend distribution.
- **Python**: a scheduled aggregation job (or a live query with caching) — no circuit execution logic here.

## B. Framework & Backend Manager

- **Entities**: `Framework`, `Backend`.
- **Config parameters**: `{selectedFramework, selectedBackend, executionTarget}`.
- **API**: `GET /api/v1/frameworks` (capability catalog — `supports`/`lacks` per framework); `GET /api/v1/backends` (status, qubit limits); `POST /api/v1/backends/{key}/select`; `GET /api/v1/backends/{key}/connection-status` (for hardware backends: queue depth, calibration freshness).
- **Python**: a thin adapter layer per framework (`PennyLaneAdapter`, `QiskitAdapter`, `CudaqAdapter`) exposing a common `compile(circuit) -> executable` / `run(executable, shots) -> counts` interface — but adapters must surface, not hide, the capability differences the UI displays (e.g. a framework lacking a given noise-model type should fail fast with a clear error, not silently substitute a different model).
- **Artifacts**: none; selection only.

## C. Embedding Configuration Studio

- **Entities**: reads `EmbeddingArtifact` from the Data Scientist's registry (shared entity, not owned here).
- **Config schema**: `{embeddingArtifactId, reductionMethod (pca/umap), projectedDim, encodingType (angle/amplitude)}`.
- **API**: `GET /api/v1/embeddings` (proxy/read of the Data Scientist's published artifacts); `GET /api/v1/embeddings/{id}/nodes/{nodeId}` → raw feature vector for the Per-Node Inspector; `POST /api/v1/embeddings/{id}/projection-preview` (body=reduction config) → explained-variance + before/after distribution, so the preview updates without committing to a full circuit build.
- **Python**: `sklearn.decomposition.PCA` or `umap-learn` for the reduction step; the angle/amplitude encoding itself is a normalization + feature→rotation-angle (or feature→amplitude) mapping, which becomes the first layer of the `CircuitConfig` built in module D.
- **Artifacts**: a `ProjectionConfig` object passed into Circuit Designer.

## D. Circuit Designer

- **Entities**: `CircuitConfig`, `CircuitVersion`.
- **Config schema**: `{qubits, variationalBlocks, entanglement, encoding, frameworkKey}`.
- **API**: `POST /api/v1/circuits` → `CircuitConfig` id; `GET /api/v1/circuits/{id}/diagram` (gate list for SVG rendering); `GET /api/v1/circuits/{id}/statevector` (ideal statevector — only meaningful pre-execution, for a simulator target); `GET /api/v1/circuits/{id}/bloch/{qubit}` (single-qubit Bloch vector — computed from the reduced density matrix of that qubit, **not** assumed equal to the full state for multi-qubit circuits); `POST /api/v1/circuits/{id}/versions` (snapshot); `GET /api/v1/circuits/{id}/versions`.
- **Python**: framework-native circuit construction (`pennylane.qnode`, `qiskit.QuantumCircuit`, `cudaq.kernel`) from the `CircuitConfig`; a reduced-density-matrix computation (partial trace over all qubits but one) to produce an honest single-qubit Bloch vector for each qubit of an entangled circuit, plus `QEViz.renderReducedStates`-equivalent marginal-probability computation for the multi-qubit view.
- **Artifacts**: the `CircuitConfig` (and its versions) consumed by modules E and F.

## E. Circuit Optimization Studio

- **Entities**: `OptimizationRun`.
- **Config parameters**: `{optimizationLevel (0-3), routingMethod (sabre/stochastic/lookahead), targetBasisGates, hardwareAware:bool}`.
- **API**: `POST /api/v1/circuits/{id}/optimize` (body=config) → `OptimizationRun` with before/after depth/gates/two-qubit-gates/SWAP-count + `unitaryEquivalent`.
- **Python**: `qiskit.transpile(circuit, optimization_level, coupling_map, basis_gates)` (or the PennyLane/CUDA-Q equivalent transpilation pass) when `hardwareAware` is set, pass the target backend's actual coupling map so SWAP insertion reflects real connectivity, not a generic estimate; equivalence check via `qiskit.quantum_info.Operator` comparison (up to global phase and qubit relabeling from inserted SWAPs).
- **Artifacts**: an optimized `CircuitConfig` variant, referenced by `Execution.circuitConfigId`.

## F. Execution Manager

- **Entities**: `Execution`.
- **Execution lifecycle**: `draft → validated → queued → running → (completed | failed | cancelled)`. `validated` requires a passing compile-for-backend check, a qubit-count-within-limit check, and a shot-count-within-quota check before `queued` is reachable.
- **API**: `POST /api/v1/executions` (draft); `POST /api/v1/executions/{id}/validate`; `POST /api/v1/executions/{id}/submit`; `GET /api/v1/executions?status=`; `GET /api/v1/executions/{id}/logs` (stream); `POST /api/v1/executions/{id}/cancel`; `POST /api/v1/executions/{id}/retry` (clones the config into a new `Execution`, same circuit/backend/shots — mirrors the Data Scientist's `reproduce` endpoint).
- **Python**: a job queue (Celery/Ray/Kubernetes Jobs) submitting compiled circuits to the selected framework adapter's `run()`; for hardware backends, a queue-position poller against the provider's job API; structured log lines per shot-batch for the execution-log console.
- **Artifacts**: measurement counts + timing/memory metrics per `Execution`, consumed by module G.

## G. Quantum Metrics Dashboard

- **Entities**: aggregates `CircuitConfig` (circuit metrics), `Execution` (execution metrics), and a `TrainingRun` concept for research metrics (loss/gradient-norm per epoch, convergence epoch) — if the quantum encoder is trained end-to-end with a classical head, this is a variational training loop's own log, analogous to the Data Scientist's `SeedRun.trainingCurve`.
- **API**: `GET /api/v1/circuits/{id}/metrics` (depth/gates/two-qubit/SWAP); `GET /api/v1/executions/{id}/metrics` (timing/GPU/memory, simulator vs. hardware fields differ); `GET /api/v1/training-runs/{id}/curve` (loss/gradient per epoch) + `GET /api/v1/training-runs?compareBy=framework` (framework-vs-framework convergence).
- **Python**: standard training-loop instrumentation (log loss and `||∇θ||` per epoch) plus the same per-epoch logging convention used by the Data Scientist's Training Monitor, so convergence-epoch comparisons across frameworks are apples-to-apples.
- **Important distinction the UI preserves**: circuit-structure metrics (depth, gate count) are static properties of the compiled circuit; research metrics (loss, gradient norm) are measured outcomes of a completed training run. The two must never be merged into one "model quality" number.

## H. Noise & Error Analysis

- **Entities**: `NoiseModel`, `MitigationConfig`.
- **Config parameters**: `{noiseModelKey, mitigation: {readoutErrorMitigation, zeroNoiseExtrapolation}}`.
- **API**: `GET /api/v1/noise-models` (presets, including a live `device` model pulled from a hardware backend's current calibration); `POST /api/v1/circuits/{id}/fidelity-estimate` (body=noiseModelKey) → fidelity-vs-depth curve; `POST /api/v1/circuits/{id}/simulate-noisy` (body=noiseModelKey, shots) → noisy measurement counts; `POST /api/v1/circuits/{id}/mitigate` (body=mitigationConfig) → mitigated measurement counts + fidelity delta; `GET /api/v1/circuits/{id}/sensitivity` → per-gate-type error contribution breakdown.
- **Python**: `qiskit_aer.noise.NoiseModel` (depolarizing/amplitude-damping/phase-damping channels, or a device-calibration-derived model via `qiskit_ibm_provider` backend properties); mitigation via `qiskit-experiments` (readout mitigation) or a Richardson/linear zero-noise-extrapolation routine (re-run the circuit at scaled noise levels, extrapolate to zero).
- **Framework caveat**: not every framework/backend combination supports every noise-model type or mitigation method — the adapter layer (module B) must report this capability explicitly rather than silently approximating.

## I. Experiment Comparison Studio

- **Entities**: `Experiment`, `ClassicalBaseline`, `StatisticalComparison`.
- **API**: `GET /api/v1/experiments?status=completed` (table + chart source); `GET /api/v1/experiments/{id}/measurement-distribution`; `GET /api/v1/classical-baseline` (the Data Scientist's registered classical model's metrics, read-only here); `POST /api/v1/experiments/compare` (body=groupByField, e.g. `framework`) → pairwise `StatisticalComparison` records with Holm-adjusted p-values.
- **Python**: the same Welch's-t-test + Holm-Bonferroni-correction routine as the Data Scientist's Statistical Analysis module (ideally a single shared stats utility, not two reimplementations) — `scipy.stats.ttest_ind(equal_var=False)` plus `statsmodels.stats.multitest.multipletests(method="holm")` for a production implementation.
- **Important distinction the UI preserves**: the quantum-vs-classical comparison is framed as "does the quantum encoder match the classical baseline it augments," never as a claim of quantum advantage — a real backend's API/UI layer should keep that framing rather than defaulting to a leaderboard-style "winner" presentation.

## J. Resource Estimator

- **Entities**: `ResourceEstimate`, paired with the nearest matching `Experiment` (by qubits + depth) for the estimate-vs-actual table.
- **Config parameters**: `{qubits, depth, shots, backendKey}`.
- **API**: `POST /api/v1/resource-estimate` (body=config) → `{estimatedMemoryBytes, estimatedTimeS, estimatedCostUsd, feasible, backendCompatibility:[{backendKey,qubitLimit,status}]}`; `GET /api/v1/experiments/closest?qubits=&depth=` → the comparison row for "actual (closest run)".
- **Python**: closed-form state-vector memory (`2^qubits * 16 bytes` for complex128) and a calibrated (not purely formulaic, in production) runtime/cost model fit to historical `Execution` records per backend — the prototype's pure 2ⁿ-scaling estimate is explicitly a placeholder for that calibrated model.
- **Artifacts**: none produced; read-only planning tool.

## Data Scientist → Quantum Engineer handoff (cross-persona contract)

- **Produced by Data Scientist**: `EmbeddingArtifact {id, sourceModelId, architecture, datasetVersionId, dim, publishedAt, stage}`, created via `POST /api/v1/models/{id}/publish-embeddings` in the Data Scientist's own API surface.
- **Consumed by Quantum Engineer**: module C's `GET /api/v1/embeddings` lists artifacts with `stage=production` (or `staging`, surfaced distinctly) available for encoding; module C's node-level endpoint reads the actual stored embedding vector for a given node, which module D's encoding layer then maps to rotation angles or amplitudes.
- **Versioning contract**: an `EmbeddingArtifact`'s `datasetVersionId` must match the dataset version a `CircuitConfig`'s downstream experiment is evaluated against, so PR-AUC/ROC-AUC comparisons in module I are apples-to-apples with the Data Scientist's own evaluation of the same model.
