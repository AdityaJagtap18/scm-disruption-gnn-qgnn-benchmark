# Data Engineer Persona Audit

| Workflow | UI | Backend/Python | Status | Evidence |
|---|---|---|---|---|
| Dataset generation | Mock (`synthetic-generator.html`) | **Real**: `POST /api/v1/projects/{id}/datasets/generate` → `dataset_adapter.generate_dataset` → real `scm_dataset.generator`/`simulation`/`labels`/`export` | **TESTED_IN_ISOLATION** (backend+Python tested separately, mocked boundary between them; UI not connected) | `BACKEND_AUDIT.md` |
| Dataset configuration | Mock form (`synthetic-generator.html`) | Backend allowlists `base.yaml`/`normal.yaml`/`black_swan.yaml` only (`DatasetGenerationService.ALLOWED_CONFIG_NAMES`) — no arbitrary config editing is exposed | **PARTIALLY_IMPLEMENTED** | `dataset/DatasetGenerationService.java` |
| Dataset catalog | Mock (`dataset-catalog.html`) | `GET /api/v1/projects/{id}/datasets` exists and is tested, returning real `dataset_versions` rows once any exist | **TESTED_IN_ISOLATION** (backend), **NOT_STARTED** (UI wiring) | `dataset/DatasetController.java` |
| Dataset versioning | Mock | `dataset_versions` table + `version_label` field exist and are populated by the real generation flow | **IMPLEMENTED** (backend), mock-only (UI) | `V1__core_schema.sql`, `DatasetVersion.java` |
| Dataset upload / ingestion | Mock (`data-sources.html`) | `src/scm_dataset/real_data/{loader,cleaner,calibrator,mapper}.py` exist in the research package (real external-data ingestion, not synthetic) but are **not wrapped by any platform adapter** | **NOT_STARTED** (platform integration) | n/a |
| Data quality profiling | Mock (`data-quality.html`) | `src/scm_dataset/validation/{report,statistical,topology,constraints}.py` are real and already invoked inside `dataset_adapter.generate_dataset` (`build_event_validation_report`) — the validation *report* is real and returned in the job result, but there is no dedicated quality-profiling endpoint/UI wiring | **PARTIALLY_IMPLEMENTED** | `dataset_adapter.py` |
| Graph visualization | Mock (`graph-studio.html`, via `assets/js/graph-visualization.js`) | No backend endpoint serves real graph data for visualization; Neo4j (the natural real source) has zero integration (see `DATABASE_INFRASTRUCTURE_AUDIT.md`) | **NOT_STARTED** (integration) | — |
| Graph editing/exploration | Mock | No backend support for graph mutation exists | **NOT_STARTED** | — |
| Schema/feature inspection | Mock (`feature-engineering.html`) | `src/scm_dataset/modeling/features.py` (real feature-engineering logic) exists but is only exercised inside the GNN training pipeline, not exposed standalone | **PARTIALLY_IMPLEMENTED** (research code exists; no platform surface) | — |
| Simulation / disruption generation | Mock | **Real** — `scm_dataset.simulation.engine.run_simulation` and `events.generate.maybe_generate_events` are both wrapped by `dataset_adapter.generate_dataset` and run on every real generation call | **END_TO_END_VERIFIED at the Python-pipeline level** (not connected to UI) | `dataset_adapter.py`, `test_dataset_adapter.py` |
| Benchmark publishing | Mock | **NOT_STARTED** — `scripts/build_benchmark.py` (the script that turns raw generated output into the benchmark format GNN training requires) exists in the research repo but has no platform adapter. This is the single most important blocker connecting this persona to the Data Scientist persona | **NOT_STARTED** | See `BLOCKERS_AND_DEPENDENCIES.md` |
| Dataset lineage / provenance | Mock (`data-monitoring.html`, `dataset-catalog.html`) | `dataset_versions.generator_config` (JSONB) records the exact config+seed used; this is real provenance metadata, just not surfaced in any UI | **PARTIALLY_IMPLEMENTED** | `DatasetVersion.java` |

## Summary

The Data Engineer persona has the **most complete real backend** of the
four (a fully working, tested dataset-generation pipeline) but **zero UI
wiring** and a **critical gap to the next persona**: what this pipeline
produces cannot currently be trained on, because GNN training requires the
richer "benchmark" format that only `scripts/build_benchmark.py` (unwrapped)
produces.
