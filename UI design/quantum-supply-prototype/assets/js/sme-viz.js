/*
  Additional visualization helpers for the Supply Chain SME workspace:
  ECharts-based Sankey (material flow) and heatmap (tier x region risk),
  plus a stylized (non-literal) regional network map built in plain SVG —
  no geo-JSON/world-map dependency, since exact cartography isn't the point.
*/
const SMEViz = (() => {
  function initSankey(container, nodes, links) {
    const chart = window.echarts.init(container);
    chart.setOption({
      tooltip: { trigger: 'item', triggerOn: 'mousemove' },
      series: [{
        type: 'sankey',
        emphasis: { focus: 'adjacency' },
        data: nodes.map((n) => ({ name: n.name, itemStyle: { color: n.color || '#2f71b0' } })),
        links,
        lineStyle: { color: 'gradient', curveness: 0.5, opacity: 0.35 },
        label: { fontFamily: 'Inter', fontSize: 11, color: '#332c26' },
        nodeWidth: 14, nodeGap: 10,
      }],
    });
    new ResizeObserver(() => chart.resize()).observe(container);
    return chart;
  }

  function initHeatmap(container, xCats, yCats, data, opts = {}) {
    const chart = window.echarts.init(container);
    const max = opts.max ?? Math.max(...data.map((d) => d[2]), 1);
    const min = opts.min ?? 0;
    const longestLabel = Math.max(...yCats.map((y) => String(y).length), 4);
    const leftMargin = opts.left ?? Math.min(170, Math.max(90, longestLabel * 6.5));
    const colors = min < 0 ? ['#235a8d', '#e9f5ee', '#ad2e26'] : ['#e9f5ee', '#fdf3e0', '#ad2e26'];
    chart.setOption({
      tooltip: { position: 'top' },
      grid: { left: leftMargin, right: 20, top: 20, bottom: 40 },
      xAxis: { type: 'category', data: xCats, axisLabel: { fontFamily: 'Inter', fontSize: 11 }, splitArea: { show: true } },
      yAxis: { type: 'category', data: yCats, axisLabel: { fontFamily: 'Inter', fontSize: 11 }, splitArea: { show: true } },
      visualMap: {
        min, max, calculable: false, orient: 'horizontal', left: 'center', bottom: 0,
        inRange: { color: colors },
        textStyle: { fontFamily: 'Inter', fontSize: 10 },
      },
      series: [{ type: 'heatmap', data, label: { show: true, fontFamily: 'Inter', fontSize: 10 } }],
    });
    new ResizeObserver(() => chart.resize()).observe(container);
    return chart;
  }

  // ---------------- Stylized regional network map ----------------
  const REGIONS = {
    'North America': { x: 90, w: 230 },
    'Europe': { x: 360, w: 200 },
    'Asia Pacific': { x: 600, w: 230 },
  };

  function renderRegionalMap(svg, { suppliers, plants, edges, onNodeClick }) {
    const ns = 'http://www.w3.org/2000/svg';
    const el = (tag, attrs) => { const n = document.createElementNS(ns, tag); Object.entries(attrs || {}).forEach(([k, v]) => n.setAttribute(k, v)); return n; };
    const width = 860, height = 420;
    svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
    svg.innerHTML = '';

    const pos = {};
    Object.entries(REGIONS).forEach(([region, box]) => {
      const zone = el('rect', { x: box.x, y: 50, width: box.w, height: 320, rx: 16, class: 'geo-region-zone' });
      svg.appendChild(zone);
      const label = el('text', { x: box.x + box.w / 2, y: 36, 'text-anchor': 'middle', class: 'geo-region-label' });
      label.textContent = region;
      svg.appendChild(label);
    });

    // Position plants (top half of each zone) and suppliers (bottom half)
    function layoutGroup(items, region, areaStart, areaEnd) {
      const box = REGIONS[region];
      const rows = items.length;
      items.forEach((item, i) => {
        const y = areaStart + ((areaEnd - areaStart) / (rows + 1)) * (i + 1);
        const x = box.x + box.w / 2;
        pos[item.id] = { x, y };
      });
    }
    ['North America', 'Europe', 'Asia Pacific'].forEach((region) => {
      layoutGroup(plants.filter((p) => p.region === region), region, 70, 190);
      layoutGroup(suppliers.filter((s) => s.region === region), region, 220, 350);
    });

    const edgeLayer = el('g');
    svg.appendChild(edgeLayer);
    edges.forEach(({ from, to }) => {
      const a = pos[from], b = pos[to];
      if (!a || !b) return;
      const path = el('path', { d: `M ${a.x} ${a.y} C ${a.x} ${(a.y + b.y) / 2}, ${b.x} ${(a.y + b.y) / 2}, ${b.x} ${b.y}`, class: 'geo-edge', 'data-from': from, 'data-to': to });
      edgeLayer.appendChild(path);
    });

    const nodeLayer = el('g');
    svg.appendChild(nodeLayer);
    function drawNode(item, kind) {
      const p = pos[item.id];
      if (!p) return;
      const g = el('g', { class: `geo-node geo-node-${kind}`, 'data-id': item.id, transform: `translate(${p.x},${p.y})` });
      const r = kind === 'plant' ? 9 : 7;
      const color = kind === 'plant' ? 'var(--status-success-fg)' : SMEGraph.RISK_COLORS[SMEData.riskLevel(item.risk)];
      g.appendChild(el(kind === 'plant' ? 'rect' : 'circle', kind === 'plant' ? { x: -r, y: -r, width: r * 2, height: r * 2, rx: 3, fill: color } : { r, fill: color }));
      const label = el('text', { x: 0, y: r + 13, 'text-anchor': 'middle', class: 'geo-node-label' });
      label.textContent = item.name.length > 18 ? item.name.slice(0, 16) + '…' : item.name;
      g.appendChild(label);
      g.style.cursor = 'pointer';
      g.addEventListener('click', () => onNodeClick && onNodeClick(item, kind));
      nodeLayer.appendChild(g);
    }
    plants.forEach((p) => drawNode(p, 'plant'));
    suppliers.forEach((s) => drawNode(s, 'supplier'));
  }

  function highlightRegionalMap(svg, supplierId, edges) {
    svg.querySelectorAll('.geo-node').forEach((n) => n.classList.remove('dimmed', 'selected'));
    svg.querySelectorAll('.geo-edge').forEach((e) => e.classList.remove('dimmed', 'path-highlight'));
    if (!supplierId) return;
    const connected = new Set([supplierId]);
    edges.forEach((e) => { if (e.from === supplierId) connected.add(e.to); if (e.to === supplierId) connected.add(e.from); });
    svg.querySelectorAll('.geo-node').forEach((n) => {
      const id = n.getAttribute('data-id');
      if (id === supplierId) n.classList.add('selected');
      else if (!connected.has(id)) n.classList.add('dimmed');
    });
    svg.querySelectorAll('.geo-edge').forEach((e) => {
      const inPath = e.getAttribute('data-from') === supplierId || e.getAttribute('data-to') === supplierId;
      e.classList.toggle('path-highlight', inPath);
      e.classList.toggle('dimmed', !inPath);
    });
  }

  return { initSankey, initHeatmap, renderRegionalMap, highlightRegionalMap };
})();
