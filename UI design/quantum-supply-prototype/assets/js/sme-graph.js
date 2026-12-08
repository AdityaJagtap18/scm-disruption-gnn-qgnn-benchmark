/*
  Cytoscape.js wrapper for the Supply Chain SME graph screens.
  Provides consistent styling (risk/tier coloring), legends, layout
  switching, neighborhood highlighting and path inspection so every
  graph screen (Network Explorer, Risk Propagation, Supplier-Plant,
  BOM, Order Dependency) behaves the same way.
*/
const SMEGraph = (() => {
  const RISK_COLORS = { high: '#ad2e26', medium: '#93620b', low: '#1e7a46' };
  const TIER_COLORS = { supplier: '#2f71b0', component: '#5a4fc4', product: '#c17a3b', plant: '#1e7a46', order: '#786f61' };

  function baseStyle() {
    return [
      { selector: 'node', style: {
        'background-color': '#948c7e',
        'label': 'data(label)',
        'font-size': 10,
        'font-family': 'Inter, sans-serif',
        'color': '#332c26',
        'text-valign': 'bottom',
        'text-margin-y': 6,
        'width': 26, 'height': 26,
        'border-width': 2, 'border-color': '#ffffff',
        'transition-property': 'opacity, background-color, border-color, width, height',
        'transition-duration': 150,
      } },
      { selector: 'node[kind="supplier"]', style: { 'shape': 'ellipse', 'background-color': TIER_COLORS.supplier } },
      { selector: 'node[kind="component"]', style: { 'shape': 'round-diamond', 'background-color': TIER_COLORS.component, 'width': 20, 'height': 20 } },
      { selector: 'node[kind="product"]', style: { 'shape': 'round-rectangle', 'background-color': TIER_COLORS.product, 'width': 30, 'height': 24 } },
      { selector: 'node[kind="plant"]', style: { 'shape': 'round-tag', 'background-color': TIER_COLORS.plant, 'width': 28, 'height': 28 } },
      { selector: 'node[kind="order"]', style: { 'shape': 'round-triangle', 'background-color': TIER_COLORS.order, 'width': 18, 'height': 18 } },
      { selector: 'node[riskLevel="high"]', style: { 'border-color': RISK_COLORS.high, 'border-width': 3 } },
      { selector: 'node[riskLevel="medium"]', style: { 'border-color': RISK_COLORS.medium, 'border-width': 3 } },
      { selector: 'node[riskLevel="low"]', style: { 'border-color': RISK_COLORS.low, 'border-width': 3 } },
      { selector: 'node[colorMode="risk"][riskLevel="high"]', style: { 'background-color': RISK_COLORS.high } },
      { selector: 'node[colorMode="risk"][riskLevel="medium"]', style: { 'background-color': RISK_COLORS.medium } },
      { selector: 'node[colorMode="risk"][riskLevel="low"]', style: { 'background-color': RISK_COLORS.low } },
      { selector: 'edge', style: {
        'width': 1.4, 'line-color': '#cfc9c0', 'target-arrow-color': '#cfc9c0',
        'target-arrow-shape': 'triangle', 'arrow-scale': 0.7,
        'curve-style': 'bezier', 'opacity': 0.75,
      } },
      { selector: 'edge[kind="upstream"]', style: { 'line-style': 'dashed', 'line-color': '#c84f3d', 'target-arrow-color': '#c84f3d' } },
      { selector: '.dimmed', style: { 'opacity': 0.12 } },
      { selector: 'node.selected-entity', style: { 'border-width': 4, 'border-color': '#332c26' } },
      { selector: '.path-highlight', style: { 'opacity': 1, 'line-color': '#2f71b0', 'target-arrow-color': '#2f71b0', 'width': 3 } },
      { selector: 'node.path-highlight', style: { 'border-color': '#2f71b0', 'border-width': 4 } },
    ];
  }

  function create(container, elements, opts = {}) {
    const cy = window.cytoscape({
      container,
      elements,
      style: baseStyle(),
      layout: { name: opts.layout || 'breadthfirst', directed: true, padding: 24, spacingFactor: opts.spacingFactor || 1.1 },
      wheelSensitivity: 0.25,
      minZoom: 0.3,
      maxZoom: 2.5,
    });

    if (opts.onNodeClick) {
      cy.on('tap', 'node', (e) => opts.onNodeClick(e.target.data(), e.target, cy));
    }
    if (opts.onEdgeClick) {
      cy.on('tap', 'edge', (e) => opts.onEdgeClick(e.target.data(), e.target, cy));
    }
    cy.on('tap', (e) => { if (e.target === cy) opts.onBackgroundClick && opts.onBackgroundClick(cy); });

    return cy;
  }

  function runLayout(cy, name) {
    cy.layout({ name, directed: true, padding: 24, spacingFactor: 1.1 }).run();
  }

  /** Dim everything except the given node and its connected neighborhood (1 or more hops). */
  function highlightNeighborhood(cy, nodeId, hops = 1) {
    cy.elements().removeClass('dimmed selected-entity path-highlight');
    if (!nodeId) return;
    let frontier = cy.getElementById(nodeId);
    let neighborhood = frontier;
    for (let i = 0; i < hops; i++) {
      neighborhood = neighborhood.union(neighborhood.closedNeighborhood());
    }
    cy.elements().difference(neighborhood).addClass('dimmed');
    cy.getElementById(nodeId).addClass('selected-entity');
  }

  function clearHighlight(cy) {
    cy.elements().removeClass('dimmed selected-entity path-highlight');
  }

  /** Highlight the shortest path between two node ids (BFS via Dijkstra, unweighted). */
  function highlightPath(cy, fromId, toId) {
    cy.elements().removeClass('path-highlight');
    const dijkstra = cy.elements().dijkstra({ root: `#${CSS.escape(fromId)}`, directed: false });
    const path = dijkstra.pathTo(cy.getElementById(toId));
    path.addClass('path-highlight');
    return path;
  }

  function legendHTML(items) {
    // items: [{ color, label, shape? }]
    return items.map((it) => `<span style="display:inline-flex;align-items:center;gap:5px;margin-right:14px;font-size:11.5px;color:var(--text-secondary);">
      <span style="width:10px;height:10px;border-radius:${it.shape === 'square' ? '3px' : '50%'};background:${it.color};display:inline-block;"></span>${it.label}</span>`).join('');
  }

  return { create, runLayout, highlightNeighborhood, clearHighlight, highlightPath, legendHTML, RISK_COLORS, TIER_COLORS };
})();
