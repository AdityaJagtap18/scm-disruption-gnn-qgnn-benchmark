# 13 — Complete Data Flow & Provenance Audit

**Scope:** Tracing every artifact transition from Data Acquisition through SME Decision Support, verifying IDs, serialization formats, provenance metadata, and broken handoffs.

---

## 1. End-to-End Data & Artifact Flow Diagram

```mermaid
flowchart TD
    A["1. Raw Public Data\n(data/raw/{wgi,inform,nist})"] -->|"download_real_data.py\ncalibrate.py"| B["2. Calibration Tables\n(data/processed/region_risk_calibration.csv)"]
    B -->|"generate_topology.py\ngenerate_normal.py"| C["3. Synthetic Graph + Ops\n(graph/{nodes,edges}.csv, operations/*.csv)"]
    C -->|"generate_black_swan.py"| D["4. Events & Labels\n(events/*.csv, labels/*.csv)"]
    D -->|"validate_dataset.py"| E["5. Validation Reports\n(validation/*_report.json)"]
    D -->|"build_benchmark.py"| F["6. Benchmark Package\n(splits/*.csv, feature_audit.csv,\nbenchmark_manifest.json)"]
    F -->|"pipeline.py::prepare()\n[IN-MEMORY]"| G["7. Preprocessed HeteroData\n(FeaturePreprocessor JSON +\nHeteroGraphSnapshotBuilder)"]
    G -->|"train.py + evaluate.py"| H["8. Trained Classical GNN\n(model.pt, metrics.json,\npredictions.csv, ranking.csv)"]
    H -.->|"GAP: No persisted\nEmbeddingArtifact"| I["9. Frozen 128-D Embeddings\n(extract_supplier_embeddings [IN RAM])"]
    I -->|"quantum/ + quantum_encoding/"| J["10. Quantum Projection + Encoding\n(Linear(128,6) -> Angle/Amp/Basis)"]
    J -->|"PennyLane default.qubit"| K["11. Variational Circuit + PauliZ\n(StronglyEntanglingLayers -> expval)"]
    K -->|"Linear(n_qubits,1)"| L["12. Hybrid QGNN Prediction\n(model.pt, metrics.json, predictions.csv)"]
    H -.->|"GAP: No Inference API\nor DB Persistence"| M["13. SME Control Tower\n& Supplier Risk UI [MOCK ONLY]"]
    L -.->|"GAP: No Inference API"| M
    C -.->|"GAP: No Scenario Sim API"| N["14. SME Scenario Simulation\n& Action Center [MOCK ONLY]"]
```

---

## 2. Transition-by-Transition Audit

| Transition | Source → Destination | Input Artifact | Output Artifact | Serialization | ID / Provenance Continuity | Status |
|---|---|---|---|---|---|---|
| **1 → 2** | `real_data/loader.py` → `calibrator.py` | Raw WGI JSON, INFORM `.xlsx`, NIST `.xml`/`.csv` | `region_risk_calibration.csv`, `nist_structural_stats.json` | CSV / JSON + `provenance.json` | ISO3 country keys; `real_data/provenance.json` | `IMPLEMENTED_AND_WORKING` |
| **2 → 3** | `generator/topology.py` → `simulation/engine.py` | `GeneratorConfig` + optional calibration CSV | `SupplyChainGraph` + `OperationsResult` | CSV (`graph/`, `operations/`) + `metadata/` | `dataset_id`, `seed`, `config_hash`, `git_commit`, node IDs (`supplier_0..299`, etc.) | `IMPLEMENTED_AND_WORKING` |
| **3 → 4 → 5** | `events/` → `labels/` → `validation/` | `SupplyChainGraph`, `OperationsResult` | `events/*.csv`, `labels/*.csv`, `validation/*.json` | CSV / JSON | `event_id`, `supplier_id`, `plant_id`, `material_id`, `product_id` | `IMPLEMENTED_AND_WORKING` |
| **4 → 6** | `scripts/build_benchmark.py` | `data/generated/<id>` | `data/benchmark/<id>` + `splits/*.csv` + `feature_audit.csv` | CSV / JSON | `benchmark_manifest.json` lists `dataset_id`, counts | `IMPLEMENTED_AND_WORKING` |
| **6 → 7** | `modeling/data.py` → `features.py` → `preprocessing.py` → `hetero_graph.py` | Benchmark dir | `PreparedData` (in RAM) + `preprocessing/*.json` | JSON (preprocessor) + RAM tensors | `dataset_id`, natural-sorted node IDs | `IMPLEMENTED_AND_WORKING` |
| **7 → 8** | `modeling/train.py` → `evaluate.py` | `PreparedData` | `model.pt`, `metrics.json`, `predictions.csv`, `supplier_risk_ranking.csv`, `run_metadata.json` | PyTorch `.pt`, CSV, JSON, PNG | Timestamped `<run_id>` dir; links `dataset_id`, `seed`, `config_hash` | `IMPLEMENTED_AND_WORKING` |
| **8 → 9** | `graph_embedding_reduction.py` | `experiments/classical_gnn/<run_id>/model.pt` | `(supplier_id, time)` 128-D DataFrame | **None (in-memory only)** | **BROKEN HANDOFF:** No `embedding_id`, no file persistence, no provenance manifest | `MISSING` |
| **9 → 10 → 11 → 12** | `quantum/` & `quantum_encoding/` | In-memory 128-D embeddings | Quantum `model.pt`, `metrics.json`, `circuit_metrics/*.json`, `transpilation/*.json` | PyTorch `.pt`, JSON, CSV | `run_metadata.json` logs `encoder_checkpoint_dir`, **but `config.yaml` omits `quantum_v4` / `quantum_encoding` config** | `REQUIRES_REFACTORING` |
| **8/12 → 13** | `predictions.csv` / `model.pt` → SME UI | Trained checkpoints | SME Risk, Explainability, Graph Propagation, Scenario Impact | **None (mock JS only)** | **BROKEN HANDOFF:** No `prediction_id`, no live inference API, no Neo4j/DB sync | `MISSING` |

---

## 3. Canonical ID & Provenance Gaps

To achieve strict cross-persona traceability in the production app, every artifact must carry explicit database IDs across the chain:
`DataSource.id` → `DatasetVersion.id` (`schemaVersion`, `configHash`, `seed`) → `ExperimentGroup.id` / `SeedRun.id` → `RegisteredModel.id` → `EmbeddingArtifact.id` → `CircuitConfig.id` / `CircuitVersion.id` → `Execution.id` → `PredictionRun.id` → `Recommendation.id` / `AuditEvent.id`. Currently, **only `dataset_id` (directory name) and `run_id` (timestamp folder name) exist**.
