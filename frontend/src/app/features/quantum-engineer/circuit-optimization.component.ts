import { CommonModule } from '@angular/common';
import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { TranspileComparisonDto } from '../../core/models/models';

/**
 * Real implementation of "Circuit Optimization" (was a hardcoded
 * before/after `factors` lookup table in
 * UI design/quantum-supply-prototype/quantum-engineer/circuit-optimization.html).
 * Runs the REAL Qiskit transpiler (`transpile_and_compare`) against a
 * real Qiskit circuit for the chosen encoding, at a real
 * `optimization_level` (0-3), and reports real before/after gate
 * count/depth/two-qubit-gate deltas -- not an estimate.
 */
@Component({
  selector: 'app-circuit-optimization',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './circuit-optimization.component.html',
})
export class CircuitOptimizationComponent {
  readonly result = signal<TranspileComparisonDto | null>(null);
  readonly loading = signal(false);
  readonly errorMessage = signal<string | null>(null);

  encodingType: 'angle' | 'amplitude' | 'basis' = 'angle';
  optimizationLevel = 1;

  constructor(private quantumService: QuantumService) {}

  transpile(): void {
    this.loading.set(true);
    this.errorMessage.set(null);
    this.quantumService
      .transpile(this.encodingType, this.optimizationLevel)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Transpilation failed: ' + (err.error?.detail ?? err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((result) => {
        this.result.set(result);
        this.loading.set(false);
      });
  }
}
