/*
  Data Scientist-specific visualization helpers:
  - animated message-passing diagram (plain SVG) for GNN architecture explainability
  - box-plot / violin (lightweight KDE-silhouette) distribution renderer for
    per-seed statistical comparisons
  - a small stats helper (mean/std/quartiles) shared by Statistical Analysis
    and Model Comparison
*/
const DSViz = (() => {
  const ns = 'http://www.w3.org/2000/svg';
  function el(tag, attrs) {
    const n = document.createElementNS(ns, tag);
    Object.entries(attrs || {}).forEach(([k, v]) => n.setAttribute(k, v));
    return n;
  }

  function quantile(sorted, q) {
    const pos = (sorted.length - 1) * q;
    const base = Math.floor(pos), rest = pos - base;
    return sorted[base + 1] !== undefined ? sorted[base] + rest * (sorted[base + 1] - sorted[base]) : sorted[base];
  }
  function stats(values) {
    const sorted = [...values].sort((a, b) => a - b);
    const mean = values.reduce((a, b) => a + b, 0) / values.length;
    const variance = values.reduce((a, b) => a + (b - mean) ** 2, 0) / Math.max(1, values.length - 1);
    const std = Math.sqrt(variance);
    return {
      mean, std, min: sorted[0], max: sorted[sorted.length - 1],
      median: quantile(sorted, 0.5), q1: quantile(sorted, 0.25), q3: quantile(sorted, 0.75),
      ci95: [mean - 1.96 * std / Math.sqrt(values.length), mean + 1.96 * std / Math.sqrt(values.length)],
      sorted,
    };
  }

  /** groups: [{label, values:[...], color}] */
  function renderDistributionPlot(svg, groups, mode = 'box') {
    const width = 820, height = 320, padL = 70, padR = 20, padT = 20, padB = 50;
    const allVals = groups.flatMap(g => g.values);
    const yMin = Math.min(...allVals) - 0.03, yMax = Math.max(...allVals) + 0.03;
    const yScale = (v) => padT + (1 - (v - yMin) / (yMax - yMin)) * (height - padT - padB);
    const colW = (width - padL - padR) / groups.length;

    svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
    svg.innerHTML = '';

    // y-axis gridlines
    for (let i = 0; i <= 4; i++) {
      const v = yMin + (yMax - yMin) * i / 4;
      const y = yScale(v);
      svg.appendChild(el('line', { x1: padL, y1: y, x2: width - padR, y2: y, class: 'dist-grid' }));
      const t = el('text', { x: padL - 8, y: y + 4, 'text-anchor': 'end', class: 'dist-axis-label' });
      t.textContent = v.toFixed(2);
      svg.appendChild(t);
    }

    groups.forEach((g, i) => {
      const cx = padL + colW * (i + 0.5);
      const s = stats(g.values);
      const color = g.color || '#2f71b0';
      const boxW = Math.min(64, colW * 0.4);

      if (mode === 'violin') {
        const bins = 14;
        const counts = new Array(bins).fill(0);
        g.values.forEach((v) => {
          const idx = Math.min(bins - 1, Math.max(0, Math.floor(((v - s.min) / (s.max - s.min || 1)) * bins)));
          counts[idx]++;
        });
        const smoothed = counts.map((c, idx) => (counts[idx - 1] || c) * 0.25 + c * 0.5 + (counts[idx + 1] || c) * 0.25);
        const maxC = Math.max(...smoothed, 1);
        const pts = [];
        for (let b = 0; b < bins; b++) {
          const v = s.min + (s.max - s.min) * (b / (bins - 1));
          const w = (smoothed[b] / maxC) * boxW;
          pts.push([cx - w, yScale(v)]);
        }
        const rpts = [];
        for (let b = bins - 1; b >= 0; b--) {
          const v = s.min + (s.max - s.min) * (b / (bins - 1));
          const w = (smoothed[b] / maxC) * boxW;
          rpts.push([cx + w, yScale(v)]);
        }
        const path = el('path', { d: `M ${[...pts, ...rpts].map(p => p.join(',')).join(' L ')} Z`, class: 'dist-violin', style: `fill:${color}33;stroke:${color};` });
        svg.appendChild(path);
        svg.appendChild(el('line', { x1: cx, y1: yScale(s.median), x2: cx + boxW, y2: yScale(s.median), style: `stroke:${color};stroke-width:2;` }));
      } else {
        // whiskers
        svg.appendChild(el('line', { x1: cx, y1: yScale(s.min), x2: cx, y2: yScale(s.max), class: 'dist-whisker' }));
        svg.appendChild(el('line', { x1: cx - boxW / 4, y1: yScale(s.min), x2: cx + boxW / 4, y2: yScale(s.min), class: 'dist-whisker' }));
        svg.appendChild(el('line', { x1: cx - boxW / 4, y1: yScale(s.max), x2: cx + boxW / 4, y2: yScale(s.max), class: 'dist-whisker' }));
        // box q1-q3
        svg.appendChild(el('rect', { x: cx - boxW / 2, y: yScale(s.q3), width: boxW, height: Math.max(1, yScale(s.q1) - yScale(s.q3)), style: `fill:${color}33;stroke:${color};stroke-width:1.5;` }));
        // median line
        svg.appendChild(el('line', { x1: cx - boxW / 2, y1: yScale(s.median), x2: cx + boxW / 2, y2: yScale(s.median), style: `stroke:${color};stroke-width:2;` }));
        // per-seed jittered points
        const jr = (DSData ? DSData.mulberry32(i * 97 + 3) : Math.random);
        g.values.forEach((v) => {
          const jitter = (typeof jr === 'function' ? jr() : Math.random()) * boxW * 0.5 - boxW * 0.25;
          svg.appendChild(el('circle', { cx: cx + jitter, cy: yScale(v), r: 2.6, style: `fill:${color};opacity:0.55;` }));
        });
      }

      const label = el('text', { x: cx, y: height - padB + 20, 'text-anchor': 'middle', class: 'dist-axis-label' });
      label.textContent = g.label;
      svg.appendChild(label);
    });

    return groups.map(g => ({ label: g.label, ...stats(g.values) }));
  }

  /** Animated message-passing: center node receiving pulses from k neighbors. */
  function renderMessagePassing(svg, opts = {}) {
    const neighborCount = opts.neighborCount || 6;
    const width = 320, height = 320, cx = width / 2, cy = height / 2, R = 110;
    svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
    svg.innerHTML = '';
    const edgeLayer = el('g'); svg.appendChild(edgeLayer);
    const pulseLayer = el('g'); svg.appendChild(pulseLayer);
    const nodeLayer = el('g'); svg.appendChild(nodeLayer);

    const neighborPos = [];
    for (let i = 0; i < neighborCount; i++) {
      const angle = (i / neighborCount) * Math.PI * 2 - Math.PI / 2;
      const x = cx + R * Math.cos(angle), y = cy + R * Math.sin(angle);
      neighborPos.push({ x, y });
      edgeLayer.appendChild(el('line', { x1: cx, y1: cy, x2: x, y2: y, class: 'mp-edge' }));
      const n = el('circle', { cx: x, cy: y, r: 13, class: 'mp-neighbor' });
      nodeLayer.appendChild(n);
    }
    const center = el('circle', { cx, cy, r: 20, class: 'mp-center' });
    nodeLayer.appendChild(center);
    const centerLabel = el('text', { x: cx, y: cy + 36, 'text-anchor': 'middle', class: 'mp-label' });
    centerLabel.textContent = 'target node';
    nodeLayer.appendChild(centerLabel);

    function pulseOnce() {
      neighborPos.forEach((p, i) => {
        const dot = el('circle', { cx: p.x, cy: p.y, r: 5, class: 'mp-pulse' });
        pulseLayer.appendChild(dot);
        const start = performance.now();
        const dur = 700 + i * 40;
        function step(now) {
          const t = Math.min(1, (now - start) / dur);
          dot.setAttribute('cx', p.x + (cx - p.x) * t);
          dot.setAttribute('cy', p.y + (cy - p.y) * t);
          dot.setAttribute('opacity', 1 - t * 0.3);
          if (t < 1) requestAnimationFrame(step);
          else dot.remove();
        }
        requestAnimationFrame(step);
      });
      setTimeout(() => { center.classList.add('mp-center-pulse'); setTimeout(() => center.classList.remove('mp-center-pulse'), 300); }, 650);
    }
    return { pulseOnce };
  }

  // Standard normal CDF via Abramowitz-Stegun erf approximation.
  function normalCdf(z) {
    const t = 1 / (1 + 0.2316419 * Math.abs(z));
    const d = 0.3989423 * Math.exp(-z * z / 2);
    let p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274))));
    if (z > 0) p = 1 - p;
    return p;
  }

  /** Welch's t-test (unequal variance) between two seed-value arrays. Returns {t, p, cohensD}. */
  function welchTTest(a, b) {
    const sa = stats(a), sb = stats(b);
    const na = a.length, nb = b.length;
    const se = Math.sqrt((sa.std ** 2) / na + (sb.std ** 2) / nb);
    const t = (sa.mean - sb.mean) / (se || 1e-9);
    const p = 2 * (1 - normalCdf(Math.abs(t))); // two-tailed, normal approximation to the t-distribution
    const pooledStd = Math.sqrt(((na - 1) * sa.std ** 2 + (nb - 1) * sb.std ** 2) / (na + nb - 2));
    const cohensD = (sa.mean - sb.mean) / (pooledStd || 1e-9);
    return { t, p: Math.max(1e-6, Math.min(1, p)), cohensD };
  }

  /** Holm-Bonferroni step-down correction. comparisons: [{...,p}]. Mutates/returns with holmP + significant. */
  function holmCorrection(comparisons, alpha = 0.05) {
    const sorted = [...comparisons].sort((a, b) => a.p - b.p);
    const m = sorted.length;
    let maxSoFar = 0;
    sorted.forEach((c, i) => {
      const adj = Math.min(1, (m - i) * c.p);
      maxSoFar = Math.max(maxSoFar, adj);
      c.holmP = +maxSoFar.toFixed(4);
      c.significant = c.holmP < alpha;
    });
    return comparisons;
  }

  return { stats, renderDistributionPlot, renderMessagePassing, welchTTest, holmCorrection };
})();
