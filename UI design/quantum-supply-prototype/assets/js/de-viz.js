/*
  Data Engineer-specific visualization helpers: a pipeline execution DAG
  (plain SVG, status-colored, clickable steps) and small graph-statistics
  utilities (degree distribution, connected components) shared by the
  Dataset Explorer and Graph Construction Studio screens.
*/
const DEViz = (() => {
  const STATUS_COLOR = { completed: 'var(--status-success-fg)', running: 'var(--status-info-fg)', failed: 'var(--status-danger-fg)', pending: 'var(--n-300)' };

  function renderPipelineDAG(container, steps, opts = {}) {
    container.innerHTML = '';
    steps.forEach((s, i) => {
      if (i > 0) {
        const arrow = document.createElement('div');
        arrow.className = 'dag-arrow';
        arrow.innerHTML = '<i data-lucide="arrow-right"></i>';
        container.appendChild(arrow);
      }
      const node = document.createElement('div');
      node.className = `dag-step dag-step-${s.status}`;
      node.setAttribute('data-key', s.key);
      node.innerHTML = `
        <div class="dag-step-icon"><i data-lucide="${s.icon}"></i></div>
        <div class="dag-step-name">${s.name}</div>
        <div class="dag-step-meta">${s.status === 'running' ? '<span class="dag-spinner"></span>Running' : s.status === 'failed' ? 'Failed' : s.status === 'pending' ? 'Pending' : s.duration}</div>`;
      node.addEventListener('click', () => opts.onStepClick && opts.onStepClick(s));
      container.appendChild(node);
    });
    window.lucide && window.lucide.createIcons();
  }

  /** Degree distribution: { degree: count } sorted by degree, from a QSCGraph-style {nodes, edges}. */
  function degreeDistribution(graph) {
    const deg = {};
    graph.nodes.forEach((n) => (deg[n.id] = 0));
    graph.edges.forEach((e) => { deg[e.source] = (deg[e.source] || 0) + 1; deg[e.target] = (deg[e.target] || 0) + 1; });
    const buckets = {};
    Object.values(deg).forEach((d) => { buckets[d] = (buckets[d] || 0) + 1; });
    const degrees = Object.keys(buckets).map(Number).sort((a, b) => a - b);
    return { labels: degrees.map(String), counts: degrees.map((d) => buckets[d]), isolated: buckets[0] || 0, raw: deg };
  }

  /** Connected components via union-find over an edge list. */
  function connectedComponents(graph) {
    const parent = {};
    const find = (x) => { while (parent[x] !== x) { parent[x] = parent[parent[x]]; x = parent[x]; } return x; };
    const union = (a, b) => { const ra = find(a), rb = find(b); if (ra !== rb) parent[ra] = rb; };
    graph.nodes.forEach((n) => (parent[n.id] = n.id));
    graph.edges.forEach((e) => union(e.source, e.target));
    const sizes = {};
    graph.nodes.forEach((n) => { const r = find(n.id); sizes[r] = (sizes[r] || 0) + 1; });
    const componentSizes = Object.values(sizes).sort((a, b) => b - a);
    return { count: componentSizes.length, sizes: componentSizes, largestFraction: componentSizes[0] / graph.nodes.length };
  }

  function duplicateEdgeCount(graph) {
    const seen = new Set();
    let dupes = 0;
    graph.edges.forEach((e) => {
      const key = `${e.source}__${e.target}`;
      if (seen.has(key)) dupes++; else seen.add(key);
    });
    return dupes;
  }

  return { renderPipelineDAG, degreeDistribution, connectedComponents, duplicateEdgeCount, STATUS_COLOR };
})();
