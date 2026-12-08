# Quantum Engineer Workspace — README

A static HTML/CSS/JS UI/UX prototype of the Quantum Engineer workspace for
the Quantum Supply Chain Intelligence platform — a professional
engineering and research workspace for designing, optimizing, executing
and analyzing variational quantum circuits that encode the Data
Scientist's published GraphSAGE/GAT node embeddings for the
SupplierRisk-QGNN model. **This is not a quantum learning platform or
educational academy** — there is no tutorial section, no forced lesson
sequence, no "Quantum Academy." Explanations are embedded contextually
(an Operational View / Technical Details toggle on relevant pages), not
separated into a course. **No backend and no real quantum
framework/hardware is implemented.** Every circuit diagram, Bloch-sphere
state, measurement distribution, noise estimate and benchmark number is
illustrative mock data generated deterministically in-browser (seeded
PRNGs), clearly labeled as measured, estimated, or illustrative throughout.

## Workspace structure

| # | Module | File | Purpose |
|---|---|---|---|
| A | Quantum Overview | `index.html` | Cross-module status: registered circuits, active jobs, best PR-AUC, failed executions, GPU utilization, recent experiments, framework/backend distribution. |
| B | Framework & Backend Manager | `framework-backend-manager.html` | Select a quantum SDK (PennyLane / Qiskit / CUDA-Q) and a backend (CPU / GPU / shot-based simulator / IBM Eagle / IonQ Aria hardware); each framework/backend card states explicitly what it does and does not support — capability is never assumed identical across them. |
| C | Embedding Configuration Studio | `embedding-studio.html` | Select a published Data Scientist embedding artifact, configure dimensionality reduction (PCA/UMAP) and angle/amplitude encoding, and inspect per-node raw-vs-projected features and the resulting encoding circuit. |
| D | Circuit Designer | `circuit-designer.html` | Build a variational circuit interactively (qubits, entanglement topology, encoding, variational blocks), inspect it via circuit diagram, Bloch sphere, state vector and measurement tabs, view embedded explainability, inspect generated framework code, and manage saved circuit versions. |
| E | Circuit Optimization Studio | `circuit-optimization.html` | Transpile the circuit (optimization level, routing method, target basis gates); compare before/after depth, gate count, two-qubit-gate count and SWAP-gate count; toggle hardware-aware routing; confirm unitary equivalence of the optimized circuit. |
| F | Execution Manager | `execution-manager.html` | Submit, validate, queue, monitor, cancel and retry circuit executions through their full lifecycle (Draft → Validated → Queued → Running → Completed / Failed / Cancelled); inspect execution logs and failure detail for failed jobs. |
| G | Quantum Metrics Dashboard | `metrics-dashboard.html` | Circuit metrics (depth, gate count, SWAP count), execution metrics (timing, GPU utilization, memory — simulator vs. hardware), and research metrics (training loss convergence, gradient norm, framework-vs-framework convergence epoch) — kept in clearly separate, labeled sections since they measure different things. |
| H | Noise & Error Analysis | `noise-analysis.html` | Select a noise model (depolarizing / amplitude damping / phase damping / device calibration), inspect estimated fidelity vs. depth, compare ideal vs. noisy measurement distributions, apply error mitigation (readout-error mitigation, zero-noise extrapolation) and inspect per-gate-type circuit sensitivity to noise. |
| I | Experiment Comparison Studio | `experiment-comparison.html` | Compare completed experiments across framework, backend, encoding and entanglement choices (PR-AUC, ROC-AUC, execution time, memory, measurement distribution); a dedicated quantum-vs-classical benchmark against the Data Scientist's classical baseline (explicitly not framed as a superiority claim); multi-seed statistical comparison (Welch's t-test, Cohen's d, Holm-Bonferroni correction) across framework groups. |
| J | Resource Estimator | `resource-estimator.html` | Estimate state-vector memory, runtime, cost and feasibility for a target qubit/depth/shots/backend configuration before running it; per-backend qubit-limit compatibility; an estimate-vs-actual comparison against the closest completed run, so a scaling-law estimate is never confused with a measured result. |

Shared assets (`../assets/`):
- `js/qe-data.js` — the single source of mock data every QE screen reads
  from: 3 frameworks with explicit `supports`/`lacks` capability lists, 5
  backends (CPU/GPU/shot-based/IBM Eagle/IonQ Aria), 3 published embedding
  artifacts (referencing the exact same model IDs as the Data Scientist's
  model registry), 4 circuit versions, 4 noise-model presets, 6 completed
  experiments (framework/backend/qubits/depth/encoding/entanglement/
  shots/PR-AUC/ROC-AUC/exec time/memory), and the classical baseline used
  in the quantum-vs-classical comparison.
- `js/qe-viz.js` — `initTimeline` (the execution-timeline chart) and
  `renderReducedStates` (honest per-qubit marginal-probability bars for a
  multi-qubit entangled state — see "Bloch sphere honesty" below).
- Reused from elsewhere in the prototype: `charts.js` (`QSCCharts`, the
  Chart.js wrapper), `quantum-visualization.js` (`QSCQuantum`, the Three.js
  Bloch sphere and SVG circuit renderer), `ds-viz.js`
  (`DSViz.welchTTest`/`holmCorrection`, reused for Experiment Comparison's
  statistical-significance table — the same methodology as the Data
  Scientist workspace's Statistical Analysis module, for consistency).

## Bloch-sphere honesty

A single Bloch sphere represents exactly one qubit's pure state. For a
multi-qubit circuit — which is every circuit in this prototype once
entanglement is applied — a single Bloch sphere **cannot** represent the
full system state, and this prototype does not claim otherwise. Where a
multi-qubit state needs visualizing, the workspace instead offers:
measurement probability distributions (actual joint outcomes), per-qubit
reduced-state marginal probability bars (`QEViz.renderReducedStates` — an
honest "P(qubit i = 1)" summary, not a false per-qubit pure-state claim),
and the full state vector / amplitude table on Circuit Designer's
Measurement tab. The Bloch sphere itself is shown for single-qubit
rotation/encoding inspection, where it is accurate.

## Primary workflows

### 1. Consume Embeddings → Configure Encoding → Design Circuit → Optimize → Execute → Analyze

1. **Framework & Backend Manager** — pick a framework and backend;
   capability differences (e.g. CUDA-Q's lack of certain noise-model
   types, or a hardware backend's queueing) are visible before you design
   anything.
2. **Embedding Configuration Studio** — select a published embedding
   artifact from the Data Scientist, configure dimensionality reduction
   and encoding, inspect a specific node's raw-vs-projected features.
3. **Circuit Designer** — build the variational circuit; use the Versions
   tab to save/reload configurations as the design evolves.
4. **Circuit Optimization Studio** — transpile for the selected backend;
   with hardware-aware routing on, confirm the SWAP-gate cost this adds
   and that the optimized circuit is still unitarily equivalent.
5. **Execution Manager** — submit the circuit as a new execution: Draft →
   Validate → Queue → Running → Completed/Failed; retry failed jobs,
   inspect their error detail.
6. **Quantum Metrics Dashboard** and **Noise & Error Analysis** — review
   circuit/execution/research metrics for the completed run, and how much
   device noise (with or without mitigation) would degrade it on
   hardware.
7. **Experiment Comparison Studio** — compare this run against other
   framework/backend/encoding choices, check the quantum-vs-classical
   benchmark, and read the statistical-significance table with its
   small-sample caveat.
8. **Resource Estimator** — before committing to a larger qubit count or
   a hardware backend, check memory/runtime/cost/feasibility and backend
   compatibility ahead of time.

### 2. Data Scientist → Quantum Engineer embedding handoff

This is the explicit cross-persona workflow the prototype demonstrates:

1. In the **Data Scientist** workspace, a production `RegisteredModel`'s
   drawer offers **Publish embeddings to Quantum Engineer**.
2. Once published, an `EmbeddingArtifact` record exists (model ID,
   dataset version, dimensionality, publish date, stage) — reused in this
   workspace's `qe-data.js` as `embeddingArtifacts`, referencing the same
   model IDs (`sage-3l-h128-v12`, `gat-4h-2l-v7`, `sage-2l-h64-v5`) as the
   Data Scientist's registry.
3. **Embedding Configuration Studio** is where the Quantum Engineer picks
   up that artifact: selecting it updates the pipeline's input dimension,
   and the Per-Node Inspector tab shows that node's actual published
   feature vector being projected and angle-encoded.
4. The Data Scientist's Model Registry links directly to this workspace's
   Embedding Configuration Studio ("View in Quantum Engineer") as the
   visible, clickable handoff point.

## What this prototype does not do

- No real quantum SDK or hardware — PennyLane/Qiskit/CUDA-Q execution,
  IBM/IonQ hardware queues, and all fidelity/noise/resource numbers are
  seeded mock data or illustrative scaling-law formulas, not real
  simulator or hardware output.
- No real transpiler — Circuit Optimization's depth/gate-count/SWAP-count
  changes are formula-driven approximations of what a real transpiler
  (e.g. Qiskit's `transpile`) would do, not an actual compilation pass.
- No real statistics library — Welch's t-test uses a normal approximation
  to the t-distribution, the same approach (and the same caveat about
  needing more samples per group) as the Data Scientist workspace's
  Statistical Analysis module.
- No real cost model — Resource Estimator's runtime/cost/memory figures
  are illustrative 2ⁿ-scaling-law estimates, explicitly labeled as such
  and distinguished from "actual (closest completed run)" measured
  values wherever a comparison is shown.

See `DATA_API_MAPPING.md` in this folder for what a real backend would
need to provide per module.
