/* Chart.js helpers — consistent styling across personas. */

const QSCCharts = (() => {
  const palette = {
    accent: '#2f71b0',
    accentSoft: 'rgba(47, 113, 176, 0.14)',
    success: '#1e7a46',
    warning: '#93620b',
    danger: '#ad2e26',
    neutral: '#948c7e',
    grid: '#ede9e4',
    text: '#5e564a',
  };

  function baseOptions(overrides = {}) {
    return Object.assign({
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 420 },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#332c26',
          titleFont: { family: 'Inter', size: 11, weight: '600' },
          bodyFont: { family: 'Inter', size: 11 },
          padding: 8,
          cornerRadius: 6,
          displayColors: false,
        },
      },
      scales: {
        x: { grid: { display: false }, ticks: { color: palette.text, font: { size: 10.5, family: 'Inter' } } },
        y: { grid: { color: palette.grid }, ticks: { color: palette.text, font: { size: 10.5, family: 'Inter' } }, beginAtZero: true },
      },
    }, overrides);
  }

  function bar(ctx, labels, data, opts = {}) {
    return new Chart(ctx, {
      type: 'bar',
      data: {
        labels,
        datasets: [{
          data,
          backgroundColor: opts.color || palette.accent,
          borderRadius: 4,
          maxBarThickness: 36,
        }],
      },
      options: baseOptions(opts.options),
    });
  }

  function line(ctx, labels, series, opts = {}) {
    return new Chart(ctx, {
      type: 'line',
      data: {
        labels,
        datasets: series.map((s) => ({
          label: s.label,
          data: s.data,
          borderColor: s.color || palette.accent,
          backgroundColor: (s.color || palette.accent) + '22',
          borderWidth: 2,
          pointRadius: 0,
          tension: 0.3,
          fill: !!s.fill,
        })),
      },
      options: baseOptions(Object.assign({ plugins: { legend: { display: series.length > 1, position: 'top', labels: { boxWidth: 8, font: { size: 10.5, family: 'Inter' }, color: palette.text } }, tooltip: baseOptions().plugins.tooltip } }, opts.options)),
    });
  }

  function doughnut(ctx, labels, data, colors, opts = {}) {
    return new Chart(ctx, {
      type: 'doughnut',
      data: { labels, datasets: [{ data, backgroundColor: colors, borderWidth: 2, borderColor: '#ffffff' }] },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '68%',
        plugins: {
          legend: { position: 'right', labels: { boxWidth: 8, usePointStyle: true, pointStyle: 'circle', font: { size: 11, family: 'Inter' }, color: palette.text } },
          tooltip: baseOptions().plugins.tooltip,
        },
        ...opts.options,
      },
    });
  }

  function horizontalBar(ctx, labels, data, opts = {}) {
    return new Chart(ctx, {
      type: 'bar',
      data: { labels, datasets: [{ data, backgroundColor: opts.colors || palette.accent, borderRadius: 4, maxBarThickness: 18 }] },
      options: Object.assign(baseOptions(), {
        indexAxis: 'y',
        scales: { x: { grid: { color: palette.grid }, ticks: { color: palette.text, font: { size: 10.5 } }, beginAtZero: true }, y: { grid: { display: false }, ticks: { color: palette.text, font: { size: 10.5 } } } },
      }, opts.options),
    });
  }

  function scatter(ctx, points, opts = {}) {
    return new Chart(ctx, {
      type: 'scatter',
      data: { datasets: [{ data: points, backgroundColor: opts.color || palette.accent, pointRadius: 4 }] },
      options: baseOptions(opts.options),
    });
  }

  // Simple deterministic PRNG for reproducible mock data
  function mulberry32(seed) {
    return function () {
      seed |= 0; seed = (seed + 0x6D2B79F5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  return { palette, bar, line, doughnut, horizontalBar, scatter, mulberry32 };
})();
