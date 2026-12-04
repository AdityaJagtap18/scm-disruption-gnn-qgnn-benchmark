import { CommonModule } from '@angular/common';
import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';
import { catchError, forkJoin, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { TranspileComparisonDto, TranspileGateListsDto } from '../../core/models/models';
import { renderCircuitSvg } from './circuit-svg.util';

/**
 * Real implementation of "Circuit Optimization" (was a hardcoded
 * before/after `factors` lookup table driving fake stat cards AND fake
 * before/after circuit SVGs in
 * UI design/quantum-supply-prototype/quantum-engineer/circuit-optimization.html).
 *
 * Runs the REAL Qiskit transpiler (`transpile_and_compare`) against a
 * real Qiskit circuit for the chosen encoding, at a real
 * `optimization_level` (0-3), and reports real before/after gate
 * count/depth/two-qubit-gate deltas -- not an estimate. The before/after
 * circuit diagrams now use the real, literal gate sequence of each
 * circuit (`transpile-gates`), laid out with the exact same
 * `renderCircuitSvg` scheduling Circuit Designer uses on its real
 * PennyLane gate list -- here applied to Qiskit's real `original`/
 * `transpiled` `QuantumCircuit.data`.
 *
 * The mockup's "routing method" dropdown and "hardware-aware routing"
 * toggle are DROPPED, not kept as decoration: the real
 * `transpile_and_compare`/Qiskit call only accepts `optimization_level`
 * -- there is no real routing-method choice or hardware-aware flag
 * behind those controls, so keeping them would be a setting with no
 * effect on the actual transpile. The mockup's fake "Equivalent" badge
 * is also dropped: nothing in this codebase runs a real equivalence
 * check between the two circuits (Qiskit's transpiler is trusted, not
 * independently re-verified here) -- stating that would be a fabricated
 * positive, not a real one.
 */
@Component({
  selector: 'app-circuit-optimization',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './circuit-optimization.component.html',
})
export class CircuitOptimizationComponent {
  readonly result = signal<TranspileComparisonDto | null>(null);
  readonly gateLists = signal<TranspileGateListsDto | null>(null);
  readonly loading = signal(false);
  readonly errorMessage = signal<string | null>(null);

  encodingType: 'angle' | 'amplitude' | 'basis' = 'angle';
  optimizationLevel = 1;

  constructor(private quantumService: QuantumService, private sanitizer: DomSanitizer) {}

  transpile(): void {
    this.loading.set(true);
    this.errorMessage.set(null);
    forkJoin({
      comparison: this.quantumService.transpile(this.encodingType, this.optimizationLevel),
      gateLists: this.quantumService.transpileGates(this.encodingType, this.optimizationLevel),
    })
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Transpilation failed: ' + (err.error?.detail ?? err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((res) => {
        this.result.set(res?.comparison ?? null);
        this.gateLists.set(res?.gateLists ?? null);
        this.loading.set(false);
      });
  }

  get originalSvg(): SafeHtml {
    const g = this.gateLists();
    return this.sanitizer.bypassSecurityTrustHtml(g ? renderCircuitSvg(g.original_gates, g.n_qubits, false) : '');
  }

  get transpiledSvg(): SafeHtml {
    const g = this.gateLists();
    return this.sanitizer.bypassSecurityTrustHtml(g ? renderCircuitSvg(g.transpiled_gates, g.n_qubits, false) : '');
  }
}
