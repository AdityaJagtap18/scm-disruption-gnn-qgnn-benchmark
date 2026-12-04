import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { CircuitGate, CircuitMetricsDto, QuantumCapabilitiesDto } from '../../core/models/models';
import { renderCircuitSvg } from './circuit-svg.util';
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

  get circuitSvg(): SafeHtml {
    const nQubits = this.result()?.measured.n_qubits ?? 0;
    return this.sanitizer.bypassSecurityTrustHtml(renderCircuitSvg(this.gates(), nQubits, true));
  }
}
