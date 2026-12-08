/*
  Quantum Engineer-specific visualization helpers not already covered by
  quantum-visualization.js (Bloch sphere + circuit renderer) or charts.js
  (Chart.js wrapper): an execution timeline (Gantt-style floating bars),
  and a per-qubit reduced-state summary (marginal measurement
  probabilities) — the scientifically honest alternative to drawing one
  Bloch sphere "for the whole circuit" when qubits are entangled.
*/
const QEViz = (() => {
  function initTimeline(canvas, jobs) {
    // jobs: [{label, start, end, color}] — start/end in seconds from t=0
    return new Chart(canvas, {
      type: 'bar',
      data: {
        labels: jobs.map(j => j.label),
        datasets: [{
          data: jobs.map(j => [j.start, j.end]),
          backgroundColor: jobs.map(j => j.color || '#2f71b0'),
          borderRadius: 4,
          barThickness: 18,
        }],
      },
      options: {
        indexAxis: 'y',
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: { callbacks: { label: (ctx) => `${(ctx.raw[1]-ctx.raw[0]).toFixed(2)}s (${ctx.raw[0].toFixed(2)}–${ctx.raw[1].toFixed(2)}s)` } } },
        scales: {
          x: { title: { display: true, text: 'seconds since job start' }, grid: { color: '#ede9e4' } },
          y: { grid: { display: false } },
        },
      },
    });
  }

  /** Per-qubit marginal P(1) bars — honest for entangled states (no fake per-qubit Bloch vectors). */
  function renderReducedStates(container, probsP1) {
    container.innerHTML = probsP1.map((p, i) => `
      <div class="reduced-state-row">
        <span class="reduced-state-label">q${i}</span>
        <div class="reduced-state-track"><div class="reduced-state-fill" style="width:${(p*100).toFixed(1)}%;"></div></div>
        <span class="reduced-state-val">P(|1&#9002;) = ${p.toFixed(2)}</span>
      </div>`).join('');
  }

  return { initTimeline, renderReducedStates };
})();
