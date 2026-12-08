import { CircuitGate } from '../../core/models/models';

/** Greedy "earliest column where none of this gate's wires are already
 * used" scheduling -- the same layering approach the mockup's own
 * synthetic `buildCircuitConfig` used, applied here to a real,
 * already-ordered gate sequence instead of a synthetic one. Shared by
 * Circuit Designer and Circuit Optimization's before/after diagrams. */
function scheduleColumns(gates: CircuitGate[]): CircuitGate[][] {
  const columns: CircuitGate[][] = [];
  const nextFreeColumn = new Map<number, number>();
  for (const gate of gates) {
    const startCol = Math.max(0, ...gate.wires.map((w) => nextFreeColumn.get(w) ?? 0));
    while (columns.length <= startCol) columns.push([]);
    columns[startCol].push(gate);
    for (const w of gate.wires) nextFreeColumn.set(w, startCol + 1);
  }
  return columns;
}

const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

/** Renders a real, ordered gate sequence as an SVG circuit diagram
 * string (column labels, qubit wires, gate boxes, CNOT connectors).
 * `showMeasurement` adds a trailing measurement column -- used by
 * Circuit Designer (real circuits always end in a measurement) but
 * skipped for Circuit Optimization's before/after diagrams, since a
 * Qiskit `measure` instruction appearing mid-gate-list there is itself
 * real data worth showing as an ordinary gate box, not a synthetic
 * final column. */
export function renderCircuitSvg(gates: CircuitGate[], nQubits: number, showMeasurement: boolean): string {
  if (!gates.length || !nQubits) return '';

  const columns = scheduleColumns(gates);
  const rowH = 46, colW = 70, leftPad = 56, topPad = 28, wireStartX = leftPad + 10;
  const nCols = columns.length + (showMeasurement ? 1 : 0);
  const colXs = Array.from({ length: Math.max(nCols, 1) }, (_, i) => wireStartX + 46 + i * colW);
  const totalW = colXs[colXs.length - 1] + 70;
  const totalH = topPad + nQubits * rowH + 10;

  let svg = '';

  for (let i = 0; i < columns.length; i++) {
    svg += `<text x="${colXs[i]}" y="16" text-anchor="middle" class="circuit-col-label">L${i + 1}</text>`;
  }
  if (showMeasurement) {
    svg += `<text x="${colXs[nCols - 1]}" y="16" text-anchor="middle" class="circuit-col-label">Measure</text>`;
  }

  for (let q = 0; q < nQubits; q++) {
    const y = topPad + q * rowH + rowH / 2;
    svg += `<text x="${leftPad - 14}" y="${y + 4}" text-anchor="end" class="circuit-qubit-label">q${q}  |0⟩</text>`;
    svg += `<line x1="${wireStartX}" y1="${y}" x2="${colXs[nCols - 1] + 40}" y2="${y}" class="circuit-wire" />`;
  }

  columns.forEach((col, ci) => {
    const x = colXs[ci];
    for (const gate of col) {
      if (gate.wires.length === 1) {
        const q = gate.wires[0];
        const y = topPad + q * rowH + rowH / 2;
        svg += `<g class="gate-box gate-rotation" data-gate="${esc(gate.name)}" data-wires="${q}">
          <rect x="${x - 20}" y="${y - 16}" width="40" height="32" rx="6" />
          <text x="${x}" y="${y + 4}" text-anchor="middle" class="gate-name">${esc(gate.name)}</text>
        </g>`;
      } else {
        const [a, b] = gate.wires;
        const ya = topPad + a * rowH + rowH / 2;
        const yb = topPad + b * rowH + rowH / 2;
        svg += `<g data-gate="${esc(gate.name)}" data-wires="${a}, ${b}">
          <line x1="${x}" y1="${Math.min(ya, yb)}" x2="${x}" y2="${Math.max(ya, yb)}" class="circuit-connector" />
          <circle cx="${x}" cy="${ya}" r="6" class="circuit-ctrl" />
          <circle cx="${x}" cy="${yb}" r="10" class="circuit-target-ring" />
          <line x1="${x - 7}" y1="${yb}" x2="${x + 7}" y2="${yb}" class="circuit-target-cross" />
          <line x1="${x}" y1="${yb - 7}" x2="${x}" y2="${yb + 7}" class="circuit-target-cross" />
        </g>`;
      }
    }
  });

  if (showMeasurement) {
    const measureX = colXs[nCols - 1];
    for (let q = 0; q < nQubits; q++) {
      const y = topPad + q * rowH + rowH / 2;
      svg += `<g class="gate-box gate-measure" data-gate="MEASURE" data-wires="${q}">
        <rect x="${measureX - 20}" y="${y - 16}" width="40" height="32" rx="6" />
        <path d="M ${measureX - 10} ${y + 6} A 10 10 0 0 1 ${measureX + 10} ${y + 6}" class="measure-arc" />
        <line x1="${measureX}" y1="${y + 7}" x2="${measureX + 7}" y2="${y - 5}" class="measure-needle" />
      </g>`;
    }
  }

  return `<svg class="circuit-svg" width="${totalW}" height="${totalH}" viewBox="0 0 ${totalW} ${totalH}">${svg}</svg>`;
}
