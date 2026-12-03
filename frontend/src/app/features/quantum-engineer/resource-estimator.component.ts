import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { CircuitMetricsDto, QuantumHistoricalRunDto } from '../../core/models/models';

/**
 * Real implementation of "Resource Estimator" (the prototype's own
 * `2^n * 16 bytes` statevector-memory formula was already real math --
 * only its comparison "closest completed run" was a fixture). Reuses
 * the real `circuit-metrics` endpoint (whose `estimated` block computes
 * this exact formula) and compares against real historical runs' qubit
 * counts instead of a fixed fixture.
 */
@Component({
  selector: 'app-resource-estimator',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './resource-estimator.component.html',
})
export class ResourceEstimatorComponent implements OnInit {
  readonly result = signal<CircuitMetricsDto | null>(null);
  readonly historicalRuns = signal<QuantumHistoricalRunDto[]>([]);
  readonly loading = signal(false);
  readonly errorMessage = signal<string | null>(null);

  encodingType: 'angle' | 'amplitude' | 'basis' = 'angle';
  nLayers = 2;
  ansatz: 'strongly_entangling' | 'basic_entangler' = 'strongly_entangling';

  constructor(private quantumService: QuantumService) {}

  ngOnInit(): void {
    this.quantumService
      .historicalRuns(500)
      .pipe(catchError(() => of([] as QuantumHistoricalRunDto[])))
      .subscribe((runs) => this.historicalRuns.set(runs));
  }

  estimate(): void {
    this.loading.set(true);
    this.errorMessage.set(null);
    this.quantumService
      .circuitMetrics(this.encodingType, this.nLayers, this.ansatz)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Estimation failed: ' + (err.error?.detail ?? err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((result) => {
        this.result.set(result);
        this.loading.set(false);
      });
  }

  get nearestHistoricalRun(): QuantumHistoricalRunDto | null {
    const target = this.result()?.measured.n_qubits;
    if (target === undefined) return null;
    const withQubits = this.historicalRuns().filter((r) => typeof r.qubits === 'number');
    if (!withQubits.length) return null;
    return withQubits.reduce((best, r) =>
      Math.abs((r.qubits as number) - target) < Math.abs((best.qubits as number) - target) ? r : best,
    );
  }

  formatBytes(bytes: number): string {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  }
}
