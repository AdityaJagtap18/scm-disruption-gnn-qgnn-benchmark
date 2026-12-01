# Data Engineer Workspace — README

This is a static HTML/CSS/JS UI/UX prototype of the Data Engineer workspace
for the Quantum Supply Chain Intelligence platform. It is a visual and
interaction reference for the production application — **no backend is
implemented**. All data is illustrative mock data generated deterministically
in-browser (seeded PRNGs), clearly labeled as such in each screen.

## Workspace structure

| # | Module | File | Purpose |
|---|---|---|---|
| A | Data Engineering Overview | `index.html` | Cross-module status: dataset stats, pipeline execution, quality scorecard, resource utilization, recent versions and activity. |
| B | Data Source Management | `data-sources.html` | Connect/configure external and synthetic data sources; upload files (CSV/JSON/Parquet); inspect schema; test connections; track import history. |
| C | Synthetic Data Generator Studio | `synthetic-generator.html` | The primary data-creation tool — configure a synthetic multi-tier supply chain (network, temporal, disruption and dataset parameters), preview the resulting graph live, apply presets, generate a dataset and watch it execute. |
| D | Dataset Explorer | `dataset-explorer.html` | Inspect a published dataset's schema, statistics, distributions, outliers, correlations, class balance, time series and raw sample records. |
| E | Graph Construction Studio | `graph-studio.html` | Inspect and configure how tabular records become the graph: node/edge types, relationship rules, directionality, temporal configuration, and connectivity health (isolated nodes, duplicate edges, connected components, degree distribution). |
| F | Feature Engineering Studio | `feature-engineering.html` | Inspect the derived feature pipeline (transforms, rolling windows, encoding, normalization), compare before/after distributions, and review feature importance. |
| G | Data Quality & Validation | `data-quality.html` | Browse every validation check that ran against the current dataset, filter by severity, and see the affected-record count and remediation suggestion for each. |
| H | Pipeline Builder & Monitoring | `pipeline-builder.html` | The execution DAG for Ingestion → Cleaning → Transformation → Graph Construction → Feature Engineering → Validation → Publishing, with step-level logs, retry/cancel, and run history. |
| I | Dataset Catalog & Versioning | `dataset-catalog.html` | The dataset registry: version list, side-by-side version comparison, lineage trace from source configuration to published artifact, and the approve-and-publish action. |
| J | Data Monitoring | `data-monitoring.html` | Feature/schema/label drift alerts, distribution drift comparisons, missing-value and structural-change trends, and data-source freshness. |

Shared assets used across these pages (in `../assets/`):
- `js/de-data.js` — the single mock dataset (schema, pipeline steps, validation results, dataset versions, generator presets, engineered-feature definitions) every DE screen reads from, so numbers agree with each other across pages.
- `js/de-viz.js` — the pipeline-DAG renderer (plain DOM/CSS, not a charting library) and graph-statistics utilities (degree distribution, connected components, duplicate-edge count) used by Graph Construction Studio.
- `js/graph-visualization.js` (`QSCGraph`) — the tiered SVG supply-chain graph renderer shared with the Supply Chain SME persona, used for the live graph previews in the Generator Studio and Graph Construction Studio.
- `js/charts.js` (`QSCCharts`) — Chart.js wrapper with a seeded PRNG for reproducible mock series.
- `js/sme-viz.js` (`SMEViz.initHeatmap`) — an ECharts heatmap helper (originally built for the SME persona) reused here for the missing-value and feature-correlation heatmaps; it supports a diverging `{min, max}` color scale for correlation's -1..1 range.

## Primary workflows

### 1. Generate → Inspect → Construct → Engineer → Validate → Publish

This is the core, end-to-end path a Data Engineer follows to produce a new
dataset version:

1. **Synthetic Data Generator Studio** — configure network/temporal/
   disruption/dataset parameters (or apply a preset), watch the live graph
   preview and parameter-validation messages update, then click
   **Generate dataset**. The Execution Monitor tab shows a 5-step run
   (sampling topology → simulating demand → injecting disruptions →
   assigning labels → writing dataset); the Reproducibility tab then shows
   the seed, a configuration hash, and a timestamp for that run.
2. **Dataset Explorer** — inspect the resulting table: schema and
   per-column statistics, missing-value heatmap, distributions, outliers,
   correlation heatmap, class balance, time series, and raw sample rows.
3. **Graph Construction Studio** — inspect the node/edge type schema and
   construction rules (directionality, temporal configuration, edge rules),
   and check connectivity health (isolated nodes, duplicate edges,
   connected components, degree distribution).
4. **Feature Engineering Studio** — review the engineered-feature pipeline,
   compare a feature's before/after distribution, and check feature
   importance.
5. **Data Quality & Validation** — review every validation check, filter to
   warnings, and read the remediation suggestion for anything that didn't
   fully pass.
6. **Pipeline Builder & Monitoring** — the same six stages above (plus
   Ingestion/Cleaning) are what actually runs when a pipeline executes;
   this screen shows that run's live DAG, per-step logs, and history.
7. **Dataset Catalog & Versioning** — once validation is acceptable, the
   new version is approved and published here, carrying its full
   configuration, seed, schema version and lineage forward.
8. The published version then becomes selectable in the **Data Scientist**
   workspace (for classical GNN experiments) and the **Quantum Engineer**
   workspace (for QGNN circuit experiments) — this prototype doesn't wire
   that cross-persona handoff live, but the Dataset Catalog's "Consumers"
   column and the Overview's "Recent activity" feed are where that
   relationship would surface.

### 2. Select Version → Inspect Lineage → Compare Versions → Review Quality → Publish

The secondary workflow, for reviewing an in-progress version before
promoting it:

1. **Dataset Catalog & Versioning** — select a version (e.g. `v1.5-rc`),
   check its 2 checkboxes against a baseline (e.g. `v1.4`) to get a
   field-by-field comparison (node/edge/period counts and every
   generator-config parameter, with deltas).
2. Click through the **lineage flow** to see exactly which stage (source
   configuration → synthetic generation → feature engineering → graph
   construction → validation → publishing) produced the version.
3. Jump to **Data Quality & Validation** to review what changed in the
   validation results versus the baseline.
4. Approve and publish from the Catalog once satisfied.

### 3. Monitor → Investigate → Remediate

1. **Data Monitoring** surfaces an active alert (e.g. a feature-drift shift).
2. From there, **Dataset Explorer**'s distribution/correlation views and
   **Data Quality & Validation**'s checks are where the underlying cause
   would be investigated.
3. **Pipeline Builder & Monitoring**'s run history is where a failed or
   degraded run that might explain the drift would be found, with retry
   available per step.

## What this prototype does not do

- No real backend, database, or job scheduler — every "run" is a
  client-side `setTimeout` animation over mock step data.
- No real statistical computation — distributions, correlations, drift and
  outliers are seeded-random mock values shaped to look plausible, not
  computed from real records.
- No file parsing — the upload dropzone accepts a file and simulates a
  progress bar; it never reads the file's actual contents.
- No authentication, multi-user state, or persistence — reloading a page
  resets any in-page state (e.g. an approved dataset version) back to its
  default mock state.

See `DATA_ENTITY_API_MAPPING.md` in this folder for what a real backend
would need to provide per module and visualization.
