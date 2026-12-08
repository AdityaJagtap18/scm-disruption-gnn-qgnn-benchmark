# Data Engineer Workspace Status

**All 9 prototype pages are now real and end-to-end-verified**, the
first persona to reach full page coverage. See
`FEATURE_COMPLETION_MATRIX.md` for the one-line evidence per page; this
file gives the per-page detail and honest scope limits.

| Prototype page | Route | Status | Notes |
|---|---|---|---|
| `index.html` (overview) | `/data-engineer` | **END_TO_END_VERIFIED** | Real stats computed from `DatasetService.list()` — no new backend. "Drift alerts" shown as "Not available" (no drift-detection job exists) |
| `synthetic-generator.html` | `/data-engineer/generator` | **END_TO_END_VERIFIED** | Unchanged from the earlier phase; moved from `/data-engineer` to make room for the real Overview page at that path |
| `dataset-catalog.html` | `/data-engineer/catalog` | **END_TO_END_VERIFIED** | Unchanged from the earlier phase |
| `data-sources.html` | `/data-engineer/sources` | **END_TO_END_VERIFIED**, narrow scope | Lists the one real source type (3 synthetic-generator config templates). No external DB/ERP/API connector exists anywhere; none are shown as connected |
| `dataset-explorer.html` | `/data-engineer/explorer` | **END_TO_END_VERIFIED** | New backend: `DatasetArtifactService` + `GET .../files` / `.../files/preview` read the real on-disk CSVs a dataset version wrote. Schema = real CSV header (no separate schema registry exists). Filtering/pagination are client-side over the fetched preview (backend only exposes a row-count limit) |
| `feature-engineering.html` | `/data-engineer/features` | **END_TO_END_VERIFIED**, scope-limited | Reuses the artifact-preview endpoint; real per-column type inference + min/max/mean/distinct computed client-side. Feature *selection* is session-only (no feature-store backend). Transformation configuration is NOT implemented — nothing exists to execute it, stated on-page |
| `data-monitoring.html` | `/data-engineer/monitoring` | **END_TO_END_VERIFIED** | Real validation-check history across every dataset version in a project, built entirely from the existing `validationReport` field — no new endpoint, no fabricated trend lines |
| `pipeline-builder.html` | `/data-engineer/pipelines` | **END_TO_END_VERIFIED**, scope-limited | Real 2-step orchestrator over the only 2 real executable backend operations (dataset generation, model training), each a real API call polled to real completion. Does NOT bridge step 1's dataset into step 2's training input (documented gap, not hidden); history is session-only (no job-listing endpoint exists) |
| `graph-studio.html` | `/data-engineer/graph` | **END_TO_END_VERIFIED**, non-Neo4j scope | Reads the real `graph/nodes.csv`/`graph/edges.csv` artifacts via the same new endpoint. Real node-type breakdown, searchable node table, real per-node edge lookup. Explicitly NOT a Neo4j-backed tool — none exists |

## What changed to make this possible

One new backend capability unlocked three pages at once:
`DatasetArtifactService` (`backend/.../dataset/DatasetArtifactService.java`)
reads the real files a dataset version's generation job already wrote to
disk (`operations/`, `labels/`, `events/`, `graph/` CSVs under its real
`storagePath`), with path-traversal protection and a `.csv`-only preview
restriction. This is read-only exposure of data that already existed —
not a new data-generation capability, and not a workaround for any
GNN/QGNN research scope boundary.

## Known, real gaps (stated, not hidden)

- No feature-store or transformation-execution engine — Feature
  Engineering's "selection" is browser-session-only.
- No generic pipeline-execution engine — Pipeline Builder is scoped to
  exactly the 2 operations that can really execute.
- No bridge from dataset-generation output to the GNN-training benchmark
  format — a pipeline's step 2 trains on an existing benchmark
  independently of step 1's output (same gap `BLOCKERS_AND_DEPENDENCIES.md`
  already documented for Data Scientist's dataset selection).
- No Neo4j integration anywhere — Graph Studio is a read-only artifact
  inspector, not a graph-database-backed tool.
- No job-listing backend endpoint — any "history" page (Pipeline
  Builder) is necessarily session-only until one exists.
