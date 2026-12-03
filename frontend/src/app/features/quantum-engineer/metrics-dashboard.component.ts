import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { QuantumHistoricalRunDto, QuantumResearchSummaryDto } from '../../core/models/models';

/**
 * Real implementation of "Metrics Dashboard" (was fixture-array-backed
 * panels in
 * UI design/quantum-supply-prototype/quantum-engineer/metrics-dashboard.html
 * -- some labeled "Measured" in UI copy despite coming from seeded
 * random numbers).
 *
 * Here, every number genuinely is measured or aggregated from real,
 * already-completed training runs: `research-summary` (grouped by
 * encoding) and `historical-runs` (individual real records).
 */
@Component({
  selector: 'app-metrics-dashboard',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './metrics-dashboard.component.html',
})
export class MetricsDashboardComponent implements OnInit {
  readonly summary = signal<QuantumResearchSummaryDto | null>(null);
  readonly runs = signal<QuantumHistoricalRunDto[]>([]);
  readonly loading = signal(true);
  readonly errorMessage = signal<string | null>(null);

  constructor(private quantumService: QuantumService) {}

  ngOnInit(): void {
    this.quantumService
      .researchSummary()
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load metrics: ' + (err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((summary) => {
        this.summary.set(summary);
        this.loading.set(false);
      });

    this.quantumService
      .historicalRuns(500)
      .pipe(catchError(() => of([] as QuantumHistoricalRunDto[])))
      .subscribe((runs) => this.runs.set(runs));
  }

  get maxQubitsSeen(): number {
    const qubits = this.runs().map((r) => r.qubits).filter((q): q is number => typeof q === 'number');
    return qubits.length ? Math.max(...qubits) : 0;
  }

  get maxParamsSeen(): number {
    const params = this.runs().map((r) => r.total_trainable_parameters).filter((p): p is number => typeof p === 'number');
    return params.length ? Math.max(...params) : 0;
  }
}
