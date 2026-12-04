# 03 — Data Engineering & Data Pipeline Audit

**Modules Audited:** `src/scm_dataset/{schema,generator,operations,simulation,real_data,events,labels,validation,export,benchmark}/`, `src/scm_dataset/modeling/{features,preprocessing,hetero_graph}.py`, `scripts/{download_real_data,calibrate,generate_topology,generate_normal,generate_black_swan,validate_dataset,build_benchmark}.py`.

---

## 1. Data Acquisition (`src/scm_dataset/real_data/`, `scripts/download_real_data.py`)

| Capability | Status | Evidence & Details |
|---|---|---|
| Real dataset ingestion (WGI, INFORM, NIST) | `IMPLEMENTED_AND_WORKING` | `real_data/loader.py` (`load_wgi_indicator`, `load_inform_risk`), `real_data/mapper.py` (NIST XML/CSV structural stats). Data present in `data/raw/{wgi,inform,nist}` with `provenance.json`. Verified by `tests/test_real_data.py`. |
| Real region risk calibration | `IMPLEMENTED_AND_WORKING` | `real_data/calibrator.py` (`build_region_risk_table`, 191 countries) writes `data/processed/region_risk_calibration.csv`. Opt-in via `real_data.use_real_region_calibration` (default `False`). |
| Generic CSV / JSON / Parquet user upload & ingestion | `MISSING` | `export/csv.py` only loads/exports the fixed `scm_dataset` CSV directory layout. No generic upload parser, no Parquet support (`pyarrow`/`fastparquet` not in `pyproject.toml`), no schema inference for arbitrary files. |
| External REST API / DB source connectors | `MISSING` | UI `data-sources.html` shows PostgreSQL & REST API connectors; zero implementation in Python (`psycopg2` not installed). |

---

## 2. Synthetic Data Generation (`src/scm_dataset/generator/`, `simulation/`, `events/`, `labels/`)

### Capability Verification Against Checklist

| Requirement | Status | Code Evidence |
|---|---|---|
| Supplier generation | `IMPLEMENTED_AND_WORKING` | `generator/suppliers.py` (`generate_suppliers`, default 300, 17 attributes incl. `tier`, `capacity`, `reliability`, `financial_health`, `lead_time_mean`, exposures, `criticality`). |
| Manufacturer / Plant generation | `IMPLEMENTED_AND_WORKING` | `generator/plants.py` (`generate_plants`, default 50, 9 attributes incl. `production_capacity`, `utilization`, `resilience_score`). *(Note: named `Plant`, not `Manufacturer`.)* |
| Distributor / Retailer generation | `MISSING` | `scm_dataset` ontology (`schema/nodes.py`) models **6 node types**: `Supplier`, `ProcurementOrder`, `Material`, `Plant`, `Product`, `Region`. It does **not** have `Distributor` or `Retailer` node types (which the DE UI `synthetic-generator.html` shows). |
| Multi-tier network construction & topology | `IMPLEMENTED_AND_WORKING` | `generator/topology.py`: preferential attachment (`utils.py::preferential_sample`) for `SUPPLIER_MATERIAL`, `MATERIAL_PLANT`, capacity-weighted `PLANT_PRODUCT`, `home_region_bias` for `PRODUCT_REGION`, plus `SUPPLIER_REGION`, `PLANT_REGION`, and 3 `PROCUREMENT_*` edges. Repairs orphan materials. |
| Connectivity & graph density controls | `PARTIALLY_IMPLEMENTED` | Controlled indirectly via `p_single_source_material`, `multi_source_min/max`, `materials_per_plant_min/max` (`generator/config.py`). No direct `density` slider or Erdős–Rényi / scale-free / regional topology selector dropdown as shown in UI. |
| Temporal data generation | `IMPLEMENTED_AND_WORKING` | `simulation/engine.py::run_simulation()`: 104 weekly periods (`horizon_periods=104`), generating 6 operational tables (`demand`, `production`, `inventory`, `deliveries`, `procurement`, `backlog`). |
| Demand variability & seasonal patterns | `IMPLEMENTED_AND_WORKING` | `operations/demand.py::generate_demand_schedule()`: seasonal amplitude (`0.3`), drift std (`0.05`), Gamma noise. |
| Lead-time variation & inventory dynamics | `IMPLEMENTED_AND_WORKING` | `operations/procurement.py` & `operations/inventory.py`: lead-time-gated deliveries, reorder threshold (`1.5` periods), replenishment multiplier (`2.0`), non-negative inventory conservation. |
| Supplier / Transport / Manufacturing disruptions & Black Swan events | `IMPLEMENTED_AND_WORKING` | `events/{supplier_failure,logistics,natural_disaster,cyberattack,geopolitical}.py` (`EventType` 5 types, severity 1–5, `SEVERITY_INTENSITY`, `duration`, `recovery_delay`, `recovery_periods`). Natural disasters directly hit plants; logistics hits lead times; cyber/geo/supplier hit capacity/lead time. |
| Class imbalance & risk-label generation | `IMPLEMENTED_AND_WORKING` | `events/generate.py` uses skewed `severity_weights: [0.35, 0.30, 0.20, 0.10, 0.05]` and low per-period probabilities (`0.005–0.02`, yielding ~3.3%–6.7% positive rate). `labels/risk_labels.py` computes `supplier_labels`, `material_labels`, `plant_labels`, `product_labels`, `event_impact`. |
| Reproducible random seeds & reusable Python interface | `IMPLEMENTED_AND_WORKING` | `np.random.default_rng(config.seed)` throughout; `generate_graph(config)` + `run_simulation(graph, config)` are clean Python library calls (`src/scm_dataset/`), also wrapped by CLI `scripts/generate_*.py`. |
| Parameter validation (pre-flight) | `PARTIALLY_IMPLEMENTED` | `schema/nodes.py` validates generated node bounds, and `schema/graph.py` validates referential integrity, but `generator/config.py` (`load_config`) has **no pre-flight range validation** on input config fields (e.g., `severity_weights` summing to 1, `multi_source_min <= max`, positive counts). |

---

## 3. Dataset Processing & Feature Engineering (`src/scm_dataset/modeling/`)

| Capability | Status | Evidence |
|---|---|---|
| Data cleaning & missing-value handling | `IMPLEMENTED_AND_WORKING` | `modeling/preprocessing.py::_TypePreprocessor`: median imputation fitted on **train mask only** + explicit `{col}_missing` binary indicator per numeric column. Categorical unseen/NaN mapped to `__UNKNOWN__`. |
| Standardization / Normalization | `IMPLEMENTED_AND_WORKING` | `modeling/preprocessing.py`: z-score standardization `(imputed - mean) / std` fitted on train-split mask only (`std < 1e-8` clamped to `1.0`). Saved as JSON (`preprocessing/<node_type>_preprocessor.json`). Min-max scaling is not implemented. |
| Outlier treatment | `MISSING` | No outlier detection (IQR/z-score clipping/flagging) exists in `scm_dataset` (only mocked in UI `dataset-explorer.html`). |
| Feature engineering & temporal features | `IMPLEMENTED_AND_WORKING` | `modeling/features.py` (512 LOC): builds static node frames (`STATIC_NUMERIC_FIELDS`, `STATIC_CATEGORICAL_FIELDS`) and causal rolling-window dynamic panels (`[4, 8, 12]` periods) over full `(entity_id, time)` grid for `Supplier`, `Material`, `Plant`, `Product`. Includes strictly-causal `t-1` shifted `periods_since_last_disruption` / historical disruption frequency (verified by `tests/test_temporal_features.py`). |
| Label generation (prediction target) | `IMPLEMENTED_AND_WORKING` | `modeling/features.py::build_prediction_examples`: `Y(supplier, t) = max(supplier_disrupted[t+1 .. t+H])` with `H=4`, `min_history_periods=12`. |
| Train/Val/Test splits & leakage prevention | `IMPLEMENTED_AND_WORKING` | `benchmark/splits.py`: `temporal_split`, `scenario_split`, `severity_split`. `modeling/features.py::audit_feature_sources()` gates every read column against `data/benchmark/feature_audit.csv`, raising on disallowed columns (`expected_delivery_time`, `events/*`, `labels/*`). |
| Dataset versioning | `PARTIALLY_IMPLEMENTED` | `export/metadata.py` writes `dataset_info.json`, `generation_config.yaml`, `feature_schema.json`, `provenance.json` (`dataset_id`, `git_commit`, `seed`, `config_hash`). However, versioning is **directory-name convention only** (`scm_v1_*`), with no parent-child version graph, immutability lock, or catalog database. |

---

## 4. Graph Construction (`src/scm_dataset/modeling/hetero_graph.py`)

| Capability | Status | Evidence |
|---|---|---|
| Node & edge definitions (PyG `HeteroData`) | `IMPLEMENTED_AND_WORKING` | `HeteroGraphSnapshotBuilder` maps 6 node types using deterministic natural sort (`_natural_sort_key`), constructs sparse `edge_index_dict` for 9 forward + 9 `rev_*` edge types (`18` relations total). |
| Node features & edge features | `PARTIALLY_IMPLEMENTED` | All 6 node types get preprocessed float32 `x` tensors. **Edge features (`graph/edge_features.csv`) are NOT passed into PyG `HeteroData` or GNN layers** (`edge_features.csv` is empty at generation time because `Edge.attributes` is `{}`). |
| Directed & temporal relationships | `IMPLEMENTED_AND_WORKING` | Static directed bipartite topology + reverse edges; temporal snapshots `build(t)` update dynamic node `x` tensors per week `t` without rebuilding edges. |
| Graph validation (isolated nodes, duplicates) | `PARTIALLY_IMPLEMENTED` | `SupplyChainGraph.validate()` checks node bounds and edge endpoint types/existence. `validation/topology.py` checks material orphans (`materials_with_no_supplier`, `materials_with_no_plant`) and `nx.weakly_connected_components`. **Duplicate edge detection** is NOT implemented in `SupplyChainGraph` or `validation/topology.py` (only mocked in `de-viz.js`). |
| Graph serialization | `PARTIALLY_IMPLEMENTED` | Serialized as CSVs (`nodes.csv`, `edges.csv`, `edge_features.csv`), rebuilt in memory into PyG `HeteroData` snapshots on demand. No `.pt` PyG dataset export endpoint for UI catalog. |

---

## 5. Data Quality, Drift & Lineage (`src/scm_dataset/validation/`, `modeling/dataset_comparison.py`)

| Capability | Status | Evidence |
|---|---|---|
| Schema & constraint validation | `IMPLEMENTED_AND_WORKING` | `validation/constraints.py`: negative inventory, production within capacity, deliveries after earliest order, valid event refs, graph validity. Writes `constraints_report.json`. |
| Graph integrity & topology stats | `IMPLEMENTED_AND_WORKING` | `validation/topology.py`: Gini, top-decile share, multi-source rate, weakly-connected components, clustering coefficient, NIST comparison. Writes `topology_report.json`. |
| Statistical validation | `IMPLEMENTED_AND_WORKING` | `validation/statistical.py`: KS test & Wasserstein distance vs. WGI/INFORM real risk table. |
| Data / feature / label drift monitoring | `MISSING` | `modeling/dataset_comparison.py` compares two static benchmarks (`seed43` vs `seed44`) for structural/prevalence compatibility, and `modeling/representation_analysis.py` measures embedding shift. **Automated production feature/schema/PSI drift alerting & source freshness monitoring (`data-monitoring.html`) do NOT exist.** |
| Dataset provenance & pipeline lineage | `PARTIALLY_IMPLEMENTED` | Static provenance JSON is generated per dataset (`export/metadata.py`). **Interactive pipeline DAG lineage (`LineageEdge`, step logs, approve/publish workflow)** is `MISSING`. |
