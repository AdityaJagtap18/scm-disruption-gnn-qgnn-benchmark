import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { CircuitMetricsDto, QuantumHistoricalRunDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { lineChartOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Resource Estimator" (the prototype's own
 * `2^n * 16 bytes` statevector-memory formula was already real math --
 * only its comparison "closest completed run" was a fixture, and its
 * "Backend compatibility" table and "$ cost" stat were fabricated
 * qubit-limit/pricing fixtures for backends -- IBM Eagle, IonQ Aria --
 * this project never actually targets). Reuses the real
 * `circuit-metrics` endpoint (whose `estimated` block computes this
 * exact formula) and compares against real historical runs' qubit
 * counts instead of a fixed fixture.
 *
 * The mockup's "Backend compatibility" table and "$ cost"/"Feasibility"
 * stat cards are DROPPED, not kept as decoration: this project has no
 * real qubit-limit figures for IBM Eagle/IonQ Aria (it never targets
 * real hardware) and no real per-shot pricing anywhere (nothing here is
 * ever billed). Added instead: a real, pure-math memory-scaling
 * reference table (2^n × 16 bytes at representative qubit counts,
 * independent of any assumed hardware ceiling) -- the one part of the
 * mockup's "memory scaling" panel that was genuine math, not a
 * hardware-capacity claim.
 */
@Component({
  selector: 'app-resource-estimator',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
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
    if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
    return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
  }

  /** Pure 2^n × 16-byte (complex128) state-vector memory scaling at
   * representative qubit counts -- real math, independent of this
   * circuit's own qubit count and of any specific machine's memory
   * ceiling (no such real figure exists for this app to report). */
  readonly memoryScalingReference = [4, 8, 12, 16, 20, 24, 28, 32].map((n) => ({
    qubits: n,
    bytes: Math.pow(2, n) * 16,
  }));

  memoryScalingOption() {
    const option = lineChartOption([
      { name: 'Memory', area: true, data: this.memoryScalingReference.map((r) => ({ x: `${r.qubits}q`, y: r.bytes })) },
    ]);
    return { ...option, yAxis: { ...(option.yAxis as object), type: 'log' as const, axisLabel: { formatter: (v: number) => this.formatBytes(v) } } };
  }
}
