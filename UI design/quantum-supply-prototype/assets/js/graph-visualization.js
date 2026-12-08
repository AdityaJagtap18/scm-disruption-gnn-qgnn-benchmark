/*
  Supply-chain network rendering: a deterministic, tiered (layered) graph —
  Suppliers -> Manufacturers -> Distributors -> Retailers, drawn as an SVG.
  Used by the Data Engineer (synthetic generator, graph studio) and the
  Supply Chain SME (control tower, supplier risk) personas.
*/
const QSCGraph = (() => {
  function mulberry32(seed) {
    return function () {
      seed |= 0; seed = (seed + 0x6D2B79F5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function riskFor(rand) {
    const r = rand();
    if (r < 0.10) return 'high';
    if (r < 0.32) return 'medium';
    return 'low';
  }

  /**
   * Build a deterministic tiered graph.
   * config: { tiers: [{key,label,count}], seed, edgeProbAdjacent, edgeProbSkip, disruptionProbability }
   */
  function buildGraph(config) {
    const rand = mulberry32(config.seed ?? 42);
    const tiers = config.tiers;
    const nodes = [];
    tiers.forEach((tier, ti) => {
      for (let i = 0; i < tier.count; i++) {
        nodes.push({
          id: `${tier.key}-${i}`,
          tier: ti,
          tierKey: tier.key,
          tierLabel: tier.label,
          label: `${tier.label.replace(/s$/, '')} ${i + 1}`,
          risk: riskFor(rand),
          disrupted: rand() < (config.disruptionProbability ?? 0.08),
        });
      }
    });

    const byTier = tiers.map((t, ti) => nodes.filter((n) => n.tier === ti));
    const edges = [];
    const edgeProbAdjacent = config.edgeProbAdjacent ?? 0.35;
    const edgeProbSkip = config.edgeProbSkip ?? 0.06;

    for (let ti = 0; ti < byTier.length - 1; ti++) {
      byTier[ti].forEach((source) => {
        byTier[ti + 1].forEach((target) => {
          if (rand() < edgeProbAdjacent) edges.push({ source: source.id, target: target.id, kind: 'flow' });
        });
      });
    }
    for (let ti = 0; ti < byTier.length - 2; ti++) {
      byTier[ti].forEach((source) => {
        byTier[ti + 2].forEach((target) => {
          if (rand() < edgeProbSkip) edges.push({ source: source.id, target: target.id, kind: 'skip' });
        });
      });
    }
    // Guarantee every node (other than the first tier) has at least one inbound edge
    for (let ti = 1; ti < byTier.length; ti++) {
      byTier[ti].forEach((n) => {
        const hasInbound = edges.some((e) => e.target === n.id);
        if (!hasInbound && byTier[ti - 1].length) {
          const src = byTier[ti - 1][Math.floor(rand() * byTier[ti - 1].length)];
          edges.push({ source: src.id, target: n.id, kind: 'flow' });
        }
      });
    }

    const possiblePairs = byTier.slice(0, -1).reduce((sum, t, i) => sum + t.length * byTier[i + 1].length, 0);
    const density = possiblePairs ? edges.length / possiblePairs : 0;

    return { nodes, edges, byTier, stats: { nodeCount: nodes.length, edgeCount: edges.length, density, tiers } };
  }

  const RISK_COLOR = { low: 'var(--status-success-fg)', medium: 'var(--status-warning-fg)', high: 'var(--status-danger-fg)' };
  const TIER_COLOR = ['#2f71b0', '#5a4fc4', '#c17a3b', '#1e7a46', '#ad2e26'];

  function render(svg, graph, opts = {}) {
    const { byTier } = graph;
    const colorBy = opts.colorBy || 'tier'; // 'tier' | 'risk'
    const width = opts.width || 900;
    const tierGap = width / byTier.length;
    // Fixed canvas height regardless of node count — large tiers get tighter
    // spacing and smaller markers instead of stretching the whole canvas.
    const height = opts.height || 440;
    const topPad = 34, bottomPad = 16;
    const usableH = height - topPad - bottomPad;
    const maxCount = Math.max(...byTier.map((t) => t.length), 1);
    const nodeR = Math.max(2.2, Math.min(opts.nodeRadius || 7, usableH / maxCount / 2.4));

    const ns = 'http://www.w3.org/2000/svg';
    const el = (tag, attrs) => {
      const n = document.createElementNS(ns, tag);
      Object.entries(attrs || {}).forEach(([k, v]) => n.setAttribute(k, v));
      return n;
    };

    svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
    svg.innerHTML = '';
    const pos = {};
    byTier.forEach((tierNodes, ti) => {
      const x = tierGap * ti + tierGap / 2;
      const rowGap = tierNodes.length ? usableH / tierNodes.length : usableH;
      tierNodes.forEach((n, i) => { pos[n.id] = { x, y: topPad + rowGap * (i + 0.5) }; });

      const label = el('text', { x, y: 18, 'text-anchor': 'middle', class: 'graph-tier-label' });
      label.textContent = `${graph.stats.tiers[ti].label} (${tierNodes.length})`;
      svg.appendChild(label);
    });

    const edgeLayer = el('g', { class: 'graph-edges' });
    svg.appendChild(edgeLayer);
    graph.edges.forEach((e) => {
      const a = pos[e.source], b = pos[e.target];
      if (!a || !b) return;
      const mx = (a.x + b.x) / 2;
      const path = el('path', {
        d: `M ${a.x} ${a.y} C ${mx} ${a.y}, ${mx} ${b.y}, ${b.x} ${b.y}`,
        class: `graph-edge graph-edge-${e.kind}`,
        'data-source': e.source,
        'data-target': e.target,
      });
      edgeLayer.appendChild(path);
    });

    const nodeLayer = el('g', { class: 'graph-nodes' });
    svg.appendChild(nodeLayer);
    graph.nodes.forEach((n) => {
      const p = pos[n.id];
      if (!p) return;
      const g = el('g', { class: 'graph-node', 'data-id': n.id, transform: `translate(${p.x},${p.y})` });
      const color = colorBy === 'risk' ? RISK_COLOR[n.risk] : TIER_COLOR[n.tier % TIER_COLOR.length];
      const circle = el('circle', { r: nodeR, fill: color, class: 'graph-node-circle' });
      g.appendChild(circle);
      if (n.disrupted) {
        const ring = el('circle', { r: nodeR + 4, class: 'graph-node-alert-ring' });
        g.appendChild(ring);
      }
      g.style.cursor = 'pointer';
      g.addEventListener('click', () => opts.onNodeClick && opts.onNodeClick(n, graph));
      nodeLayer.appendChild(g);
    });

    return { width, height, pos };
  }

  return { buildGraph, render, mulberry32, riskFor };
})();
