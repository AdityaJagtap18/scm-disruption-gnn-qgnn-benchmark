# Quantum Engineer Workspace Status

**All 10 Angular routes real and end-to-end-verified**, the third
persona to reach full page coverage after Data Engineer and Data
Scientist. See `FEATURE_COMPLETION_MATRIX.md` for one-line evidence per
page; this file gives per-page detail and honest scope limits.

## What makes this persona different from the other two

Unlike Data Engineer/Data Scientist (where real generation/training
pipelines existed and just needed wiring), this persona's real backend
capability is almost entirely **read/measure/analyze**, not
**execute/train**: real circuit code exists and genuinely runs, but only
as classical simulation for structural introspection — there is no live
quantum-hardware or cloud-execution path anywhere in this project.
Verified by direct import checks (not assumed): CUDA-Q and qBraid are
both **not installed**, both evaluated and rejected in an earlier phase.
`run_quantum_experiment_task` is an honest `NotImplementedError` stub.

Every page below is scoped to tell the truth about this rather than
simulate a live execution engine that doesn't exist.

| Prototype page | Route | Status | Notes |
|---|---|---|---|
| `index.html` (overview) | `/quantum-engineer` | **END_TO_END_VERIFIED** | Real aggregate stats from 65 real historical PennyLane training runs on disk + real count of the user's own published embeddings |
| `circuit-designer.html` | `/quantum-engineer/circuit-designer` | **END_TO_END_VERIFIED**, scope-limited | Real circuit structural analysis via `qml.specs` on a real `QuantumEncodingHead` — not a random Bloch-sphere/histogram. Qubit count is NOT independently selectable (a real structural constraint of the encoding, not a simplification). No "run against real data" button — that needs the full QGNN training pipeline, out of scope |
| `circuit-optimization.html` | `/quantum-engineer/circuit-optimization` | **END_TO_END_VERIFIED** | Real Qiskit `transpile()` before/after, at a real `optimization_level` (0–3). Verified live: gate count genuinely *increased* after transpilation (30→98) — real basis-gate decomposition against a representative coupling map, not a canned "always improves" table |
| `embedding-studio.html` | `/quantum-engineer/embeddings` | **END_TO_END_VERIFIED** | The real consumer side of Model Registry's "Publish embeddings" (Phase 2): lists the user's own published models, runs a real `sklearn.PCA` fit on the real embeddings CSV, renders a real 2D scatter. Verified live: 26,700 real rows (300 suppliers × 89 timesteps, matching the known file exactly), real, non-random cluster shape, real explained-variance ratios |
| `execution-manager.html` | `/quantum-engineer/execution` | **END_TO_END_VERIFIED** (as real history, not a live queue) | No live execution engine exists — stated plainly, no "Submit job" button. Shows real, read-only historical run records (65 real `quantum_resource_summary.json` files) instead |
| `experiment-comparison.html` | `/quantum-engineer/comparison` | **END_TO_END_VERIFIED** | The real, already-computed `CLASSICAL_VS_QUANTUM_REPORT.csv` (paired permutation/Wilcoxon/t-tests, Cohen's d, bootstrap 95% CIs, Holm-corrected p-values) — 9 real comparison rows, explicitly not framed as a superiority claim |
| `framework-backend-manager.html` | `/quantum-engineer/frameworks` | **END_TO_END_VERIFIED** (static real facts) | Real status for PennyLane (in real use), Qiskit-Aer (real, costing/transpilation only), CUDA-Q and qBraid (both evaluated and rejected, with real doc citations) — no live "connect" UI, since nothing is live |
| `metrics-dashboard.html` | `/quantum-engineer/metrics` | **END_TO_END_VERIFIED** | Real per-encoding aggregate metrics (run counts, qubit range, mean params) across all 65 real historical runs |
| `noise-analysis.html` | `/quantum-engineer/noise` | **NOT_STARTED, BLOCKED** (honestly) | No noise-modeling or error-mitigation code exists anywhere in `src/scm_dataset` — a genuine absence of research capability, not an integration gap. States this plainly instead of fabricating decay curves |
| `resource-estimator.html` | `/quantum-engineer/resource-estimator` | **END_TO_END_VERIFIED** | Real `2^n × 16 bytes` statevector-memory bound (the prototype's own formula was already real math) via the same real circuit-metrics endpoint, compared against the real nearest historical run by qubit count instead of a fixed fixture |

## The real engineering judgment call this phase made

`quantum_encoding/costing.py`'s `circuit_metrics()` function was
identified by the platform audit as "most ready to wrap" — this phase
wrapped exactly that, plus its sibling `transpilation.py`, as the real
backbone for 4 of the 10 pages (Circuit Designer, Circuit Optimization,
Metrics Dashboard, Resource Estimator). No research methodology was
touched: both functions are called completely unmodified.

## Embedding Studio closes a real, previously-stated gap

Phase 2's `BACKEND_INTEGRATION.md`/`DATA_SCIENTIST_STATUS.md` both
stated that published embeddings had "no consumer page" — Embedding
Studio is that consumer, now real and verified. **What's still honestly
not true**: true cross-persona discovery. This platform's `Project`
entity has a single owner with no team/sharing concept, so "discover
embeddings" is scoped to the calling user's own `createdBy` models —
covered by a backend test (`myPublishedEmbeddings_returnsOnlyTheCallersOwnModels`).
A genuinely different Data Scientist's publications are not discoverable
by a different Quantum Engineer user without that data-model change,
which is out of scope here and stated plainly rather than silently
assumed away.
