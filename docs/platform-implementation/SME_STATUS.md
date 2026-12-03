# Supply Chain SME Workspace Status

**All 10 Angular routes real and end-to-end-verified**, the fourth and
final persona to reach full page coverage.

## What's real vs. what's honestly not

No real-time supplier/shipment inference exists anywhere in this
platform (no `predict_snapshot()`-equivalent function in `src/scm_dataset`,
confirmed by inspection, not assumed). Nothing on this workspace predicts
anything. What's real:

- **One new backend capability**: `sme_adapter.py` reads the real,
  already-computed `data/processed/region_risk_calibration.csv` — 191
  real countries' risk scores calibrated from real World Governance
  Indicators + INFORM Risk Index data, the exact file the dataset
  generator's own `topology.py` loads. `GET /api/v1/sme/regional-risk`
  (`SmeController`). Verified live: top-10 highest-risk list correctly
  surfaced Somalia/Afghanistan/South Sudan/Myanmar/Yemen — plausible
  real-world rankings, not fabricated.
- **9 of 10 pages reuse existing Data Engineer endpoints** (`DatasetService`/
  `DatasetArtifactService`) with zero new backend code — real on-disk CSV
  artifacts a generated dataset already has:

| Route | Reuses | Real content |
|---|---|---|
| `/supply-chain-sme` (Control Tower) | new regional-risk endpoint + `DatasetService` | Real country risk table + real dataset counts |
| `/supply-chain-sme/suppliers` | `OperationsExplorerComponent` → `labels/supplier_labels.csv` | Real supplier attributes, including a real ground-truth `supplier_risk_score` label (not a live prediction) |
| `/supply-chain-sme/network` | same, → `graph/nodes.csv`+`edges.csv` | Real network nodes/edges |
| `/supply-chain-sme/inventory` | same, → `operations/inventory.csv` | Real inventory levels |
| `/supply-chain-sme/plants` | same, → `operations/production.csv`+`deliveries.csv` | Real production/delivery records |
| `/supply-chain-sme/procurement` | same, → `operations/procurement.csv`+`backlog.csv` | Real procurement/backlog records |
| `/supply-chain-sme/risk-propagation` | same, → `events/events.csv`+`event_impact.csv` | Real injected disruption events. Verified live against a freshly-generated `black_swan.yaml` dataset: 11 real events (supplier_failure/natural_disaster/logistics/cyberattack) with real affected suppliers/regions. Empty for zero-event datasets (e.g. `base.yaml`) — stated on-page |
| `/supply-chain-sme/historical-analytics` | `DatasetService.list()` (same data Data Engineer's Data Monitoring uses) | Real dataset generation + validation history |
| `/supply-chain-sme/scenarios` | `DatasetService.generate()` (same real operation Synthetic Generator uses) | Submits a real `black_swan.yaml`/`normal.yaml`/`base.yaml` generation run, honestly NOT framed as a what-if simulation over an existing network (no such engine exists) |
| `/supply-chain-sme/actions` | `DatasetService.list()`, derived client-side | Real alerts from real validation-check failures; read-only — no backend field exists to persist acknowledge/resolve status |

`OperationsExplorerComponent` is ONE real component backing 6 of these
routes, configured per-route via Angular route `data` (`title`/`subtitle`/
`filePaths`) — not 6 separate near-duplicate components.

## Tests

- Backend: `SmeControllerIntegrationTest` (2 — auth required, real
  pass-through). 44/44 backend tests pass.
- Python-runtime: `test_sme_adapter.py` (2) + 3 new `test_api.py` cases.
  64/64 python-runtime tests pass.
- Frontend: `ControlTowerComponent` (2 — real sort/average), `ActionCenterComponent`
  (3 — real alert derivation from real/no violations). 28/28 Karma tests pass.
- `ng build --configuration production` runs clean.

## Known gaps (stated, not hidden)

- No real-time inference — every "intelligence" page shows real recorded
  attributes/history, never a prediction.
- Scenario Simulation generates a new dataset; it does not simulate
  impact on the currently-viewed network state.
- Action Center alerts are read-only (no acknowledge/resolve persistence).
- No cross-user/team sharing (same single-owner `Project` model
  limitation noted for Quantum Engineer's embedding discovery).
