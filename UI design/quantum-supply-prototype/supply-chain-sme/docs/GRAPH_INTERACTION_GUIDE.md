# Graph Interaction Guide — Supply Chain SME Workspace

This guide documents how the interactive graph and map visualizations in the
Supply Chain SME workspace behave, for anyone building the production
version against a real backend. It covers the shared interaction model
(`assets/js/sme-graph.js`, `assets/js/sme-viz.js`) and how each screen uses it.

## Shared interaction model (Cytoscape.js screens)

All node-link graphs (Network Explorer's 5 tabs, Risk Propagation) are built
with Cytoscape.js through `SMEGraph.create()`, which gives every graph the
same baseline behavior:

| Capability | How it works |
|---|---|
| **Zoom / pan** | Native Cytoscape mouse-wheel zoom and drag-to-pan. `wheelSensitivity: 0.25`, zoom clamped to `[0.3, 2.5]`. |
| **Node selection** | Click (`tap`) a node → `onNodeClick(data, element, cy)` fires. Screens use this to populate a side "Entity details" / "Impact summary" panel. |
| **Edge selection** | `onEdgeClick` is supported by the wrapper; currently used implicitly (edges carry `source`/`target`/`kind` data for path/traversal logic) rather than a dedicated edge-detail panel — a natural next step for the production build. |
| **Background click** | Clicking empty canvas fires `onBackgroundClick(cy)`, used to clear a selection. |
| **Risk-based coloring** | Nodes carry a `riskLevel` data field (`high` / `medium` / `low`) driving **border** color always, and **fill** color when `colorMode="risk"`. |
| **Tier-based coloring** | Nodes carry a `kind` field (`supplier`/`component`/`product`/`plant`/`order`); fill color defaults to a kind/tier palette when `colorMode="tier"`. |
| **Dependency highlighting** | `SMEGraph.highlightNeighborhood(cy, nodeId, hops)` dims every element outside the N-hop neighborhood of the selected node and marks the node itself `.selected-entity`. |
| **Upstream/downstream traversal** | Modeled as directed edges (e.g. `kind: "upstream"`, `"produces"`, `"used_in"`, `"built_at"`, `"ordered_as"`). The Dependency Graph tab and Risk Propagation build these edges explicitly from `SMEData` relationship helpers so direction is always meaningful, not just visual. |
| **Path inspection** | `SMEGraph.highlightPath(cy, fromId, toId)` runs Cytoscape's built-in (unweighted) Dijkstra and adds a `.path-highlight` class to the resulting route. In the Dependency Graph tab, click one node then another to inspect the path between them. |
| **Impact summaries** | Rendered as plain HTML in a side panel next to the graph — counts of affected components/products/plants/orders, derived from `SMEData.downstreamImpact()`. |
| **Legends** | `SMEGraph.legendHTML(items)` renders a simple colored-dot legend strip under each graph; every graph screen defines its own legend items appropriate to what it displays. |
| **Configurable layouts** | A `<select>` control calls `SMEGraph.runLayout(cy, name)`. Supported: `breadthfirst` (tiered/hierarchical — default for directed flows), `cose` (force-directed), `concentric`, `grid`. No extra layout plugin is used, to keep the CDN dependency surface small; `cose-bilkent` or `dagre` would be reasonable additions for the production build if denser graphs need better auto-layout. |
| **Search / filter** | Network Explorer's Multi-Tier tab has a text input that dims every node whose label doesn't match, un-dimming matches and their connected edges — a simple client-side filter, not a backend query. |

## Per-screen interaction notes

- **Network Explorer — Multi-Tier Network**: color-mode toggle (Tier/Risk),
  layout switch, text search, click-to-inspect. Shows the whole supplier↔plant
  network at once.
- **Network Explorer — Dependency Graph**: a supplier picker rebuilds the
  graph around one focal supplier (its upstream source, its components,
  the products using them, the plants building those products, and the
  orders for those materials). Click two nodes in sequence to see the path
  between them.
- **Network Explorer — Supplier ↔ Plant**: bipartite graph; edge width is
  mapped to `weight` (shared product count) via `mapData`, a direct, honest
  way to show concentration risk — thin edges mean diversified supply,
  thick edges mean concentration.
- **Network Explorer — BOM Graph**: `breadthfirst` tree rooted at products;
  components are colored by **their producing supplier's risk**, not their
  own (components don't have independent risk scores) — this is the
  intended behavior, not a bug, and is called out in the legend.
- **Network Explorer — Order Dependency**: orders colored by status
  (at-risk/delayed/on-track), linked to their material and destination
  (a plant, or another supplier for internal orders).
- **Risk Propagation**: the same dependency graph as above, but revealed
  wave-by-wave (`wave: 0..4` data field per node) via a "Play propagation"
  button or a clickable wave-progress track, to narrate how a disruption
  cascades rather than showing the end state immediately.
- **Plants & Logistics (regional map)**: *not* Cytoscape — a hand-built SVG
  via `SMEViz.renderRegionalMap()`, grouping suppliers/plants into three
  stylized region zones (no real geo-projection or map tiles). Click a
  marker to highlight its direct connections, implemented the same way as
  the Cytoscape dimming pattern (`.dimmed` / `.selected` classes) for
  visual consistency, just applied to plain SVG elements instead of
  Cytoscape elements.

## Cross-view navigation

Every page that can be entered "about a supplier" reads a `?supplier=<id>`
query parameter via `SMEData.getContextSupplierId()`:

- `supplier-intelligence.html?supplier=X` auto-opens X's explainability drawer.
- `network-explorer.html?supplier=X` jumps straight to the Dependency Graph
  tab with X preselected.
- `risk-propagation.html?supplier=X` preselects X as the propagation trigger.
- `scenario-simulation.html?supplier=X` preselects X in the Supplier
  Disruption fields.
- `plants-logistics.html?supplier=X` auto-selects X's marker on the map.

This is what makes "select a supplier once, then move between views without
re-searching" work in the prototype — `SMEData.linkToSupplier(page, id)`
is the single helper every page uses to build these links consistently.
