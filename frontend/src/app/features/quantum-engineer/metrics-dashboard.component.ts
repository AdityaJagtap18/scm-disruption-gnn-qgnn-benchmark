import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { QuantumHistoricalRunDto, QuantumResearchSummaryDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { histogramOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Metrics Dashboard" (was fixture-array-backed
 * panels in
 * UI design/quantum-supply-prototype/quantum-engineer/metrics-dashboard.html
 * -- some labeled "Measured" in UI copy despite coming from seeded
 * random numbers: a fake "depth & gate count across recent runs" line
 * chart, fake simulator/hardware timing toggle with fake GPU
 * utilization and fake hardware readout/gate error rates, and a whole
 * "Research Metrics" tab of fake training-loss/gradient-norm curves and
 * a fake per-framework convergence-epoch table).
 *
 * Here, every number genuinely is measured or aggregated from real,
 * already-completed training runs: `research-summary` (grouped by
 * encoding) and `historical-runs` (individual real records). The fake
 * panels above are DROPPED, not replaced with decoration: this project
 * never persisted per-run timing, GPU utilization, hardware error
 * rates, or per-epoch loss/gradient history anywhere on disk, so there
 * is nothing real to show for them. What IS real and newly added here:
 * a real qubit-count distribution across every historical run (not a
 * fake "recent runs" trend line, since runs have no real chronological
 * ordering to plot -- a genuine distribution instead).
 */
@Component({
  selector: 'app-metrics-dashboard',
  standalone: true,
  imports: [CommonModule, ChartCardComponent],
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

  /** Real distinct qubit counts actually seen across every historical
   * run, with their real counts -- a genuine distribution, not a fake
   * "recent runs" trend (runs have no real timestamp/ordering to plot
   * chronologically). */
  get qubitsDistribution(): { qubits: number; count: number; fraction: number }[] {
    const qubits = this.runs().map((r) => r.qubits).filter((q): q is number => typeof q === 'number');
    const counts = new Map<number, number>();
    for (const q of qubits) counts.set(q, (counts.get(q) ?? 0) + 1);
    const total = qubits.length || 1;
    return [...counts.entries()]
      .sort((a, b) => a[0] - b[0])
      .map(([q, count]) => ({ qubits: q, count, fraction: count / total }));
  }

  qubitsHistogramOption() {
    return histogramOption(
      this.qubitsDistribution.map((q) => `${q.qubits}`),
      this.qubitsDistribution.map((q) => q.count),
      { xName: 'qubits' },
    );
  }

  get distinctBackendsOverall(): string[] {
    return [...new Set(this.runs().map((r) => r.backend).filter((b): b is string => !!b))];
  }
}
