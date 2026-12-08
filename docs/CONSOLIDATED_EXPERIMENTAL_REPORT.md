# Quantum vs. Classical Graph Neural Networks for Supply-Chain Disruption Prediction

## Consolidated Experimental Report — System Architecture, Results, and Interpretation

**Project:** M.Tech Thesis — SCM Benchmark, Classical GraphSAGE/GAT/GCN, and Quantum GNN (QGNN) Comparison, with CUDA-Q and qBraid Backend Feasibility Studies
**Branch:** `cudaq-integration`
**Report date:** 2026-11-25
**Scope:** All experimentation completed to date, across four workstreams: (1) the synthetic SCM benchmark and classical GNN pipeline, (2) the Quantum Graph Neural Network (QGNN) pipeline v1–v4 and its quantum-encoding extension, (3) the NVIDIA CUDA-Q integration feasibility study, and (4) the qBraid integration feasibility study.

---

## Executive Summary

This project set out to build a controlled, reproducible benchmark for supply-chain disruption prediction and use it to compare classical Graph Neural Networks (GraphSAGE, GAT, GCN) against Quantum Graph Neural Networks (QGNN), then to evaluate whether GPU-accelerated (CUDA-Q) or cloud (qBraid) quantum backends could make the quantum side practically trainable at scale.

**What was built.** A from-scratch, 8-phase synthetic supply-chain simulator (`src/scm_dataset/`) generates a heterogeneous graph (6 node types, 9 edge types, ~2,670 nodes) and runs a 104-week discrete-time operations simulation with a calibrated black-swan event engine (5 disruption types, severity 1–5). On top of this benchmark, three classical heterogeneous GNN encoders (GraphSAGE, GAT, GCN) and four generations of a hybrid quantum model (QGNN v1 → v4, plus a quantum-encoding extension comparing angle/amplitude/basis encoding) were implemented, trained, and evaluated under an identical, leakage-safe protocol.

**What was found, classical side.** GraphSAGE reaches primary-split PR-AUC 0.807 ± 0.066; GAT is numerically highest (0.881 ± 0.022, best-calibrated, ECE 0.022) but no pairwise encoder ranking survives multiple-comparisons correction at the project's standard 5-seed sample size. All three encoders degrade to roughly half their primary PR-AUC under severity/out-of-distribution (OOD) conditions, and — the project's central classical-pipeline finding — every classical model detects disruptions only *after* they are already underway (fresh-onset recall ≈ 0%), because the benchmark's event engine applies disruption effects as a step function with no leading indicator. This is now a standing, checked-by-default diagnostic for every model in the project.

**What was found, quantum side.** Two separate, non-comparable lines of evidence exist. On a statistically powered line (n=30, Holm-corrected), **amplitude encoding produces a real, significant representational advantage over matched-capacity classical controls** across all three GNN encoders (Cohen's d 0.57–0.87) — but does not reliably beat angle encoding, and this specific resource efficiency is shown to be a consequence of amplitude encoding's smaller native qubit count, not a general property. On the main v4 architecture-search line (5-seed convention, ~230 runs across 9 phases), no quantum architectural change closed the gap with classical GraphSAGE on severity/OOD generalization, where classical remains the stronger, better-calibrated end-to-end model. No quantum computational-advantage claim is made anywhere: every circuit in the project runs as noiseless classical simulation at 3–8 qubits.

**What was found, backend feasibility.** Both candidate acceleration/cloud backends were evaluated end-to-end and **rejected on performance grounds, not correctness**. NVIDIA CUDA-Q is numerically equivalent to the project's PennyLane reference (≤3.1×10⁻⁷ deviation) but has no native batch broadcasting and no PyTorch-integrated exact gradient, producing a measured **~2,700×–6,050× training slowdown**. qBraid is a cloud platform where every circuit evaluation is an independent network round trip with no differentiation capability at all; a hand-built parameter-shift bridge extrapolates to **~15,000×–20,000× worse** than the already-rejected CUDA-Q path. The project's existing local PennyLane `default.qubit` + `backprop` configuration remains, by a wide margin, the fastest and only practical training backend found.

**Bottom line.** The benchmark and classical pipeline are mature, well-validated, and the primary source of this project's statistically defensible findings. The quantum pipeline demonstrates a genuine, specific representational benefit of amplitude encoding under controlled comparison, but no end-to-end predictive advantage over classical GraphSAGE, and no backend investigated makes quantum training computationally competitive. These are reported as honest, direction-consistent findings rather than a claim of quantum advantage.

---

## 1. Research Context

This work follows a staged M.Tech research plan: build a synthetic supply-chain benchmark rigorous enough to support causal/rare-event claims → establish strong, well-understood classical GNN baselines on it → build a comparably-matched Quantum GNN and test whether it offers any detection, representational, or resource advantage → separately investigate whether GPU or cloud quantum backends could make QGNN training practical beyond small-scale simulation. Each stage was gated: later stages only began once earlier ones had a signed-off validation report, and the project consistently prioritizes rigor (leakage discipline, multi-seed protocols, statistical correction, honestly reported null/negative results) over headline numbers.

---

## 2. Unified System Architecture

The project is organized as a single data and model pipeline with four layers. Each is detailed in its own part of this report; this section gives the end-to-end shape.

```
┌──────────────────────────────────────────────────────────────────────────┐
│ LAYER 1 — SCM BENCHMARK GENERATOR (src/scm_dataset/)                     │
│                                                                            │
│  Schema → Topology → Normal Ops Simulation → Real-Data Calibration        │
│   → Black-Swan Event Engine → Cascade Labels → Validation → Export        │
│                                                                            │
│  Output: heterogeneous graph (6 node types, 9 edge types, ~2,670 nodes)   │
│  + 104-week operational time series + event log + 4 label tables         │
│  + temporal/scenario/severity benchmark splits                           │
└───────────────────────────────┬────────────────────────────────────────┘
                                 │  HeteroData graph, leakage-safe features
                                 ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ LAYER 2 — CLASSICAL GNN ENCODERS (src/scm_dataset/modeling/)              │
│                                                                            │
│   GraphSAGE (SAGEConv, mean agg.)  │  GAT (GATConv, residual, 4 heads)    │
│   GCN (custom BipartiteGCNConv)    │  Baselines: Majority, LogisticReg.   │
│                                                                            │
│  Each: 2-layer, hidden_dim=128, frozen 128-D embedding available for      │
│  downstream heads → classical Linear head OR quantum head (Layer 3)      │
└───────────────┬───────────────────────────────┬──────────────────────────┘
                │ frozen embedding (128-D)       │ frozen embedding (128-D)
                ▼                                ▼
┌───────────────────────────────┐   ┌──────────────────────────────────────┐
│ Classical head                │   │ LAYER 3 — QUANTUM HEAD (QGNN v1→v4)   │
│ Linear(128,6)→ReLU→Linear(6,1)│   │ Linear(128,6) [trainable, v4] →       │
│ 781 params                    │   │ π·tanh → AngleEmbedding (or Amplitude/│
│                                │   │ Basis) → StronglyEntanglingLayers     │
│                                │   │ (6q/2L, 36 params) → PauliZ → LayerNorm│
│                                │   │ → Linear(6,1).  817 total params      │
└───────────────┬───────────────┘   └──────────────────┬───────────────────┘
                │                                       │
                └──────────────┬────────────────────────┘
                               ▼
                  Supplier-disruption probability (4-week horizon)
                               │
                               ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ LAYER 4 — QUANTUM CIRCUIT EXECUTION BACKEND (evaluated, not switched)     │
│                                                                            │
│   ✅ PennyLane `default.qubit` + backprop  — ADOPTED (local, CPU)          │
│   ❌ NVIDIA CUDA-Q (qpp-cpu / nvidia GPU)  — REJECTED (perf.: ~3,000×–6,000×│
│      slower; no native batching, no PyTorch-autograd gradient)           │
│   ❌ qBraid (cloud qir-sv / gpu-sv)        — REJECTED (perf.: ~15,000×–    │
│      20,000× worse than CUDA-Q; no differentiation capability, remote    │
│      network round trip per circuit)                                     │
└──────────────────────────────────────────────────────────────────────────┘
```

Every encoder/head combination is trained and evaluated under one shared protocol: train-only preprocessing fit, validation-only early stopping and threshold selection, test touched once; PR-AUC as the primary metric (chosen specifically because the benchmark's positive rate is ~6–7%, where ROC-AUC and a fixed-0.5-threshold F1 are known to mislead); and — from Phase 04 onward — Holm-Bonferroni-corrected significance testing with paired effect sizes wherever a comparison is claimed.

---

# PART I — Classical Pipeline: SCM Benchmark and GraphSAGE/GAT/GCN Models

## I.1 System Architecture

### I.1.1 SCM Benchmark Generator

A from-scratch synthetic supply-chain simulator (`src/scm_dataset/`), built as "a controlled, reproducible synthetic supply-chain benchmark for rare-event risk prediction and cascading disruption analysis" (`docs/phases/SCM_DATASET_GENERATION_PLAN.md`). It was informed by, but does not reuse code from, the Stanford `SupplySim` simulator, and uses the NIST Sample Purchasing dataset only as a schema exemplar (too small/synthetic for statistical calibration).

**Heterogeneous graph schema** — 6 node types, 9 edge types:

| Node type | Count | Example attributes |
|---|---:|---|
| Supplier | 300 | tier, capacity, reliability, financial_health, lead_time_mean, criticality, geopolitical/disaster/cyber_exposure |
| ProcurementOrder | 2,000 | — |
| Material | 100 | supplier_count, concentration (both topology-derived) |
| Plant | 50 | production_capacity |
| Product | 200 | material_dependency (topology-derived) |
| Region | 20 | geopolitical_risk, trade_risk, natural_disaster_risk, infrastructure_risk, cyber_risk, transport_reliability |

Nine typed edges: `SUPPLIER_MATERIAL, SUPPLIER_PROCUREMENT, PROCUREMENT_MATERIAL, PROCUREMENT_PLANT, MATERIAL_PLANT, PLANT_PRODUCT, PRODUCT_REGION, SUPPLIER_REGION, PLANT_REGION` (~7,600 edges total). Topology is generated by non-uniform, preferential-attachment-based mechanisms (supplier concentration, capacity-weighted plant→product assignment), not uniform random wiring, and dependent attributes (e.g. `material.concentration`) are derived from the generated topology rather than sampled independently.

**Pipeline (8 phases, each approval-gated):**

1. **Schema** — typed nodes/edges with field-level and referential-integrity validation.
2. **Topology generator** — deterministic given a seed; `scripts/generate_topology.py`.
3. **Normal operations** — discrete-time (weekly) simulation of demand/production/inventory/procurement with hard conservation constraints (no negative inventory, no over-capacity production, lead-time-gated delivery); ~98.5% demand fill rate at defaults; full baseline (2,670 nodes, 104 periods) in well under a second.
4. **Real-data calibration** — region risk (4 of 6 dimensions) calibrated from World Bank WGI and EU JRC INFORM Risk Index (both CC-BY-4.0, 191 countries); opt-in, off by default. Example: calibrated Japan gets `geopolitical_risk=0.25` but `natural_disaster_risk=0.83` — a differentiated pattern no synthetic archetype produces alone.
5. **Black-swan event engine** — 5 event types (Supplier Failure, Natural Disaster, Geopolitical Disruption, Cyberattack, Logistics Disruption), each weighting capacity-reduction vs. lead-time-increase differently; a 1–5 severity scale moving multiple variables together from one shared intensity value; a recovery profile (full effect → held → linear ramp back to normal). Verified example: a severity-5 Logistics event doubled mean lead time (2.1→4.5 periods) and dropped fulfillment ratio (0.93→0.78) for exactly its 11 affected suppliers, no others. No new cascade machinery was needed — disruption propagation falls out of Phase 3's existing conservation constraints.
6. **Cascade ground-truth labels** — four entity-level label tables (`supplier_disrupted`, `material_shortage`, `production_loss`/`plant_disruption`, `product_shortage`/`revenue_impact`), derived from simulated time series, never copied from static risk attributes. `production_loss` nets out demand so a plant idle from low demand isn't counted as "disrupted." A separate `event_impact.csv` traces each specific event's downstream reach (Supplier→Material→Plant→Product); no counterfactual re-simulation isolates one event's marginal effect from concurrent noise (an accepted, disclosed imprecision).
7. **Validation** — four automated reports (constraints, topology, statistical, event validation) on the *exported* CSVs, catching export/round-trip regressions unit tests would miss. 0 constraint violations on the generated dataset; severity monotonicity confirmed (severity 5 averages 0.95 capacity reduction vs. severity 1's 0.15).
8. **Benchmark export** — temporal split (no row shuffling), scenario split (held-out event type), and severity split (train ≤3, test 4–5), plus a feature audit marking every column allowed/disallowed as a model input (preventing leakage from event records, cascade summaries, and label tables) and full provenance metadata (`dataset_id`, `git_commit`, `seed`, `config_hash`, `software_versions`).

Two independently-generated dataset instances exist: `scm_v1_black_swan_seed43` (6 events, the primary/frozen benchmark) and `scm_v1_black_swan_seed44` (9 events, used for a later generalization check). The generator has 90 unit tests and is fully git-committed; generated data is regenerable from config + seed.

### I.1.2 Classical Model Architectures

Three heterogeneous encoders solve the same task — predict `supplier_disrupted` over a 4-week forward horizon from information available at week *t* — under identical leakage discipline (train-only preprocessing, validation-only early stopping/threshold selection, test touched once).

| Model | Architecture | Key hyperparameters |
|---|---|---|
| **GraphSAGE** | 2-layer heterogeneous `SAGEConv`, mean aggregation, type-specific projections | `hidden_dim=128`; weighted `BCEWithLogitsLoss` (`pos_weight` from train only); early stopping on validation PR-AUC, patience 10 |
| **GAT** | `GATConv` per relation, `add_self_loops=False`, `concat=False`, **`residual=True`** (added after an initial run underperformed GraphSAGE) | `hidden_dim=128`, `num_layers=2`, `dropout=0.20`, `num_heads=4` |
| **GCN** | Custom `BipartiteGCNConv` (stock `GCNConv` cannot handle this graph's all-bipartite relations) + `lin_root` term | `hidden_dim=128`, `num_layers=2`, `dropout=0.20` |

All three expose a frozen 128-D embedding that downstream classical or quantum heads consume identically, which is what makes the classical-vs-quantum comparisons in Part II parameter-fair.

## I.2 Experiment Phases (01–15, plus the GAT/GCN extension)

| Phase | Research question |
|---|---|
| 01 | GAT/GCN under severity/OOD, matched to the existing protocol |
| 02 | Linear-probe test of frozen-embedding information (RQ3) for GAT/GCN |
| 03 | Post-hoc recalibration (temperature/Platt scaling) of the classical-vs-quantum calibration gap |
| 04 | Multiple-comparisons correction (Holm-Bonferroni) across all significance claims |
| 05 | Effect sizes and seed-level 95% confidence intervals for every Phase 04 comparison |
| 06 | Re-establish the historical GraphSAGE reference under a determinism fix |
| 07 | Consolidate Phases 00–06 into one paper-ready results document |
| 08 | Independently validate the GAT quantum-head advantage (provenance audit, jackknife) |
| 09 | Diagnose the fresh-onset/severity-OOD detection failure at the event level |
| 10 | Representation-level analysis: embedding separability, distribution shift, cross-split transfer |
| 11 | Dataset/generalization robustness: external-dataset survey, severity-threshold sensitivity, seed44 training |
| 12 | Calibration and risk-prioritization extension (primary split, severity-grouped, transfer, ranking stability) |
| 13 | PennyLane `lightning.gpu` benchmark for the quantum head |
| 14 | NVIDIA CUDA-Q technology assessment |
| 15 | Cross-backend consolidation of Phases 13–14 |

(Phases 13–15 concern quantum-circuit execution backends, covered in depth in Parts III–IV, but are part of this numbered sequence.)

## I.3 Quantitative Findings

### I.3.1 Baseline comparison — primary (temporal) split, `scm_v1_black_swan_seed43`

26,700 examples (300 suppliers × 89 weeks); train 18,600 / val 4,500 / test 3,600; test positive rate 6.72%.

| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | Brier |
|---|---:|---:|---:|---:|---:|---:|
| Majority | 0.067 | 0.500 | 0.000 | 0.000 | 0.000 | 0.064 |
| Logistic Regression | 0.304 | 0.821 | 0.181 | 0.632 | 0.282 | 0.145 |
| GraphSAGE (5 seeds) | 0.807 ± 0.066 | 0.987 ± 0.008 | 0.522 ± 0.042 | 0.968 ± 0.016 | 0.677 ± 0.035 | 0.042 ± 0.012 |

A pre-fix non-determinism bug had earlier produced a disagreeing severity-split figure (0.8478 PR-AUC); that number is **discredited and superseded** by the determinism-fixed reference below.

### I.3.2 Three-way encoder comparison, primary split (own classical head)

| Encoder | PR-AUC | ROC-AUC | F1 | Precision | Recall | Brier | ECE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GraphSAGE | 0.8070 ± 0.0655 | 0.9871 ± 0.0083 | 0.6771 ± 0.0355 | 0.5220 ± 0.0421 | 0.9678 ± 0.0164 | 0.0418 ± 0.0119 | 0.0493 ± 0.0103 |
| **GAT** | **0.8809 ± 0.0216** | **0.9936 ± 0.0010** | **0.8173 ± 0.0695** | 0.7688 ± 0.1268 | 0.9025 ± 0.0985 | **0.0197 ± 0.0081** | **0.0221 ± 0.0109** |
| GCN | 0.8268 ± 0.0474 | 0.9891 ± 0.0036 | 0.7091 ± 0.0499 | 0.5604 ± 0.0643 | 0.9744 ± 0.0153 | 0.0370 ± 0.0117 | 0.0439 ± 0.0141 |

GAT is numerically highest and best-calibrated, **but no pairwise encoder comparison is statistically significant after correction** at n=5 (raw p = 0.149 / 0.695 / 0.091 for GraphSAGE-vs-GAT / GraphSAGE-vs-GCN / GAT-vs-GCN; Holm-adjusted = 0.446 / 1.000 / 0.362). A pre-study power simulation estimated only ~15% power at this effect size with 5 seeds.

### I.3.3 Severity/OOD split (train severity ≤3, test severity 4–5)

13,200 train / 2,400 val / 11,100 test; test positive rate 7.36%.

| Encoder | PR-AUC | ROC-AUC | F1 | Precision | Recall | Brier |
|---|---:|---:|---:|---:|---:|---:|
| GraphSAGE | 0.4487 ± 0.0131 | 0.7275 ± 0.0156 | 0.4113 ± 0.0200 | 0.3871 ± 0.0360 | 0.4406 ± 0.0000 | 0.0857 ± 0.0080 |
| GAT | 0.4338 ± 0.0236 | 0.6972 ± 0.0306 | — | — | 0.0048 ± 0.0095 (fresh-onset) | — |
| GCN | 0.4310 ± 0.0189 | 0.6685 ± 0.0112 | — | — | 0.0000 ± 0.0000 (fresh-onset) | — |

All models land roughly at half their primary-split PR-AUC. **Central finding — "persistence detection, not early warning":** all 5 GraphSAGE seeds flag the exact same 360-of-817 positives. Splitting by whether the supplier was already disrupted at prediction time: *already disrupted* → recall 49.1% (n=733); *fresh onset* → recall **0.0%** (n=84), mean predicted probability 0.0000, ROC-AUC on fresh-onset-vs-negative alone = 0.41–0.53 (at/below chance). The same fresh-onset collapse reproduces for GAT and GCN. Mechanistic cause: the event engine applies capacity/lead-time effects as a hard step function with no ramp-up, so the operational data contains, by construction, no leading indicator before an event starts — a property of the benchmark's event-engine design, not of any specific encoder. This is now checked by default (`disruption_onset_breakdown`) for every model trained in the project, including the quantum heads.

### I.3.4 Linear-probe test of frozen embeddings (RQ3)

| Severity split | Own head PR-AUC | Best probe PR-AUC |
|---|---:|---:|
| GAT | 0.4338 ± 0.0236 | 0.4549 ± 0.0151 (linear SVM) / 0.4626 ± 0.0107 (random forest) |
| GCN | 0.4310 ± 0.0189 | 0.4538 ± 0.0057 (linear SVM) |

Under severity/OOD, every probe beats every trained head for both architectures. Under the **primary** split the pattern reverses: GAT's own head (0.881) is competitive with its best probe (0.877); GCN's own head (0.827) clearly beats its best probe (0.713). The "probe beats head" phenomenon is specific to severity/OOD conditions, not general.

### I.3.5 Calibration and recalibration

| | Raw ECE gap (quantum − classical head) | Platt-scaled ECE gap |
|---|---:|---:|
| GAT | +0.246 | +0.001 |
| GCN | +0.216 | +0.002 |
| GraphSAGE (lower-confidence historical figure) | +0.254 | +0.006 |

Platt scaling (2 parameters) nearly closes the classical-vs-quantum calibration gap; temperature scaling (1 parameter) leaves a 2–4× residual gap and hits its search bound in 18% of 45 runs. Platt-scaled quantum slopes are unstable across seeds (std > mean in 2 of 3 encoders). Both transforms were confirmed exactly rank-preserving (ROC-AUC unchanged) across all 45 real runs.

### I.3.6 Significance and effect sizes

| Comparison | Raw p | Holm-adjusted p | Effect size |
|---|---:|---:|---|
| GraphSAGE vs GAT (primary) | 0.149 | 0.446 | g = 0.64 |
| GAT vs GCN (primary) | 0.091 | 0.362 | g = −0.79 |
| GAT: classical vs. quantum head (primary, **n=30**) | 0.0005 | **0.0005** | d = 0.71, 95% CI [0.022, 0.066] |

The n=30 GAT primary-split classical-vs-quantum comparison is the single most statistically robust result in the classical-pipeline extension — also confirmed stable under jackknife leave-one-out (Phase 08), unlike the 5-seed GraphSAGE/GCN comparisons, which flip sign when their most influential seed is removed.

### I.3.7 Representation robustness

| | Train separability | Test separability | Distribution shift |
|---|---:|---:|---:|
| GAT, primary | 17.84 | 18.03 | 0.67 |
| GAT, severity | 21.04 | 9.14 (2.3× lower) | 1.31 (~2× larger) |
| GCN, primary | 20.86 | 20.19 | 0.91 |
| GCN, severity | 20.69 | 7.57 (2.7× lower) | 1.71 (~2× larger) |

A primary-trained frozen encoder, re-probed on severity-train, reaches severity-test PR-AUC of 0.70–0.80 (GAT) / 0.57–0.67 (GCN) — 1.3–1.7× higher than the severity-trained encoder's own embeddings — even after excluding a disclosed 16.2% train/test time-window overlap (effect persists, −0.02 to −0.03 PR-AUC, once excluded). No causal mechanism is claimed for this pattern.

### I.3.8 Cross-dataset generalization (seed43 vs. seed44)

| Encoder | Split | seed43 PR-AUC | seed44 PR-AUC |
|---|---|---:|---:|
| GAT | Primary | 0.8809 ± 0.0216 | 0.3971 ± 0.2045 |
| GAT | Severity | 0.4338 ± 0.0236 | 0.1262 ± 0.0116 |
| GCN | Primary | 0.8268 ± 0.0474 | 0.9243 ± 0.0639 |
| GCN | Severity | 0.4310 ± 0.0189 | 0.1884 ± 0.0117 |

PR-AUC magnitude and the GAT-vs-GCN ranking do **not** generalize between dataset instances (GCN beats GAT on both seed44 splits, reversing seed43's ranking). The fresh-onset detection failure **does** generalize (recall ≈ 0 for both encoders on seed44's severity split).

True cross-dataset transfer (train on one dataset, test entirely on the other) is far more severe:

| Train → Test | PR-AUC | ROC-AUC |
|---|---:|---:|
| seed43 → seed43 (within) | 0.8070 ± 0.0655 | 0.9871 ± 0.0083 |
| seed44 → seed44 (within) | 0.9751 ± 0.0256 | 0.9992 ± 0.0008 |
| seed43 → seed44 (cross) | **0.0520 ± 0.0012** | **0.3097 ± 0.0169** (below chance) |
| seed44 → seed43 (cross) | 0.2944 ± 0.0036 | 0.6669 ± 0.0207 |

**Root cause** (Phase A.5): 0 of 20 regions were disrupted in both dataset instances (pure chance of event placement); all static/region risk features are bit-identical between datasets (ruling out covariate shift); a model trained on one dataset learns "these specific regions are risky," which is anti-correlated with the other dataset's actual disruptions (Spearman −0.26 to −0.32 both directions). This is a property of the benchmark's event-placement randomness across only two dataset realizations, not a generalizable claim about real supply chains.

### I.3.9 Operational / calibration extension

Platt scaling brings every arm's primary-split test ECE into a 0.026–0.046 band (from a raw 0.022–0.365 range). Precision@5% falls substantially from primary to severity split for every encoder/dataset (e.g., seed43 GAT: 0.901 → 0.647; seed44 GAT: 0.326 → 0.120). Mean warning lead time stays flat at ~4 periods (the configured horizon) regardless of split or dataset.

## I.4 Key Interpretations

1. **GAT ≥ GCN ≥ GraphSAGE numerically on the primary split, but this ranking is not statistically established** at the project's standard 5-seed sample size — only one narrow result (GAT-specific, n=30, classical-vs-quantum) survives correction in the entire extension.
2. **The headline high-recall numbers measure persistence detection, not early warning.** This is the project's central classical-pipeline finding and now a standing diagnostic for every model, quantum included.
3. **Distribution shift (severity/OOD) degrades every classical encoder to roughly half its primary-split PR-AUC**, accompanied by (not proven caused by) lower embedding separability and larger distribution shift at the representation level.
4. **A frozen encoder's representations contain more usable signal than its own trained head extracts, specifically under distribution shift** — reproducible across GraphSAGE, GAT, and GCN, reversing on the primary split.
5. **Absolute performance and encoder ranking are dataset-instance-specific; the fresh-onset failure mode generalizes.** Two independent dataset draws disagree sharply on magnitude and ranking but agree that neither encoder detects a disruption before it is already visible in operational data.
6. **Calibration differs systematically by encoder**: GAT's own head is the best-calibrated model in the classical extension (ECE ≈ 0.022), while quantum heads are consistently the worst-calibrated and least rank-stable arm — substantially, not fully, addressed by post-hoc Platt scaling.

## I.5 Open Issues / Limitations

- Single primary synthetic dataset family (seed43/seed44) and single severity-threshold definition; no finding generalizes beyond rerunning on new instances.
- The standard 5-seed protocol is underpowered for the effect sizes actually observed (confirmed by a power simulation and by jackknife sign-flips).
- No feature scaling in the RQ3 linear-probe comparisons (inherited from the original diagnostic script).
- Bootstrap CIs at n=5 are coarse (~126 distinct resample means) and can disagree with the corresponding corrected p-value.
- Fresh-onset recall findings rest on a small subsample (n=84 severity-split test examples; seed44's primary split has zero fresh-onset examples at all).
- Graph-structure variation (supplier count, density, tier depth) as a generalization axis remains entirely deferred — only event/region composition has been varied so far.
- No clean external real-world dataset was found to validate the synthetic benchmark against.
- Construct-validity caveat: "severity/OOD" is one specific synthetic operationalization of distribution shift and may not represent real-world shift mechanisms.

---

# PART II — Quantum Graph Neural Network (QGNN) Pipeline: Architecture, Evolution, and Validation

## II.1 System Architecture Evolution

**QGNN-v1** is the original, feature-only hybrid model: a reduced *raw* supplier feature tensor (4/6/8-D, via PCA or domain-selected reduction, applied **before** any graph message passing) is mapped `angle = π·tanh(x)`, embedded with `AngleEmbedding` (RY) on *d* qubits, passed through 1–2 variational layers (trainable RY + linear CNOT chain), measured as `PauliZ` per qubit, and fed to `Linear(d,8)→ReLU→Linear(8,1)`. Its defining limitation: **zero graph access** — unlike the classical `GraphSAGE-Reduced` control it was benchmarked against.

**QGNN-v2** closes that fairness gap: a frozen, pre-existing `GraphSAGE-Full` checkpoint (hidden_dim=128) is used purely as an encoder; its 128-D post-message-passing embedding is reduced by a train-only-fit PCA to 8-D and fed identically to a classical MLP head and to the same v1 quantum circuit (8 qubits). Depth was swept 1–5; data re-uploading and three entanglement topologies were tested as ablations (**v3**).

**QGNN-v4** is architecturally distinct from v1–v3: instead of a fixed, pre-fit PCA bottleneck, it uses a **trainable** `Linear(128,6)` reduction learned jointly with the head: `π·tanh(·) → AngleEmbedding(RY) → StronglyEntanglingLayers (6 qubits, 2 layers) → PauliZ(6) → LayerNorm(6, no affine) → Linear(6,1)`, built on PennyLane's `qml.qnn.TorchLayer`. A later **quantum-encoding extension** swapped the encoding step itself (angle/amplitude/basis) on top of the same v4 bottleneck.

| Version | Qubits | Input source | Reduction | Ansatz | Trainable quantum params |
|---|---:|---|---|---|---:|
| v1 | 4/6/8 | raw supplier features | PCA or domain-selected (pre-fit) | RY + linear CNOT, 1–2 layers | 4–16 |
| v2 | 8 | frozen GraphSAGE-Full embedding (128D) | PCA (pre-fit, frozen) | RY + linear CNOT, depth 1–5 (selected: 3) | 8–40 |
| v3 | 8 | same as v2 | same as v2 | linear/ring/all-to-all CNOT + trainable input scaling | 24 (+16 for scaling variant) |
| v4 | 6 | frozen GraphSAGE-Full embedding (128D, no PCA) | **trainable** `Linear(128,6)` | `StronglyEntanglingLayers`, 2 layers | 36 |
| Encoding ext. | 6 (angle/basis) / 3 (amplitude) | same as v4 | same trainable `Linear(128,6)` | v4 ansatz, encoding swapped | 36 |

All circuits run on PennyLane `default.qubit` (CPU), `diff_method="backprop"` (exact analytic gradients, ideal noise-free simulation) — established across every version as faster than `lightning.gpu`/adjoint at these qubit counts.

## II.2 Benchmark Results per Version

**v1 — dimension/reduction/depth:** best configuration (8D, domain-selected, 2 layers) reached test PR-AUC **0.388 ± 0.064**, far below its matched classical control `GraphSAGE-Reduced` (**0.763 ± 0.032**, same 8D input, full graph access). Depth 1→2 gave a consistent gain (paired Δ +0.104, 4/5 seeds) but never closed the gap. Cross-dataset transfer (seed43↔seed44) showed no measurable QGNN benefit (cross PR-AUC 0.04–0.07, at the majority-class floor).

**v2 — depth sweep:** the graph-derived 8D input lifted validation PR-AUC from v1's best (0.398) to **0.650 ± 0.102** (depth 3, ~63% relative gain), confirming graph access was a real handicap — but the matched classical control, `GraphSAGE-Hybrid-Control`, still reached 0.867 ± 0.017 on the identical input (≈0.22 absolute gap, narrowed but not closed). Depth performance was non-monotonic (1<2<3>4>5).

**v2/v3 ablations:** data re-uploading gave no improvement (validation PR-AUC mean Δ −0.015, 2/5 seeds up) at +42% training cost — rejected. Ring and all-to-all entanglement were unanimous regressions (0/5 and 0/5 seeds improving; all-to-all also 59–72% more expensive). Trainable input scaling gave a real but sub-noise-threshold gain (+0.036 mean vs. 0.050 std, 4/5 seeds) — not adopted, flagged for future work.

**v4 — StronglyEntanglingLayers vs. matched classical bottleneck:** primary/temporal split: quantum nominally higher (0.833 vs. 0.796) but with >2× the variance (std 0.140 vs. 0.065) and one seed reversal — not a usable directional claim. Severity/OOD split: classical wins consistently, 5/5 seeds (0.440 ± 0.023 vs. 0.392 ± 0.027). A striking "quantum recall" artifact on fresh-onset traced to calibration collapse (two seeds predicting positive for 93–100% of the test split) was caught before being reported as a real finding. After LayerNorm stabilization (the adopted reference), full-project 5-seed numbers settled as shown in the master table below. Across nine further v4 phases (patience, output scaling, LayerNorm, root cause, qubit/depth, representation audit, projection, initialization, ansatz, encoding — ~230 runs total), **no modification produced a reproducible, seed-robust improvement** over this reference.

### II.2.1 QGNN-v4 master ablation table (primary source: `QGNN_V4_MASTER_RESULTS.csv`, `final_tables/`)

| Phase | Configuration | Split | n seeds | PR-AUC | ROC-AUC | ECE | Brier | Decision |
|---|---|---|---:|---:|---:|---:|---:|---|
| Reference | Classical GraphSAGE-Full head | primary | 5 | 0.807 ± 0.066 | 0.987 | 0.049 | 0.042 | Reference |
| Reference | Classical GraphSAGE-Full head | severity | 5 | 0.449 ± 0.013 | 0.728 | 0.090 | 0.086 | Reference |
| Reference | QGNN-v4 standing reference (LayerNorm) | primary | 5 | 0.811 ± 0.074 | 0.978 | 0.182 | 0.065 | Reference |
| Reference | QGNN-v4 standing reference (LayerNorm) | severity | 5 | 0.398 ± 0.057 | 0.657 | 0.241 | 0.123 | Reference |
| 1–2b | Raw baseline (no output norm.) | primary | 5 | 0.833 ± 0.140 | 0.983 | 0.285 | 0.128 | Superseded by LayerNorm |
| 1–2b | Raw baseline (no output norm.) | severity | 5 | 0.392 ± 0.024 | 0.626 | 0.345 | 0.211 | Superseded by LayerNorm |
| 2b | Output scale: fixed 2.0 | primary | 5 | 0.842 ± 0.122 | — | 0.224 | 0.099 | Not a major contributor |
| 2c | LayerNorm affine | primary | 5 | 0.800 ± 0.073 | 0.977 | 0.146 | 0.057 | Mixed evidence |
| 3 | Qubit count: 4 qubits | primary | 5 | 0.847 ± 0.102 | — | 0.256 | 0.097 | Mixed evidence |
| 3 | Qubit count: 8 qubits | primary | 5 | 0.810 ± 0.091 | — | 0.152 | 0.057 | Not a major contributor |
| 3 | Circuit depth: 1 layer | primary | 5 | 0.693 ± 0.198 | — | 0.153 | 0.063 | Not a major contributor |
| 3 | Circuit depth: 3 layers | primary | 5 | 0.804 ± 0.186 | — | 0.182 | 0.063 | Not a major contributor |
| 4.S1 | Representation diagnostic (frozen embedding + logistic regression) | severity | 5 | **0.465 ± 0.005** | 0.731 | — | 0.434 | Exceeds both end-to-end references |
| 4.S4 | Ansatz: hardware-efficient ring (24 params) | primary | 5 | 0.807 ± 0.147 | 0.983 | 0.180 | 0.065 | Investigate (~2× variance) |
| 4.S4 | Ansatz: reduced entanglement (12 params) | primary | 5 | 0.814 ± 0.105 | 0.984 | 0.180 | 0.064 | Investigate (most param-efficient) |
| Encoding | Reduced scale (0.5π) | primary | 2 | 0.803 ± 0.143 | 0.980 | 0.185 | — | Investigate (high variance) |
| Encoding | Increased scale (2π) | primary | 2 | 0.581 ± 0.265 | 0.937 | 0.229 | — | Clear regression |
| Encoding | Linear clip | primary | 2 | 0.666 ± 0.079 | 0.965 | 0.198 | — | Information loss at saturation |
| Encoding | Data re-uploading | primary | 2 | 0.599 ± 0.202 | 0.956 | 0.232 | — | Not supported |

*(Full 60-row table with all phases, severity-split rows, and every metric column is preserved in the project's `QGNN_V4_MASTER_RESULTS.csv`.)*

### II.2.2 Resource-vs-performance table

| Configuration | Qubits | Layers | Quantum params | Total params | PR-AUC (primary) | ECE |
|---|---:|---:|---:|---:|---:|---:|
| Standing reference | 6 | 2 | 36 | 817 | 0.811 ± 0.074 | 0.182 ± 0.041 |
| 4 qubits | 4 | 2 | 24 | 545 | 0.847 ± 0.102 | 0.256 ± 0.061 |
| 8 qubits | 8 | 2 | 48 | 1,089 | 0.810 ± 0.091 | 0.152 ± 0.029 |
| 1 layer | 6 | 1 | 18 | 799 | 0.693 ± 0.198 | 0.153 ± 0.035 |
| 3 layers | 6 | 3 | 54 | 835 | 0.804 ± 0.186 | 0.182 ± 0.031 |

## II.3 Classical-vs-Quantum Comparison

Two independent lines of evidence exist, at two different scales, and must not be merged:

### II.3.1 v4-family (6-qubit `StronglyEntanglingLayers`, trainable bottleneck, 5-seed)

Matched-capacity classical head: 781 params (`Linear(128,6)→ReLU→Linear(6,1)`); quantum head: 817 params (identical bottleneck + 36 circuit weights) — an exact, test-verified parameter-fair split.

| Split | Metric | Classical | QGNN | Gap | Note |
|---|---|---:|---:|---:|---|
| Primary | PR-AUC | 0.807 | 0.811 | −0.004 | Within noise — not a robust directional claim (both stds wide) |
| Primary | ROC-AUC | 0.987 | 0.978 | +0.010 | |
| Primary | Recall | 0.968 | 0.898 | +0.070 | |
| Primary | Brier | 0.042 | 0.066 | −0.024 | Classical better calibrated |
| Primary | ECE | 0.049 | 0.182 | −0.133 | Classical **3.7× better calibrated** |
| Severity | PR-AUC | 0.449 | 0.398 | +0.051 | **Classical leads, tight non-overlapping variance** |
| Severity | ROC-AUC | 0.728 | 0.657 | +0.071 | |
| Severity | F1 | 0.411 | 0.419 | −0.007 | Near parity |
| Severity | ECE | 0.090 | 0.241 | −0.150 | Classical **2.7× better calibrated** |

A frozen-embedding diagnostic (plain logistic regression, not an end-to-end competitor) reaches severity PR-AUC **0.465 ± 0.005** — above *both* full end-to-end heads — indicating the performance ceiling is not solely architectural.

### II.3.2 Research-validation line (3-qubit amplitude vs. 6-qubit angle, PCA-bottlenecked, n=30, Holm-corrected)

Across GraphSAGE/GAT/GCN encoders (`docs/results/qgnn_research_validation/`):

- **Amplitude encoding strongly beats matched-capacity classical controls for all three encoders** (Cohen's d 0.57–0.87, Holm p ≤ 0.023), and beats full-capacity classical for GraphSAGE/GAT (not GCN).
- Amplitude does **not** reliably beat angle encoding on raw predictive performance for any encoder (all Holm p ≥ 0.084).
- Parameter-count comparison: amplitude 796 total params, angle 817, matched-classical 781, nonlinear-matched controls 791–813 — all within ~5% of each other, a genuinely fair comparison.

### II.3.3 Resource / transpilation comparison

At *native* configuration, amplitude (3 qubits) is cheaper than angle (6 qubits) on every axis: 20 vs. 38 transpiled 2-qubit gates, depth 38 vs. 47, 63 vs. 98 total gates. But forcing amplitude to pad out to 6 qubits (matching angle's budget) **reverses this completely**: 217 two-qubit gates, depth 392, 501 total gates — a 5–8× cost explosion with *no* PR-AUC benefit over native 3-qubit amplitude. This controlled experiment proves amplitude's resource efficiency is a consequence of its smaller *native* qubit count (O(2ⁿ) state-preparation scaling), not a general property of the encoding strategy.

Separately, **basis encoding** (sign-threshold quantization) has **zero gradient almost everywhere** — its `Linear(128,6)` reduction never trains — and underperforms substantially for every encoder (PR-AUC 0.34–0.53 vs. 0.82–0.91 for angle/amplitude).

## II.4 Statistical Validation

The research-validation effort (n=30 per arm, `paired_permutation_test` validated against a hand-derived exhaustive-permutation example, plus Wilcoxon/paired-t, Holm-Bonferroni-corrected within each comparison family) is the only part of this project with real statistical power; the v4-family and v1–v3 benchmarks use the project's standing 5-seed convention and explicitly report **no formal significance test**, reading direction/magnitude only.

Key Holm-corrected results (n=30):

| Comparison | Encoder | Cohen's d | Holm-adjusted p |
|---|---|---:|---:|
| Amplitude vs. matched-classical | GraphSAGE | 0.843 | 0.0016 — significant |
| Amplitude vs. matched-classical | GAT | 0.874 | 0.0009 — significant |
| Amplitude vs. matched-classical | GCN | 0.570 | 0.023 — significant |
| Amplitude vs. angle | GraphSAGE | — | 0.24 — not significant |
| Amplitude vs. angle | GAT | — (point estimate negative) | 0.77 — not significant |
| Amplitude vs. angle | GCN | — | 0.084 — not significant |

A controlled qubit-budget experiment (90 runs) is robust; a temporal-generalization check (two rolling-origin windows, 120 runs, n=5/window, explicitly underpowered) is **inconclusive** (all 12 within-window Holm-adjusted p ≥ 0.75), confounding "different period" with "less training data" — flagged as an open limitation, not resolved.

## II.5 Master Conclusion

The research-validation master summary's verdict: amplitude encoding delivers a **real, statistically robust advantage over matched-capacity and (mostly) parameter-matched classical controls**, and produces more separable (silhouette 0.78–0.86 vs. 0.61–0.66), more perturbation-robust quantum representations, for all three GNN encoders — but does **not** reliably beat angle encoding on raw performance, and its resource edge over angle is specific to its native qubit count, not a general encoding-strategy property. Whether any of this generalizes beyond the one time window tested remains genuinely unresolved. **No quantum computational-advantage claim is made anywhere**: every circuit in this project (v1 through the encoding extension, 450+ training runs collectively) is a classical, noise-free simulation on `default.qubit`/`backprop`, at 3–8 qubits, far below any regime where classical simulation becomes intractable.

The v4-family's own final verdict is narrower and less favorable to quantum: across nine controlled phases and ~230 runs, **no architectural, initialization, encoding, or ansatz modification closed the gap with classical GraphSAGE-Full on severity/OOD generalization**, where classical remained the stronger end-to-end model throughout — tempered by the finding that a simple diagnostic on the same frozen embedding exceeds both full models, meaning the ceiling is not fully explained by either architecture. Fresh-onset anticipation (PR-AUC 0.004–0.012) is at the noise floor for *every* model tested, quantum and classical alike — a property of the benchmark's available features at the prediction horizon used, not a model limitation.

## II.6 Limitations

1. The severity/OOD condition is dominated by a single underlying severity-5 event — findings are scoped to that event's pattern, not severe-event diversity generally.
2. The dataset (`scm_v1_black_swan_seed43`) is synthetic throughout.
3. Most evaluations use 5 seeds; a few architecture-search steps used 2-seed pilots later shown, via a 2→5-seed expansion, to overstate stability gains — the clearest internal illustration of why pilot results were never treated as confirmed.
4. Qubit-count and ansatz comparisons carry parameter-count confounds (changing qubits also resizes the classical reduction layer).
5. The threshold policy was held fixed at 0.5 throughout, which measurably destabilized metrics for poorly-calibrated seeds — PR-AUC was adopted project-wide specifically to avoid this artifact.
6. Every result is from an ideal, noiseless simulator — no physical quantum hardware, no decoherence, no finite-shot error, anywhere in this project's quantum pipeline.
7. The GraphSAGE/GAT/GCN encoders were always frozen before any quantum or classical head was trained on their output — no joint encoder-head training was tested.

---

# PART III — NVIDIA CUDA-Q Integration: Feasibility, Performance, and Predictive Evaluation

## III.1 What CUDA-Q Is and Why It Was Evaluated

NVIDIA CUDA-Q (`cudaq`, formerly "CUDA Quantum") is a standalone quantum-classical heterogeneous computing platform with its own MLIR-based compiler, its own Python kernel DSL (`@cudaq.kernel`), and its own simulator targets (`qpp-cpu` for CPU state-vector simulation, `nvidia` for GPU state-vector simulation via cuQuantum's cuStateVec library, plus `nvidia-mgpu`, `density-matrix-cpu`, `tensornet`). It was evaluated as a candidate replacement for the PennyLane `default.qubit` simulator the project's circuits already run on, under the premise that native GPU/cuQuantum backing might speed up the quantum-encoding layers without changing their mathematical specification. A second, later investigation asked whether CUDA-Q could be wired directly into the real training loop and produce a statistically better predictor than the existing PennyLane implementation. Both were structured as feasibility/due-diligence studies: the real `src/scm_dataset/` pipeline was left untouched throughout, with all new code in isolated `experiments/cudaq/` and `experiments/cudaq_predictive/` environments.

## III.2 System Architecture / Integration Approach

CUDA-Q is **not** a PennyLane device plugin — "integration" meant re-implementing the project's circuits from scratch in CUDA-Q's own kernel DSL:

- **Circuit re-implementation**: each of the three circuits (6-qubit angle encoding, 3-qubit native amplitude encoding, 6-qubit controlled amplitude encoding) was rebuilt as a CUDA-Q kernel, preserving the exact feature transform (`angle = π·tanh(Linear(h))`), L2-normalization for amplitude encoding, `StronglyEntanglingLayers` weight ordering/entanglement topology, and `PauliZ` observables of the PennyLane reference.
- **Backend comparison matrix**: `qpp-cpu` and `nvidia` targets benchmarked against the real `default.qubit`+`backprop` configuration and secondary `lightning.qubit`/`lightning.gpu`+`adjoint` configurations.
- **Gradient/autograd bridge**: a custom `torch.autograd.Function` (`CudaQAngleCircuitFunction`) was hand-built — `forward` calls `cudaq.observe` once per batch sample across all 6 `PauliZ` observables; `backward` calls `cudaq.gradients.ParameterShift.compute()` per sample — wrapped as a drop-in `CudaQAngleEncodingLayer(torch.nn.Module)` matching the project's real `HybridQuantumHead` structure.
- **Environment isolation**: a CPU-only `torch==2.15.0+cpu` was installed into the isolated `experiments/cudaq/.venv`; the main project venv (`torch==2.14.0+cu130`, `pennylane==0.45.1`, `qiskit==2.6.2`) was never touched, re-verified unchanged after every phase.

## III.3 Environment and Installation Findings

| Component | Value |
|---|---|
| CPU | Intel Core i7-14700K (20 cores / 28 threads) |
| GPU | NVIDIA GeForce RTX 5060 Ti, 16,311 MiB VRAM, compute capability 12.0 (Blackwell) |
| Driver / CUDA (driver-reported) | 580.167.08 / CUDA 13.0 |
| CUDA toolkit (`nvcc`) | 12.8 |
| OS / Python | Ubuntu 24.04.3 LTS / Python 3.12.3 |
| `cudaq` resolved version | 0.17.0 (`cuda-quantum-cu12` binary distribution; 27-package dependency closure incl. `custatevec-cu12 1.15.1`, `cutensornet-cu12 2.14.0`) |

No installation blocker was found. The single largest open risk — whether the `nvidia` target would support this machine's Blackwell GPU (compute capability 12.0) at all — resolved cleanly: a Bell-state circuit executed correctly on both targets, and an independent GPU-memory sanity check (26-qubit GHZ circuit, externally sampled via `nvidia-smi`) confirmed genuine GPU memory allocation (~580→757 MiB), ruling out a silent CPU fallback.

## III.4 Numerical Validation Results

Across 20 random test cases × 3 circuits × 2 CUDA-Q targets, compared against the unmodified PennyLane reference (exact statevector, no shot noise), at tolerance 1×10⁻⁶:

| Circuit | Target | Max abs. diff | Mean abs. diff | Status |
|---|---|---:|---:|---|
| Angle | `qpp-cpu` | 7.27e-08 | 1.68e-08 | PASS |
| Angle | `nvidia` | 2.37e-07 | 5.03e-08 | PASS |
| Amplitude (3q) | `qpp-cpu` | 1.17e-07 | 3.57e-08 | PASS |
| Amplitude (3q) | `nvidia` | 2.43e-07 | 9.08e-08 | PASS |
| Controlled amplitude (6q) | `qpp-cpu` | 6.53e-08 | 1.53e-08 | PASS |
| Controlled amplitude (6q) | `nvidia` | 3.11e-07 | 4.73e-08 | PASS |

All six combinations pass, at least three orders of magnitude below tolerance. Two genuine implementation differences were discovered and corrected: (1) PennyLane's `Rot(φ,θ,ω)` had to be decomposed to CUDA-Q's native gates as `RZ(φ)→RY(θ)→RZ(ω)` (verified to 2.2e-16); (2) PennyLane and CUDA-Q use **opposite bit-endianness** for amplitude state preparation — left uncorrected, this would silently prepare a bit-reversed, physically different state; it was corrected with an explicit bit-reversal permutation and verified against all computational basis vectors.

## III.5 Performance Benchmark Results

Forward-pass throughput (circuit executions/second) at batch=256:

| Backend / config | Angle encoding (6q) | Native amplitude (3q) |
|---|---:|---:|
| PennyLane `default.qubit`+backprop (**real project config**) | **38,681/s** | **114,298/s** |
| PennyLane `lightning.gpu`+adjoint (secondary; real config fails outright) | 93.5/s | 173.9/s |
| CUDA-Q `qpp-cpu` | 21.8/s | 15.9/s |
| CUDA-Q `nvidia` | 1,064.2/s | 523.7/s |

**Key findings:**

- CUDA-Q 0.17.0 has **no native batch broadcasting** — passing a `list[list[float]]` to `cudaq.observe` raises `RuntimeError`. Every CUDA-Q "batch" measurement is a serial Python loop, while PennyLane's `default.qubit`+backprop batches natively via tensor broadcasting. This single structural asymmetry is identified as the primary driver of the entire performance gap.
- At batch=256, PennyLane beats CUDA-Q `nvidia` by **~36× (angle) to ~220× (amplitude)**, and `qpp-cpu` by up to **~1,775×**.
- At batch=1 the comparison is close/mixed (confirming batching, not per-call overhead, drives the headline result).
- `lightning.qubit`/`lightning.gpu` **fail outright** with the project's real `backprop` method — they could only be benchmarked under the secondary `adjoint` method, so there is no "real" PennyLane-GPU baseline in the first place.
- **GPU utilization never exceeds ~10%** (CUDA-Q `nvidia`) or **~36% peak** (`lightning.gpu`) at any batch size — these 3–6 qubit circuits are far too small to occupy a modern GPU meaningfully.

## III.6 Gradient Bridge Validation Results

CUDA-Q's only gradient path, `cudaq.gradients.ParameterShift`, costs exactly **2 circuit evaluations per parameter** (84 evaluations for the 42-parameter angle circuit). The custom bridge was validated three ways, all passing:

| Check | Result |
|---|---|
| Finite-difference (`torch.autograd.gradcheck`, double precision) | PASSED |
| Cross-framework agreement vs. PennyLane | PASSED — max abs. diff: expvals 1.06e-7, grad-wrt-angles 1.10e-7, grad-wrt-weights 3.15e-7 (tolerance 1e-5) |
| `nvidia`-target genuine execution | Confirmed — matches `qpp-cpu` to 3.2e-7; 761 MiB GPU memory allocated |

## III.7 Predictive Experiment Protocol and Results

A feasibility pilot measured (not extrapolated) the cost of one real training step through the autograd bridge, using real frozen GraphSAGE embeddings, real primary split, and the project's real `Adam`/loss/batch-size=2048 configuration:

| Run | Target | Batch | Result |
|---|---|---|---|
| 1 | `nvidia` | 2,048 (real production batch size) | **159.8s for one training step** (172,032 backward circuit evaluations) |
| 2 | `nvidia` | 16, 5 steps | ~1.25s/step; loss 0.724→0.704, no NaN/Inf |
| 3 | `qpp-cpu` | 16, 3 steps | ~1.17s/step — comparable to `nvidia` at this batch size |

Extrapolating only step/epoch counts from this measured cost: CUDA-Q `nvidia` would need **~20.0–44.4 hours per seed per architecture**, versus PennyLane's actually-measured **26.4 seconds for the entire 450-step run** — a **~2,700×–6,050× slowdown**. Consequently, full 30-seed CUDA-Q training and CUDA-Q-optimized configuration search were **not run** — correctly skipped per the project's feasibility-gate rule, since that would have cost 20–44 GPU-hours per cell for a result PennyLane already had.

**Statistical comparison** (PennyLane arms only, n=30, test-split PR-AUC means, adding specificity/MCC):

| Architecture | Angle | Amplitude | Best metric (amplitude) |
|---|---:|---:|---|
| GraphSAGE | 0.825 | 0.860 | MCC 0.677, Brier 0.118 |
| GAT | 0.848 | **0.889** | MCC 0.745, Brier 0.107 — **best configuration project-wide** |
| GCN | 0.754 | 0.827 | MCC 0.679, Brier 0.121 |

Amplitude beat angle on every architecture/metric; after Holm correction, only the GCN encoding effect (p=0.007→0.022, d=0.528) and GAT-vs-GCN architecture effect (p=0.005/0.008→0.029/0.042) survived at α=0.05. GraphSAGE was statistically indistinguishable from either GAT or GCN at n=30 after correction.

## III.8 Final Verdict

**CUDA-Q 0.17.0 was evaluated and rejected as a training/execution backend — not adopted, not adopted-with-caveats.**

- **Correctness is not the issue**: numerically equivalent to PennyLane at every level tested (≤3.1e-7 deviation on outputs and gradients), and genuinely executes on the Blackwell GPU (not a silent CPU fallback).
- **Computational cost is decisively prohibitive**, for two structural, API-level reasons: no native batch-argument broadcasting, and no PyTorch-autograd-integrated exact gradient (only parameter-shift, at 2×n_params evaluations per sample). Together these produced a measured end-to-end training slowdown of **~2,700×–6,050×**, and inference slowdowns of 36×–1,775× depending on backend/batch size.
- **Recommendation**: retain PennyLane `default.qubit`+`backprop` as the sole production backend, unchanged. No quantum-advantage or GPU-advantage claim is made anywhere; the evidence consistently points the opposite way.

---

# PART IV — qBraid Integration: Capability Audit, Validation, and Final Verdict

## IV.1 What qBraid Is and Why It Was Evaluated

qBraid is a cloud quantum-computing platform — structurally "the same kind of thing as Qiskit Runtime or the AWS Braket SDK": every execution path, including qBraid's own simulators, goes through a remote pipeline (**Transpile → Transform → Validate → Prepare → Submit (HTTPS POST)** → poll/await → `Result`). It was evaluated as a possible execution/training backend for the project's existing hybrid QGNN circuits, as a sequel investigation to the already-completed CUDA-Q evaluation, to see whether a cloud platform could out-perform the local PennyLane path or offer capabilities (real QPU access, remote GPU, multi-vendor transpilation) worth adopting. The qBraid SDK (v0.13.0 at audit time) supports 22 circuit formats and reaches 13 provider classes (Braket, AQT, Azure, IBM, IonQ, OQC, Pasqal, Quantinuum, Rigetti, and others) — all 13 submit jobs to a remote vendor or cloud; there is no documented local, zero-network execution path anywhere in the SDK.

## IV.2 Phase A — Repository Audit Findings

Pure inspection, no package installed, no code changed. Identified the correct circuits to port (6-qubit angle, 3-qubit amplitude, from `quantum_encoding/circuit_builder.py`), distinct from an older superseded v1–v3 implementation and a third "basis encoding" variant kept explicitly out of scope (documented gradient dead zone).

| Property | Angle encoding | Amplitude encoding |
|---|---:|---:|
| Qubits | 6 | 3 |
| Encoding gate | `AngleEmbedding` (RY) | `AmplitudeEmbedding` (L2-normalized, padded to 8) |
| Ansatz | `StronglyEntanglingLayers`, 2 layers | same, 2 layers |
| Ansatz parameters | 36 | 18 |
| Total trainable parameters | 817 | 796 |

The benchmark to beat: a real 45-epoch (~450 optimizer steps) primary run completes in **26.4 seconds total** on PennyLane CPU. Phase A's recommendation: GO for Phase B, no blockers found.

## IV.3 Phase B — qBraid Capability Audit

Desk research against official documentation and PyPI metadata. Headline finding: **qBraid-SDK has no differentiation capability of any kind** — no native PyTorch/JAX/TensorFlow integration (confirmed across all 20 optional-extra dependency lists), no parameter-shift module, no adjoint method, no backprop-through-statevector path. Every documented result type is shot-based counts; there is no `.expval()` or exposed statevector API anywhere in the public SDK, even on internally-exact simulators.

| Capability | Finding |
|---|---|
| Expectation values (direct) | Not available — counts only |
| Local CPU/GPU simulator | None — every backend is remote |
| `qbraid:qbraid:sim:qir-sv` | Free CPU state-vector sim, 30 qubits, cloud-hosted |
| `qbraid:qbraid:sim:gpu-sv` | Remote GPU exact state-vector sim, 35 qubits, on qBraid's own GH200 cluster (not the project's local GPU) |
| Native batching | Only sequential-within-one-job on the two GPU simulators |
| Differentiation (any form) | **None** |
| Account/billing | API key required; free CPU sim capped at 100–500 jobs/day; GPU sims have 25–125/day free then $0.05/min |

Conclusion, stated as a falsifiable prediction for later phases: on every axis relevant to training feasibility, qBraid looked at least as unfavorable as CUDA-Q, and strictly worse on two (no gradient API; execution always remote).

## IV.4 Phase C — Environment Report

An isolated venv was created with `qbraid[qiskit]` installed (`qbraid` 0.13.0, `qbraid-core` 0.6.56, `qiskit` 2.6.2). Hardware was re-confirmed unchanged from the CUDA-Q investigation. Two corrections from live inspection: (1) the SDK's format registry is populated only by installed extras (8 formats available with just `qiskit` installed, not the full 22); (2) `QbraidProvider()` constructs successfully with no API key present — credential validation happens lazily at the first real API call. No qBraid account was created by the agent (consistent with the project's rule against creating accounts on the user's behalf); the user handled that step.

## IV.5 Phase D — Circuit Validation (Numerical Equivalence)

**Offline** (Qiskit `Statevector`, exact, no network): the same amplitude-encoding endianness issue found in the CUDA-Q work reappeared and was corrected the same way.

| Circuit | Variant | Max abs. diff vs. PennyLane | Status |
|---|---|---:|---|
| Angle (6 qubits) | as constructed | 7.273e-08 | PASS |
| Amplitude (3 qubits) | no endianness correction | 1.527 | FAIL |
| Amplitude (3 qubits) | bit-reversed | 1.170e-07 | PASS |

**Cloud execution** (real account, real API key, never shared or committed): all 60 real jobs succeeded with zero errors. Discovered experimentally: `qir-sv` has `batch_job_support: false`, and the hard shot cap is **2,000 shots/job** (a request for 20,000 was rejected outright).

| Circuit | Variant | Max abs. diff vs. exact | Max deviation (σ≈0.0224) | Within 3σ |
|---|---|---:|---:|---:|
| Angle | as constructed | 0.0673 | 3.01σ | 99.2% |
| Amplitude | uncorrected | 1.5507 | 69.35σ | 18.3% |
| Amplitude | bit-reversed | 0.0659 | 2.95σ | 100.0% |

Both circuits execute correctly on real qBraid hardware once the endianness fix is applied. Timing, recorded as a by-product: **~4.1–4.3 seconds per circuit, end-to-end** — already orders of magnitude slower than PennyLane's entire training run (26.4s for all 450 steps).

## IV.6 Phase E — Performance Benchmark

Budget-constrained (62/100 free daily `qir-sv` jobs already used by Phase D); 18 new CPU-sim jobs and 5 new GPU-sim jobs were run.

| Circuit | Backend | Batch=1 | 256 | 2048 |
|---|---|---:|---:|---:|
| Angle | PennyLane `default.qubit`+backprop | 249/s | 38,680/s | 125,751/s |
| Amplitude | PennyLane `default.qubit`+backprop | 480/s | 114,298/s | 508,509/s |

qBraid `qir-sv` (measured): per-job rate varied 3.4×–3.9× between two measurement sessions on the same day/account/circuits (14–16s/job vs. 4–16s/job) — direct evidence that remote network/queue variability, not computation, dominates. Modeled (not measured) cost at batch=2048: **2.3–9.2 hours**, versus PennyLane's sub-second equivalent. qBraid `gpu-sv` (measured): native batching reduced per-circuit time from 13.41s to 9.15s (~32% improvement) — real batching, but amortizing only submission overhead, not compute. Headline: at every batch size measured, **PennyLane is 4–5 orders of magnitude faster** than any qBraid backend.

## IV.7 Phase F — Gradient Validation

A hand-built parameter-shift bridge was tested on 2 of the circuit's 42 angle-encoding parameters. PennyLane's exact gradient and an independent finite-difference check agreed to 4 decimal places. qBraid's real shot-based estimates:

| Parameter | Device | Deviation vs. exact | Shot-noise σ |
|---|---|---:|---:|
| `weights[0,0,0]` | `qir-sv` (CPU) | −0.0771 | 1.14σ |
| `input_angle[0]` | `qir-sv` (CPU) | +0.0768 | 1.14σ |
| `weights[0,0,0]` | `gpu-sv` (GPU) | +0.0551 | 0.82σ |

All deviations fall within the statistical signature of pure shot noise — gradients are numerically correct, just extremely slow and noisy. Measured: ~27.6s for one parameter's 2-shift evaluation pair. Extrapolated to the real configuration (batch=2048, 42 parameters, one optimizer step = 174,080 circuit evaluations):

| Backend | Cost for ONE optimizer step |
|---|---:|
| PennyLane `default.qubit`+backprop | 26.4s — for the **entire 450-step run** |
| CUDA-Q `nvidia` (already rejected) | 159.8s (measured) |
| qBraid `qir-sv` (extrapolated) | **~653–909 hours (27–38 days)** |

qBraid's extrapolated per-step cost is roughly **15,000–20,000× worse** than CUDA-Q's already-rejected number. Phase F's recommendation was a decisive NO-GO for the planned real QGNN training pilot, which was accordingly never run.

## IV.8 Final Verdict

**Rejected as a training backend.** qBraid cannot support practical gradient-based training of this project's QGNN. Root causes are structural to the platform, not configuration choices: every circuit evaluation is an independent, unbatchable (on the free device) network round trip with unstable latency (4–24 seconds, varying up to 4–6× across sessions on the same day/account/circuits); the platform has zero native differentiation capability, requiring a fully custom parameter-shift bridge that is itself ~15,000–20,000× more expensive than the already-rejected CUDA-Q approach.

The evaluation explicitly classifies this as **"Outcome C — good remote GPU simulator, poor workload economics,"** not "no meaningful advantage": qBraid is judged a genuine, well-engineered platform (real GH200 GPU access, working native batch submission, clean multi-framework transpilation, numerically correct execution) that is simply the wrong tool for circuits this small (3–6 qubits) and workloads this batch-heavy (2,048 samples/step). Recommendation: retain PennyLane `default.qubit`+backprop as the sole training framework; revisit qBraid only if circuits grow to tens of qubits or for later real-hardware validation. Total cost of the entire investigation: **$0** (~90 jobs across Phases D–F, all within free daily allowances). No quantum or GPU computational-advantage claim is made anywhere.

---

# PART V — Cross-Cutting Results Interpretation

This section synthesizes the four workstreams into a single narrative, since no individual part answers the project's overall research question alone.

### V.1 Does the quantum model help predict supply-chain disruption?

**Not end-to-end, on this benchmark, at this scale.** Across every direct classical-vs-quantum comparison in the v4-family (the project's primary architecture-search line), classical GraphSAGE is at parity on the primary split and wins outright, with tight variance, on the severity/OOD split — the harder, arguably more decision-relevant condition. Classical is also consistently and substantially better calibrated (ECE 2.7×–3.7× lower), which matters more than raw PR-AUC for a risk-prioritization use case, since a miscalibrated quantum head's probabilities are not usable as risk scores without post-hoc correction (Part I.3.5/II.3.1).

**But there is a real, narrower representational finding.** The statistically powered research-validation line (n=30, Holm-corrected) shows amplitude encoding produces embeddings that are more separable and more robust to perturbation than matched-capacity classical controls, for all three GNN encoders, with moderate-to-large effect sizes. This is a finding about *representation quality*, not end-to-end predictive superiority — amplitude does not reliably beat angle encoding, and the v4-family's larger ablation search (230+ runs) found no configuration that converts this representational edge into a reproducible, seed-robust predictive edge over classical GraphSAGE. The two lines of evidence operate at different qubit counts, bottleneck designs, and sample sizes, and should be read as complementary rather than contradictory: one says "quantum representations have a measurable, specific property"; the other says "that property hasn't yet translated into beating the classical baseline on the task that matters."

### V.2 Is the quantum pipeline practically trainable at any meaningful scale?

**Not yet, on any backend evaluated.** The project's actual production configuration — PennyLane `default.qubit` with exact backprop differentiation, on CPU — is not a baseline being outperformed by acceleration; it is the *fastest option found*, by 1–5 orders of magnitude, against every alternative tested. This is a structural finding, not a tuning gap: CUDA-Q's and qBraid's slowness both trace to the same root cause from different angles — neither platform was built with small-circuit, large-batch, gradient-based training as a first-class use case. CUDA-Q lacks batch broadcasting and an autograd-integrated gradient; qBraid lacks any gradient mechanism and pays a network round trip per circuit. Both gaps are specific to the tools' current maturity (CUDA-Q 0.17.0; qBraid SDK 0.13.0), not to quantum simulation in principle, and both evaluations say so explicitly rather than concluding "quantum is slow."

### V.3 What does the benchmark itself teach, independent of classical-vs-quantum?

The SCM benchmark's most load-bearing finding is architecture-agnostic: **every model tested — GraphSAGE, GAT, GCN, and every QGNN variant — detects disruptions only after they are already underway**, because the event engine's step-function disruption profile leaves no leading indicator in the operational data before an event starts. This is not a modeling failure; it is a property of the benchmark's current event-generation design, now documented and checked by default for every future model. Separately, the two independently-generated dataset instances (seed43, seed44) disagree sharply on absolute performance and on which classical encoder "wins," while agreeing on the fresh-onset failure — a useful illustration of which findings in this report are dataset-instance-specific versus structurally robust.

### V.4 How should "rigor over headline numbers" be read across this project?

Consistently. Every workstream reports negative/null results as prominently as positive ones: the GraphSAGE/GAT/GCN ranking does not survive correction at n=5; the v4 QGNN's "quantum recall" artifact was caught as a calibration collapse before being reported as a finding; temporal generalization for amplitude encoding is explicitly labeled inconclusive rather than rounded up; and both backend evaluations state a falsifiable, reversible condition for their own rejection ("if CUDA-Q adds native batching..."). The project's standing practice of a 2-seed pilot followed by a 5-seed (or n=30) confirmation — which on at least one occasion (QGNN-v4 Stage 4 identity-like initialization) overturned an apparently promising pilot result — is the clearest structural safeguard against overclaiming in the whole body of work, and should be continued for any future extension.

---

# PART VI — Consolidated Limitations

| # | Limitation | Scope |
|---|---|---|
| 1 | Single synthetic benchmark family (2 seed instances); no real-world validation dataset found | All workstreams |
| 2 | Standard protocol uses 5 seeds, underpowered for observed effect sizes (confirmed by power simulation and jackknife sign-flips) | Classical pipeline, v4 QGNN |
| 3 | Fresh-onset detection is architecturally impossible given the event engine's step-function design, not a model deficiency | All predictive models |
| 4 | Dataset-instance-specific findings (absolute performance, encoder ranking) must not be read as general claims | Classical pipeline |
| 5 | Qubit-count/ansatz comparisons carry parameter-count confounds | QGNN v4 |
| 6 | Fixed 0.5 decision threshold destabilizes point metrics for poorly-calibrated seeds (PR-AUC adopted to mitigate) | QGNN v4 |
| 7 | All quantum results are noiseless classical simulation at 3–8 qubits — no physical hardware, no decoherence, no finite-shot error (except where qBraid's real cloud shots are explicitly noted) | QGNN, CUDA-Q, qBraid |
| 8 | Encoders are always frozen before head training — no joint encoder-head training tested | QGNN v4 |
| 9 | Temporal-generalization check for amplitude encoding is explicitly underpowered and inconclusive | QGNN research-validation |
| 10 | Backend rejections (CUDA-Q, qBraid) are version-specific (CUDA-Q 0.17.0, qBraid SDK 0.13.0) and could be revisited if native batching or gradient support is added upstream | CUDA-Q, qBraid |

---

# PART VII — Conclusions and Recommendations for Future Work

1. **Adopt the classical GraphSAGE/GAT pipeline as the production risk model.** GAT is the strongest, best-calibrated single model found; GraphSAGE remains the most statistically re-verified reference. Neither should be reported as definitively "better" without a higher-powered (n≥30) re-run.
2. **Treat the amplitude-encoding representational finding as a direction for future architecture work, not a deployable result.** It justifies continuing to explore amplitude-style bottlenecks in future QGNN iterations, specifically targeting whether representation quality can be converted into end-to-end gain — but does not justify replacing the classical head today.
3. **Do not pursue CUDA-Q or qBraid as training backends under their current SDK versions.** Revisit only if upstream releases add native batch broadcasting (CUDA-Q) or any differentiation capability (qBraid); until then, PennyLane `default.qubit`+backprop remains the correct choice for circuits this small.
4. **Prioritize benchmark-engine work over further model search**, if the goal is genuine early-warning capability: the fresh-onset failure is the single highest-leverage open problem in the project, and no model change can fix it while the event engine's step-function disruption profile remains unchanged. A graded/ramping disruption-onset model would be the natural next benchmark-generator phase.
5. **Expand statistical power before drawing further classical-vs-quantum conclusions.** The project's own strongest results (n=30 lines) are also its most trustworthy; future comparisons should default to n≥30 with Holm correction rather than the 5-seed convention used for exploratory architecture search.
6. **Generate additional independent dataset instances** before treating any dataset-instance-specific finding (absolute performance, encoder ranking, cross-dataset transfer) as representative, given how sharply seed43 and seed44 disagree.

---

# Appendix A — Source Document Index

**Classical pipeline:** `README.md`; `docs/phases/SCM_DATASET_GENERATION_PLAN.md`, `DATASET_DESIGN_REVIEW.md`, `CLASSICAL_GRAPHSAGE_IMPLEMENTATION_PLAN.md`, `GRAPH_SAGE_IMPROVEMENT_PLAN.md`, `GRAPHSAGE_NEXT_PHASE_SPEC.md`, `GAT_GCN_EXTENSION_PLAN.md`; `docs/results/GRAPHSAGE_*.md`, `GAT_GCN_FINAL_RESULTS.md`, `PHASE_01`–`PHASE_15_*.md` (SIGNOFF/TEST_REPORT/EXPERIMENT_REPORT variants), `WORK_SUMMARY.md`.

**QGNN pipeline:** `docs/phases/QGNN_V4_PHASE3_SETUP.md`, `QGNN_V4_PHASE4_PLAN.md`; `docs/results/QGNN_IMPLEMENTATION_AND_BENCHMARK.md`, `QGNN_V2_*.md`, `QGNN_V3_ARCHITECTURE_BENCHMARK.md`, `QGNN_V4_PHASE1`–`PHASE4_STAGE5_*.md`, `QGNN_V4_CLASSICAL_BASELINE.md`, `QGNN_V4_BENCHMARK.md`, `QGNN_V4_QUANTUM_ENCODING_RESULTS.md`, `QGNN_V4_REPRODUCIBILITY_CHECKLIST.md`, `QGNN_V4_LIMITATIONS.md`, `QGNN_V4_THESIS_RESULTS_CHAPTER.md`, `QGNN_V4_THESIS_DISCUSSION.md`, `QGNN_V4_FINAL_RESEARCH_SUMMARY.md`, `QGNN_FINAL_BENCHMARK.md`, `QUANTUM_ENCODING_*.md`; the full `docs/results/qgnn_research_validation/` directory (master summary, final validation report, statistical/representation/temporal analyses, CSVs); top-level `QGNN_V4_MASTER_RESULTS.csv` and `final_tables/*.csv`.

**CUDA-Q integration:** `docs/cudaq/ENVIRONMENT_AUDIT.md`, `INSTALLATION_GUIDE.md`, `PHASE2_VALIDATION.md`, `CIRCUIT_IMPLEMENTATION.md`, `NUMERICAL_VALIDATION.md`, `PERFORMANCE_BENCHMARK.md`, `QGNN_INTEGRATION.md`, `FINAL_COMPARISON.md`, `GRADIENT_BRIDGE_VALIDATION.md`, `PREDICTIVE_EXPERIMENT_PROTOCOL.md`, `PREDICTIVE_PERFORMANCE_RESULTS.md`, `STATISTICAL_COMPARISON.md`, `FINAL_PREDICTIVE_EVALUATION.md`.

**qBraid integration:** `docs/qbraid/PHASE_A_REPOSITORY_AUDIT.md`, `PHASE_B_QBRAID_CAPABILITY_AUDIT.md`, `PHASE_C_ENVIRONMENT_REPORT.md`, `PHASE_D_CIRCUIT_VALIDATION.md`, `PHASE_E_PERFORMANCE_BENCHMARK.md`, `PHASE_F_GRADIENT_VALIDATION.md`, `FINAL_QBRAID_EVALUATION.md`.

---

*This report was assembled from the project's own signed-off phase reports, experiment reports, and master results tables as of 2026-11-25 (branch `cudaq-integration`). Figures are quoted as reported in source documents; where sources disclose data quality caveats (discredited runs, underpowered checks, pilot-vs-confirmed results), those caveats are preserved rather than smoothed over.*
