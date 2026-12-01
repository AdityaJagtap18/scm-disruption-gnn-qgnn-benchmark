# Data Entities and Relationships — Supply Chain SME Workspace

The prototype's mock dataset lives entirely in `assets/js/sme-data.js` as a
single source of truth (`SMEData`), so every screen's entities and
relationships are consistent with each other. This document describes the
entity model as implemented, and which visualization consumes which
entities/relationships — intended as the starting point for the real data
model and API design.

## Entities

| Entity | Prototype fields | Notes for production |
|---|---|---|
| **Supplier** | `id, name, tier (1-3), region, category, risk (0-1), criticality (Low/Medium/High), leadTimeDays, spend` | `risk` is the GNN/QGNN model's output probability; `criticality` is a business-assigned attribute (procurement policy), deliberately tracked **separately** from `risk` throughout the UI (see Explainability below). |
| **Component** (raw material or part) | `id, name, type (Raw material/Component), supplierId` | One primary producing supplier per component in this prototype; production could allow multi-sourcing (n:n). |
| **Product** (finished good) | `id, name, bom: [componentId]` | `bom` is a flat list in the prototype; production BOMs are usually versioned, nested (sub-assemblies) and quantity-per-unit aware. |
| **Plant** | `id, name, region, utilization (0-1), products: [productId]` | Plant→product is which products are *built* there, used to derive plant→supplier exposure transitively via each product's BOM. |
| **Order** (purchase order) | `id, supplierId, code (component or product id), destination (plantId or supplierId), qty, due, status, internal?` | `destination` is polymorphic (a plant for normal orders, another supplier for inter-supplier orders like raw-material purchases) — flagged via `internal: true`. |
| **Inventory record** | `code, onHand, dos (days of supply)` | Keyed 1:1 to a component or product code; production would track this per warehouse/location, not just per SKU. |

## Relationships

| Relationship | Direction | Modeled as | Used by |
|---|---|---|---|
| Supplier → Component | produces | `component.supplierId` | BOM Graph, Dependency Graph, Risk Propagation, Supplier↔Plant |
| Supplier → Supplier | upstream dependency | `supplierUpstream[]` edge list (e.g. Omicron → Meridian) | Dependency Graph, Risk Propagation, Supplier Intelligence ("upstream risk contributors") |
| Component → Product | used in (BOM) | `product.bom[]` | BOM Graph, Dependency Graph, Risk Propagation, Inventory Sankey |
| Product → Plant | built at | `plant.products[]` | Multi-Tier Network, Supplier↔Plant, Dependency Graph, Plants & Logistics map |
| Component/Product → Order | ordered as | `order.code` | Order Dependency Graph, Procurement & Order Intelligence |
| Order → Plant/Supplier | delivered to | `order.destination` | Order Dependency Graph, Procurement & Order Intelligence |
| Component/Product → Inventory | tracked as | `inventorySeed[code]` | Inventory & Product Intelligence, Supplier Intelligence ("inventory exposure") |

All "downstream impact" views (Supplier Intelligence, Risk Propagation,
Network Explorer's Dependency tab) derive from one traversal implemented
once — `SMEData.downstreamImpact(supplierId)` — which walks
Supplier → Component → Product → Plant → Order → Inventory in that order,
plus `SMEData.upstreamOf(supplierId)` for the reverse supplier→supplier
direction. Production should expose this as a graph-traversal query
(e.g. a graph database or a precomputed adjacency service), not
re-implement it per screen.

## Visualization → entity/relationship map

| Visualization | Screen | Entities | Relationships |
|---|---|---|---|
| Multi-tier supply-chain network | Network Explorer | Supplier, Plant | Supplier→Plant (derived via Component/Product) |
| Upstream/downstream dependency graph | Network Explorer | Supplier, Component, Product, Plant, Order | All (full chain) |
| Cascading risk propagation graph | Risk Propagation | Supplier, Component, Product, Plant, Order | All (full chain, wave-tagged) |
| Product/BOM dependency graph | Network Explorer | Component, Product | Component→Product |
| Supplier-to-plant relationship graph | Network Explorer | Supplier, Plant | Supplier→Plant (weighted by shared product count) |
| Order dependency graph | Network Explorer | Order, Component/Product, Plant/Supplier | Component/Product→Order, Order→destination |
| Geographic supply-chain network map | Plants & Logistics | Supplier, Plant | Supplier→Plant |
| Material/inventory flow Sankey | Inventory & Product Intelligence | Supplier, Component, Product, Plant | Supplier→Component→Product→Plant, weighted by order qty |
| Risk probability vs. business criticality scatter | Supplier Intelligence | Supplier | — (two independent supplier attributes) |
| Supplier concentration analysis | Supplier Intelligence | Supplier | — (ranked by `spend`) |
| Inventory coverage & stockout forecast | Inventory & Product Intelligence | Component/Product, Inventory record | Component/Product→Inventory |
| Disruption/mitigation scenario comparison | Scenario Simulation | Supplier, Plant, Product (as scenario targets) | Used indirectly — severity heuristics, not graph traversal |
| Historical/projected risk timelines | Historical & Predictive Analytics | Supplier (aggregate) | — (time series) |
| Geographic/tier-based risk heatmaps | Historical & Predictive Analytics | Supplier | Supplier.region × Supplier.tier; Supplier × week |

## What's intentionally out of scope for this prototype

- No persistence — selections live in the URL (`?supplier=`) or page state, not a database.
- No real geocoding — the "geographic" map is three stylized region zones, not lat/long.
- No multi-sourcing (a component has exactly one producing supplier) — production should model this as n:n.
- No BOM quantities, versions, or effectivity dates.
- No real statistical forecasting — inventory/risk projections are linear heuristics, clearly labeled as illustrative in-page.
