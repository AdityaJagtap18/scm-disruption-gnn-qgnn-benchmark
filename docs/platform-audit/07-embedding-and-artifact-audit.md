# 07 — Embedding & Artifact Handoff Audit

**Modules Audited:** `src/scm_dataset/modeling/graph_embedding_reduction.py`, `src/scm_dataset/modeling/quantum/model.py`, `src/scm_dataset/modeling/qgnn_v2.py`, `src/scm_dataset/modeling/qgnn_research_validation/representation_extraction.py`, `scripts/run_qgnn_v4_experiment.py`, `scripts/run_quantum_encoding_experiment.py`, `scripts/_analysis_common.py`.

---

## 1. Graph Embedding Pipeline Trace

In the active research architecture (QGNN-v4 and Quantum Encoding v1), embeddings flow as follows:

1. **Checkpoint Discovery (`scripts/_analysis_common.py::find_latest_encoder_checkpoint`):** Scans `experiments/classical_gnn/` by directory name pattern (`*_{model_tag}_seed{N}`) and picks the lexicographically latest timestamped folder.
2. **Input Reconstruction (`graph_embedding_reduction.py::prepare_frozen_encoder_input`):** Loads the encoder's `config.yaml`, loads `data/benchmark/<dataset_id>`, and loads the encoder's saved `preprocessing/*.json` (`FeaturePreprocessor.load`) without refitting.
3. **Frozen Encoder Load (`load_frozen_encoder`):** Instantiates `HeteroGraphSAGE` / `HeteroGAT` / `HeteroGCN` (`hidden_dim=128`), loads `model.pt` onto CPU, calls `model.eval()`, and sets `p.requires_grad_(False)` + `p.grad = None`.
4. **Embedding Extraction (`extract_supplier_embeddings`):** Loops over `all_times` under `torch.no_grad()`, builds `HeteroData` snapshot `t`, runs `model.encode(data.x_dict, data.edge_index_dict)["supplier"]`, and returns an **in-memory `(supplier_id, time)`-indexed pandas DataFrame** with 128 columns (`emb_0..emb_127`).
5. **Downstream Consumption:**
   - **QGNN-v2 (`qgnn_v2.py`):** Fits train-only `PCASupplierReducer` to reduce 128-D → `n_components` (e.g., 8-D) in RAM.
   - **QGNN-v4 / Quantum Encoding (`quantum/model.py::build_v4_prepared`):** Wraps raw 128-D DataFrame directly into `V2PreparedData` in RAM; the trainable `Linear(128, 6)` layer inside `HybridQuantumHead` / `QuantumEncodingHead` performs learned projection.

---

## 2. Detailed Embedding Assessment

| Audit Dimension | Current Reality | Status |
|---|---|---|
| Which GNNs generate embeddings? | `HeteroGraphSAGE`, `HeteroGAT`, `HeteroGCN` via `.encode()` | `IMPLEMENTED_AND_WORKING` |
| Embedding dimensionality | `128` (`hidden_dim=128` in `configs/*.yaml`). *(Note: UI prototype `ds-data.js`/`qe-data.js` shows `64`-dim.)* | `IMPLEMENTED_AND_WORKING` |
| Are embeddings frozen? | Yes — `requires_grad_(False)`, `eval()`, `torch.no_grad()`. Verified by assertions and tests. | `IMPLEMENTED_AND_WORKING` |
| Are embeddings cached or serialized to disk? | **No.** Re-extracted from scratch in memory on every `run_qgnn_v4_experiment.py` / `run_quantum_encoding_experiment.py` execution. | `MISSING` |
| Are embeddings versioned as standalone artifacts? | **No.** No `EmbeddingArtifact` ID, no storage file (`.pt`/Parquet), no publish action from DS to QE. | `MISSING` |
| Mapping to graph node IDs | Yes — DataFrame is indexed by `(supplier_id, time)` aligned to `snapshot_builder.supplier_id_order()`. | `IMPLEMENTED_AND_WORKING` |
| Provenance retention | Recorded only indirectly in the *downstream* quantum run's `run_metadata.json` (`extra_metadata`: `encoder_checkpoint_dir`), **not** on an embedding artifact itself. | `PARTIALLY_IMPLEMENTED` |

---

## 3. Critical Handoff Gap: Data Scientist → Quantum Engineer

In the UI prototype (`model-registry.html` → `embedding-studio.html`), the Data Scientist clicks **"Publish embeddings to Quantum Engineer"**, creating an `EmbeddingArtifact` (`id`, `sourceModelId`, `architecture`, `datasetVersionId`, `dim`, `publishedAt`, `stage`) that the Quantum Engineer selects in Embedding Configuration Studio and inspects per node.

In the real codebase:
- **No `publish_embeddings` command or serializer exists.**
- **No persisted `EmbeddingArtifact` store exists** (Parquet/HDF5/PyTorch tensor + JSON manifest).
- Every quantum script must be given `--encoder-experiments-dir` + `--encoder` + `--seeds` and re-run classical GNN `encode()` across all 89 timesteps before quantum training can even start.
- **Recommended reuse:** Wrap `graph_embedding_reduction.extract_supplier_embeddings()` in an explicit publisher service that writes `embeddings/<embedding_id>/embeddings.parquet` (or `.pt`) + `manifest.json` (recording `embedding_id`, `model_id`, `dataset_id`, `seed`, `dim`, `node_order`, `created_at`) and registers it in PostgreSQL.
