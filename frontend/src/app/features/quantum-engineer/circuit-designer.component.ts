import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { CircuitGate, CircuitMetricsDto, QuantumCapabilitiesDto } from '../../core/models/models';
import { gateInfo, GateInfo } from './quantum-gate-reference';

/**
 * Real implementation of "Circuit Designer" (was a seeded-random Bloch
 * sphere + fake measurement histogram in
 * UI design/quantum-supply-prototype/quantum-engineer/circuit-designer.html).
 *
 * Visually rebuilt to match that mockup's circuit-diagram/Bloch-sphere
 * layout, but every number is real and every fake piece has a real
 * replacement or is dropped, not restored:
 *  - The circuit diagram is built from the REAL decomposed gate
 *    sequence (`circuit-gates`), laid out into columns with the same
 *    greedy "earliest free column per wire" scheduling the mockup's own
 *    `buildCircuitConfig`/`renderCircuit` used -- just applied to real
 *    gates instead of a synthetic config.
 *  - The mockup's interactive single-qubit Bloch sphere (drag to orbit,
 *    apply an arbitrary gate) had no real circuit behind it at all.
 *    Replaced with a real per-qubit state readout: this circuit's own
 *    measured ⟨Z⟩ expectation per qubit (from the SAME forward pass
 *    `circuit-metrics` already runs), drawn as a 2D "side view" dot
 *    position rather than a full interactive 3D sphere, since only the
 *    Z-axis is actually measured here (no full-state tomography) --
 *    stated on the page, not hidden.
 *  - The mockup's "Measurement Results" bitstring histogram had no real
 *    shots behind it (nothing in this platform ever runs shots).
 *    Replaced with a bar chart of the same real ⟨Z⟩ values.
 *  - The mockup's "Recent executions" table and "Versions" tab have no
 *    backend concept behind them (no per-circuit-config execution
 *    history or circuit-version entity exists) -- dropped rather than
 *    faked.
 *
 * HONEST SCOPE: qubit count is NOT a free-form input here, because it
 * genuinely isn't one in the real circuit code -- `encoding_type` alone
 * determines it (`circuit_builder.n_qubits_for_encoding`). "Analyze
 * circuit" builds a REAL `QuantumEncodingHead` with the chosen config
 * and measures its REAL structure/output via PennyLane -- not a random
 * histogram. There is no "Run simulation against my data" button: that
 * would require wiring into the QGNN training pipeline itself, out of
 * scope this phase (stated, not hidden).
 */
@Component({
  selector: 'app-circuit-designer',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './circuit-designer.component.html',
})
export class CircuitDesignerComponent implements OnInit {
  readonly result = signal<CircuitMetricsDto | null>(null);
  readonly gates = signal<CircuitGate[]>([]);
  readonly capabilities = signal<QuantumCapabilitiesDto | null>(null);
  readonly loading = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly selectedGate = signal<{ name: string; wires: string; info: GateInfo } | null>(null);

  encodingType: 'angle' | 'amplitude' | 'basis' = 'angle';
  nLayers = 2;
  ansatz: 'strongly_entangling' | 'basic_entangler' = 'strongly_entangling';
  deviceName = 'default.qubit';

  constructor(private quantumService: QuantumService, private sanitizer: DomSanitizer) {}

  ngOnInit(): void {
    // Dynamic capability schema (spec section 18): device choices offered
    // below are only the ones the capabilities endpoint actually reports
    // as real, not a hardcoded list that can drift from the backend.
    this.quantumService.capabilities().subscribe((caps) => this.capabilities.set(caps));
  }

  get availableDevices(): string[] {
    const q = this.capabilities()?.devices.quantum_simulator;
    if (!q) return ['default.qubit'];
    const devices = ['default.qubit', 'lightning.qubit'];
    if (q.pennylane_lightning_gpu_available) devices.push('lightning.gpu');
    return devices;
  }

  /** Every distinct gate name actually appearing in the current circuit, for the legend row. */
  get presentGateTypes(): string[] {
    return [...new Set(this.gates().map((g) => g.name))];
  }

  analyze(): void {
    this.loading.set(true);
    this.errorMessage.set(null);
    this.selectedGate.set(null);
    this.quantumService
      .circuitMetrics(this.encodingType, this.nLayers, this.ansatz, this.deviceName)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Circuit analysis failed: ' + (err.error?.detail ?? err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((result) => {
        this.result.set(result);
        this.loading.set(false);
      });
    this.quantumService
      .circuitGates(this.encodingType, this.nLayers, this.ansatz, this.deviceName)
      .pipe(catchError(() => of({ gates: [] })))
      .subscribe((response) => this.gates.set(response.gates));
  }

  gateTypeEntries(): [string, number][] {
    const types = this.result()?.measured.gate_types;
    return types ? Object.entries(types) : [];
  }

  showGateInfo(name: string, wires: number[]): void {
    const info = gateInfo(name);
    if (!info) return;
    this.selectedGate.set({ name, wires: wires.join(', '), info });
  }

  /** The circuit diagram is raw innerHTML (see circuitSvg below), so its
   * gate boxes aren't part of Angular's template — this is event
   * delegation onto the wrapping div's own (click) binding instead. */
  onCircuitClick(event: MouseEvent): void {
    const target = (event.target as HTMLElement).closest('[data-gate]');
    if (!target) return;
    const name = target.getAttribute('data-gate');
    const wires = target.getAttribute('data-wires');
    if (!name) return;
    const info = gateInfo(name);
    if (!info) return;
    this.selectedGate.set({ name, wires: wires ?? '', info });
  }

  /** P(|0⟩)/P(|1⟩) from a real measured ⟨Z⟩ expectation value (Born rule
   * applied to the single measured observable -- not a fabricated split). */
  probZero(z: number): number {
    return (1 + z) / 2;
  }

  /** Greedy "earliest column where none of this gate's wires are already
   * used" scheduling -- the same layering approach the mockup's own
   * synthetic `buildCircuitConfig` used, applied here to the real,
   * already-ordered gate sequence instead of a synthetic one. */
  private scheduleColumns(gates: CircuitGate[]): CircuitGate[][] {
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

  get circuitSvg(): SafeHtml {
    const gates = this.gates();
    const nQubits = this.result()?.measured.n_qubits ?? 0;
    if (!gates.length || !nQubits) return this.sanitizer.bypassSecurityTrustHtml('');

    const columns = this.scheduleColumns(gates);
    const rowH = 46, colW = 70, leftPad = 56, topPad = 28, wireStartX = leftPad + 10;
    const nCols = columns.length + 1; // +1 for the real measurement column
    const colXs = Array.from({ length: nCols }, (_, i) => wireStartX + 46 + i * colW);
    const totalW = colXs[colXs.length - 1] + 70;
    const totalH = topPad + nQubits * rowH + 10;

    const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    let svg = '';

    for (let i = 0; i < columns.length; i++) {
      svg += `<text x="${colXs[i]}" y="16" text-anchor="middle" class="circuit-col-label">L${i + 1}</text>`;
    }
    svg += `<text x="${colXs[nCols - 1]}" y="16" text-anchor="middle" class="circuit-col-label">Measure</text>`;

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

    const measureX = colXs[nCols - 1];
    for (let q = 0; q < nQubits; q++) {
      const y = topPad + q * rowH + rowH / 2;
      svg += `<g class="gate-box gate-measure" data-gate="MEASURE" data-wires="${q}">
        <rect x="${measureX - 20}" y="${y - 16}" width="40" height="32" rx="6" />
        <path d="M ${measureX - 10} ${y + 6} A 10 10 0 0 1 ${measureX + 10} ${y + 6}" class="measure-arc" />
        <line x1="${measureX}" y1="${y + 7}" x2="${measureX + 7}" y2="${y - 5}" class="measure-needle" />
      </g>`;
    }

    const full = `<svg class="circuit-svg" width="${totalW}" height="${totalH}" viewBox="0 0 ${totalW} ${totalH}">${svg}</svg>`;
    return this.sanitizer.bypassSecurityTrustHtml(full);
  }
}
