# Supply Chain SME Persona Audit

## Headline finding

**This persona has zero backend/Python integration of any kind, and —
more importantly — no inference-serving code exists anywhere in the
repository for it to eventually call.** Every number on every SME page is
mock data. This is the persona most blocked by missing upstream work
(embedding publishing, then inference) rather than by anything specific
to the SME workspace itself.

## Workflow audit

| Workflow | UI | Backend/Python | Status | Evidence |
|---|---|---|---|---|
| Supply chain control tower | Mock (`index.html`) | No aggregation endpoint | **NOT_STARTED** | — |
| Supplier intelligence | Mock (`supplier-intelligence.html`) | No endpoint | **NOT_STARTED** | — |
| Supplier risk scores | Mock | **This is the core missing piece**: `predict_snapshot()`-equivalent inference (P0-7) does not exist anywhere — not in Python, not wrapped by Celery, not exposed via Spring Boot. A trained model (real, per `DATA_SCIENTIST_AUDIT.md`) exists, but nothing loads it for label-free inference on a new snapshot | **NOT_STARTED** | See `BLOCKERS_AND_DEPENDENCIES.md` |
| Risk propagation | Mock (`risk-propagation.html`) | Depends on graph relationship queries, which depend on Neo4j, which has zero integration (`DATABASE_INFRASTRUCTURE_AUDIT.md`) | **NOT_STARTED** | — |
| Supply network visualization | Mock (`network-explorer.html`, `assets/js/graph-visualization.js` + `sme-graph.js`) | Same Neo4j dependency | **NOT_STARTED** | — |
| Inventory and materials | Mock (`inventory-intelligence.html`) | No endpoint; `scm_dataset.operations.inventory` is real research code (used inside dataset generation's simulation) but not exposed for querying current/latest state | **NOT_STARTED** (platform) | — |
| Purchase orders | Mock (`procurement-intelligence.html`) | `scm_dataset.operations.procurement` is real (same situation as inventory) | **NOT_STARTED** (platform) | — |
| Plants and logistics | Mock (`plants-logistics.html`) | No endpoint | **NOT_STARTED** | — |
| Disruption alerts | Mock | Depends on inference (risk scores) existing first | **NOT_STARTED** | — |
| Action center | Mock (`action-center.html`) | No recommendation-generation code exists anywhere | **NOT_STARTED** | — |
| Scenario planning / what-if analysis | Mock (`scenario-simulation.html`) | `scm_dataset.simulation.engine.run_simulation` is real and could in principle be re-run with modified parameters for a what-if scenario, but no platform adapter supports parameterized re-simulation (the existing `dataset_adapter.generate_dataset` always runs the full, config-driven generation, not a "what if X changes" delta) | **NOT_STARTED** (platform) | — |
| Historical risk analytics | Mock (`historical-analytics.html`) | No endpoint; would need real `models`/`predictions` data accumulated over time, which requires inference (not started) first | **NOT_STARTED** | — |
| Model-generated predictions | Mock | The `predictions` table exists in the schema (`V1__core_schema.sql`) and is completely unused — no code writes to it | **NOT_STARTED** | — |
| Recommended actions | Mock | No recommendation logic exists anywhere | **NOT_STARTED** | — |

## Dependency chain to get this persona to real data (shortest path)

1. Embedding publishing (P0-6) — `DATA_SCIENTIST_AUDIT.md`.
2. Label-free inference / `predict_snapshot()` (P0-7) — does not exist.
3. A backend prediction-serving endpoint reading from a populated
   `predictions` table.
4. Only then can any SME page show a real number instead of a mock one.

Neo4j-dependent features (risk propagation, network visualization) have a
**separate**, parallel dependency chain (Neo4j sync, §`DATABASE_INFRASTRUCTURE_AUDIT.md`)
that does not block the prediction-dependent features above, and vice
versa — these can be worked in parallel once prioritized.
