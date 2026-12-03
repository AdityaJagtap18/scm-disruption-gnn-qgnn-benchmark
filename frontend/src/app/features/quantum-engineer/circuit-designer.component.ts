import { CommonModule } from '@angular/common';
import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { CircuitMetricsDto } from '../../core/models/models';

/**
 * Real implementation of "Circuit Designer" (was a seeded-random Bloch
 * sphere + fake measurement histogram in
 * UI design/quantum-supply-prototype/quantum-engineer/circuit-designer.html).
 *
 * HONEST SCOPE: qubit count is NOT a free-form input here, because it
 * genuinely isn't one in the real circuit code -- `encoding_type` alone
 * determines it (`circuit_builder.n_qubits_for_encoding`): angle/basis
 * encoding use a fixed reduced-feature qubit count, amplitude encoding
 * uses `ceil(log2(features))`. Offering an independent qubit-count
 * input would misrepresent a real structural constraint as configurable.
 *
 * "Analyze circuit" builds a REAL `QuantumEncodingHead` with the chosen
 * config and measures its REAL structure via PennyLane's `qml.specs` --
 * not a random histogram. There is no "Run simulation against my data"
 * button: that would require wiring into the QGNN training pipeline
 * itself, a substantially larger integration than circuit introspection,
 * not built this phase (stated, not hidden).
 */
@Component({
  selector: 'app-circuit-designer',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './circuit-designer.component.html',
})
export class CircuitDesignerComponent {
  readonly result = signal<CircuitMetricsDto | null>(null);
  readonly loading = signal(false);
  readonly errorMessage = signal<string | null>(null);

  encodingType: 'angle' | 'amplitude' | 'basis' = 'angle';
  nLayers = 2;
  ansatz: 'strongly_entangling' | 'basic_entangler' = 'strongly_entangling';

  constructor(private quantumService: QuantumService) {}

  analyze(): void {
    this.loading.set(true);
    this.errorMessage.set(null);
    this.quantumService
      .circuitMetrics(this.encodingType, this.nLayers, this.ansatz)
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
  }

  gateTypeEntries(): [string, number][] {
    const types = this.result()?.measured.gate_types;
    return types ? Object.entries(types) : [];
  }
}
