# Visualization → Future Backend API Mapping

Every visualization in the SME workspace currently reads from the static
`SMEData` module. This table sketches the API surface the production
backend would need to replace it, so the frontend's data-fetching layer
can be swapped in without redesigning the screens. Endpoints are
illustrative (REST-shaped for readability); a GraphQL or graph-database
query API would cover the same needs, arguably better for the traversal-
heavy endpoints.

| Visualization / Screen | Suggested endpoint(s) | Key params | Response shape (sketch) | Notes |
|---|---|---|---|---|
| Executive Control Tower KPIs | `GET /api/v1/network/summary` | `projectId` | `{ supplierCount, highRiskCount, atRiskSkuCount, openOrderCount, activeAlertCount }` | Aggregate counts; likely a materialized view refreshed on a schedule, not computed live. |
| Top disruption risks table | `GET /api/v1/suppliers?sort=-risk&limit=5` | `sort, limit` | `{ items: [{id, name, tier, risk, affectedPlantCount}] }` | |
| Multi-tier supply-chain network | `GET /api/v1/graph/network?view=multi-tier` | `tierFilter?, regionFilter?` | `{ nodes: [...], edges: [...] }` (Cytoscape elements JSON) | Backend should return pre-shaped Cytoscape/D3-compatible elements to avoid client-side graph assembly at scale. |
| Upstream/downstream dependency graph | `GET /api/v1/suppliers/{id}/dependency-graph` | `hops? (default: full chain)` | `{ nodes, edges, waves? }` | `waves` optional, reused by Risk Propagation. |
| Cascading risk propagation graph | `GET /api/v1/suppliers/{id}/risk-propagation` | `maxWaves?` | `{ nodes: [{...,wave}], edges: [...], impactByWave: [{wave, components, products, plants, orders}] }` | Production version would weight each hop by a learned failure-propagation probability, not a flat traversal. |
| Product/BOM dependency graph | `GET /api/v1/products/{id}/bom` or `GET /api/v1/bom/graph` | `productId?` (all products if omitted) | `{ nodes, edges }` | Should support BOM versioning (`?asOf=date` or `?bomVersion=`). |
| Supplier-to-plant relationship graph | `GET /api/v1/graph/supplier-plant` | — | `{ nodes, edges: [{source, target, weight}] }` | `weight` = shared product/order count, computed server-side. |
| Order dependency graph | `GET /api/v1/orders/graph` | `status?, supplierId?, plantId?` | `{ nodes, edges }` | Filterable; current prototype shows all tracked orders unfiltered. |
| Geographic supply-chain network map | `GET /api/v1/suppliers/geo` + `GET /api/v1/plants/geo` | `region?` | `{ suppliers: [{id,name,risk,lat,lng}], plants: [{id,name,lat,lng}] }` | Production should return real coordinates; frontend would then swap the stylized SVG for a real map layer (e.g. MapLibre/Leaflet). |
| Material/inventory flow Sankey | `GET /api/v1/flows/material?groupBy=supplier,component,product,plant` | `dateRange?` | `{ nodes: [{name}], links: [{source,target,value}] }` | `value` should be real shipped/ordered quantity over the period, not the prototype's order-count heuristic. |
| Risk probability vs. criticality scatter | `GET /api/v1/suppliers?fields=risk,criticality` | — | `{ items: [{id,name,risk,criticality}] }` | |
| Supplier concentration analysis | `GET /api/v1/suppliers?sort=-spend&limit=5` or `GET /api/v1/analytics/concentration` | `metric=spend|volume` | `{ items: [{supplierId,name,share}] }` | Consider returning a Herfindahl-Hirschman Index alongside the top-N breakdown. |
| Inventory coverage & stockout forecast | `GET /api/v1/inventory/{code}/forecast` | `horizonWeeks?` | `{ code, history: [...], forecast: [{week, projectedDos, confidenceLow, confidenceHigh}] }` | Should come from a real forecasting model with confidence intervals — the prototype's linear decay has neither. |
| Disruption/mitigation scenario comparison | `POST /api/v1/scenarios/simulate` | `{ disruptions: [{type, targetId, severity}], applyMitigation }` | `{ baseline: [...], disruption: [...], mitigated: [...], assumptions: [...] }` | This should be a real simulation call (async job + polling, likely), not a synchronous heuristic — the prototype is explicit that it is not one yet. |
| Historical/projected risk timelines | `GET /api/v1/analytics/risk-timeline` | `horizonWeeks?, lookbackWeeks?` | `{ historical: [{week, risk}], projected: [{week, risk, confidence}] }` | |
| Geographic/tier-based risk heatmaps | `GET /api/v1/analytics/risk-heatmap?dimension=region-tier` and `?dimension=supplier-week` | `dimension, topN?` | `{ xCategories, yCategories, cells: [[x,y,value]] }` | Shape chosen to match ECharts' heatmap series directly. |
| Supplier explainability (risk, criticality, upstream/downstream, affected products/facilities, at-risk orders, inventory exposure, provenance, mitigations) | `GET /api/v1/suppliers/{id}/explain` | — | `{ predictedRisk, businessCriticality, upstreamContributors, downstreamExposure, affectedProducts, affectedPlants, atRiskOrders, inventoryExposure, provenance: {model, circuitConfig}, suggestedMitigations }` | This is the single most important endpoint to get right — it backs the Supplier Intelligence drawer and should be the canonical "why" for any risk score shown anywhere in the product. `predictedRisk` and `businessCriticality` must stay separate fields, never merged into one score, per the explainability requirement. |
| Action Center recommendations | `GET /api/v1/recommendations?status=pending` / `POST /api/v1/recommendations/{id}/decision` | `status; {decision: approve\|reject}` | `{ items: [{id, text, relatedSupplierId, estImpact, confidence}] }` / `{ ok, historyEntry }` | Recommendations should carry a `sourceModule` (e.g. `risk-propagation`, `scenario-simulation`) so Action Center can show provenance, which the prototype currently only implies via static copy. |

## Cross-cutting notes for the API design

- **Keep risk probability and business criticality as separate fields everywhere** — several UI surfaces (scatter plot, explainability drawer, supplier table) depend on being able to show both independently.
- **Every graph endpoint should return pre-shaped node/edge JSON** (not raw relational rows) so the frontend's Cytoscape/ECharts calls stay thin, matching how `SMEData` + `SMEGraph`/`SMEViz` are split today (data vs. rendering).
- **The `?supplier=` cross-view pattern should become a real "selected entity" context** — e.g. a lightweight `GET /api/v1/context/{entityType}/{id}/summary` the frontend can call once and reuse across screens, instead of each screen independently deriving it from the full dataset as the prototype does.
