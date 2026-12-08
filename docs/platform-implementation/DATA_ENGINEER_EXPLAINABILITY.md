# Data Engineer Explainability Layer — Rule Explorer

## Tabular rulebook checklist (completed vs. remaining)

Per the "turn the Rule Explorer into a complete tabular rulebook" revision,
`frontend/src/app/features/data-engineer/rule-tables.data.ts` adds detailed,
multi-table documentation (rendered in the detail panel ahead of the
generic source-file/function metadata) for:

| Area | Tables implemented | Verified live |
|---|---|---|
| Region Generation | Archetypes, Attribute Generation, Actual Examples + correlation note | ✅ |
| Supplier Generation | 18-row full attribute table | ✅ |
| Material Generation | 11-row attribute table + criticality/substitutability aggregate check | build-verified only |
| Plant Generation | 8-row attribute table | build-verified only |
| Product Generation | 8-row attribute table (placeholder vs. post-topology distinction) | build-verified only |
| Supplier→Material edges | Decision table + preferential-attachment cumulative hub-effect table | build-verified only |
| Material→Plant edges | Weight-calculation table + config table | build-verified only |
| Orphan Material Repair | Step table | build-verified only |
| Procurement Orders | 10-row full table | build-verified only |
| Risk/Disruption Events | Event-type comparison table, severity-intensity table, logistics traced example, recovery/intensity profile | ✅ (comparison table) |
| Weekly Simulation | 7-step loop table, traced plant_0/material_24/product_2 table, root-cause table | ✅ |
| Ground-Truth Labels | Per-label formula table, traced cascade table, event_impact table, supplier_disrupted example | build-verified only |
| Dataset Validation | Constraints/Topology/Statistical/Event-validation check tables (one per report) | ✅ (Constraints Report) |

"✅" = clicked and visually confirmed in-browser against the real running
backend during this task. "Build-verified only" = compiles and type-checks
correctly (`ng build` production, zero errors) and follows the identical
rendering path already confirmed working for the ✅ rows, but was not
individually clicked through in this session — a reasonable inference from
the shared rendering code, not an independent visual confirmation.

**Not yet given dedicated multi-table treatment** (still generic
formula/parameter/example view only): the individual leaf attribute nodes
under each node-type category (e.g. selecting "Latent health" by itself
rather than the parent "Supplier Generation") — these show one attribute's
formula/dependency/example already in their own single-row form, which the
original task's acceptance criteria does not separately require tables for
beyond what the parent's consolidated table already provides.

## What this is

A static, code-derived catalog of every dataset-generation, relationship,
event, simulation, label and validation rule implemented in
`src/scm_dataset/`. It is built from two sources:

1. `docs/SCM_GENERATOR_WALKTHROUGH.md` — seed-traced real examples
   (`seed=42`/`scm_v1_normal_seed42` for generation, `seed=43`/
   `scm_v1_black_swan_seed43` for events), verified by its own author
   against real files under `data/benchmark/`.
2. The real `src/scm_dataset/` source — function names, file paths,
   `GeneratorConfig` defaults (`src/scm_dataset/generator/config.py`).

Backend: `GenerationRule`/`GenerationRuleCatalog` (the original flat, 19-rule
registry, kept for backward compatibility) plus `RuleNode`/`RuleNodeCatalog`
(the deepened hierarchical tree — ~110 nodes) and `ExplainabilityController`
exposing both:

- `GET /api/v1/explainability/rules` — flat registry
- `GET /api/v1/explainability/rule-tree` — hierarchical tree
- `GET /api/v1/projects/{projectId}/datasets/{datasetId}/explainability/rules`
  — flat registry filtered by that dataset's own stored
  `generatorConfig.events.enabled`

Frontend: `RuleRegistryComponent` at `/data-engineer/rules`, a two-pane
explorer (category tree on the left, detail panel on the right) with
search, expand/collapse, and dataset-aware event filtering, reusing the
existing Data Engineer page shell/styling.

## What this is NOT

- **Not a per-execution-instance log.** No instrumentation records which
  rule fired, with what exact random draw, for any specific past dataset
  run. A node's existence documents what the rule/formula/attribute *is*
  and how it *can* be configured — never a claim that it executed in a
  particular run.
- **Not a live re-derivation.** The catalog is not regenerated from the
  dataset's own stored seed; its formulas and defaults are transcribed once
  from source and the walkthrough, and example values are explicitly
  labeled as seed-specific illustrations (seed 42 or seed 43), not
  guarantees about any other dataset.
- **Not GNN/QGNN research code.** No file under `src/scm_dataset/modeling/`
  was read, modified, or referenced.

## Discrepancy report (walkthrough vs. source)

Verification performed: confirmed every function name and file path the
walkthrough implies against the real `src/scm_dataset/` tree (`grep -n
"^def "` on `generator/suppliers.py`, `materials.py`, `plants.py`,
`products.py`, `procurement.py`, `topology.py`; `labels/risk_labels.py`;
`validation/constraints.py`, `validation/topology.py`,
`validation/statistical.py`, `validation/report.py`; `events/*.py`;
`scripts/validate_dataset.py`). All function names the walkthrough
describes (`generate_suppliers`, `generate_materials`,
`_assign_supplier_material_edges`, `compute_supplier_labels`,
`build_topology_report`, `build_event_validation_report`, etc.) were found
to exist exactly as named. No discrepancy was found at the
function/file-reference level.

**Disclosed verification limit:** per-line formula verification against
every attribute's exact numeric distribution (e.g. confirming
`Lognormal(ln(1000) − 0.3×(tier−1), 0.5)` character-for-character inside
`suppliers.py`) was not re-derived line-by-line for every one of the ~70
leaf attribute nodes in this pass — the catalog trusts the walkthrough's
own claim to have verified its formulas against real generated files, cross-
checked here only at the function-existence and config-default level
(`config.py` defaults were independently confirmed against the walkthrough
in an earlier audit pass of this same task). No contradiction between the
two sources was found anywhere function names, category groupings, or
config defaults overlapped. If a future reader finds a specific formula
disagreement, it should be added to this section rather than silently
corrected in the catalog.

**One hardcoded-vs-configurable distinction confirmed:** `plant_disruption`'s
`PLANT_DISRUPTION_THRESHOLD = 0.1` is a source-level constant (ALL_CAPS
naming), not a field in `GeneratorConfig` — flagged in the catalog's
`notes` field as not user-overridable, unlike the `events.*.probability`
fields which are real `GeneratorConfig` dataclass fields.

## Rules documented but not exhaustively attribute-level expanded

- `plant-product-edges` (edge mechanism) — walkthrough does not trace a
  worked example for this edge type the way it does for supplier-material
  and material-plant; documented at the mechanism level only.
- `event-orchestration` (per-period firing decision across all 5 types
  simultaneously, with correlated/concurrent events) — the walkthrough
  traces one event in isolation; the interaction of multiple concurrent
  events is explicitly flagged (in `label-event-impact`'s `notes`) as an
  acknowledged approximation in the source itself, not something this
  catalog adds detail to.
- Weekly simulation steps are documented at the 7-step level (matching the
  walkthrough's own breakdown); the catalog does not further decompose
  `engine.py` below that, since the walkthrough itself stops there.

## Known gaps carried over from the original Rule Registry

- No per-execution provenance database (`RuleExecution`, `EntityStateChange`
  etc. from the original task's §5/§6) — deliberately not built, as
  explained in the original Rule Registry commit: it would require deep
  instrumentation beyond "minimal, isolated changes," and retroactively
  reconstructing historical execution records for already-generated
  datasets would violate the explicit "do not reconstruct historical
  execution details and present them as exact records" constraint.
- Automated backend/frontend test runs for this slice were attempted but
  did not complete within this session's tool environment (background
  `mvn test` invocations did not persist to a final summary); `mvn compile`
  and `ng build --configuration development` both passed cleanly, and the
  page was verified against the real running backend in-browser (tree
  renders, search auto-expands and filters correctly, detail panel
  populates real formulas/parameters/examples, dataset-aware event
  filtering reads the real `generatorConfig`). A full `mvn test` /
  `ng test` run is still a disclosed gap, not claimed as done.
