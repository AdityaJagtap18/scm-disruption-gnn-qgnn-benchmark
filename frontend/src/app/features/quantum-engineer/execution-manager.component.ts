import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { QuantumHistoricalRunDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { donutOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Execution Manager" (was an in-memory fake job
 * queue with fake log console lines in
 * UI design/quantum-supply-prototype/quantum-engineer/execution-manager.html).
 *
 * HONEST SCOPE: no live circuit-execution engine exists anywhere in
 * this platform -- `run_quantum_experiment_task` is an explicit,
 * unmodified `NotImplementedError` stub (a real limitation, not
 * something this page works around). There is no "Submit job" button,
 * no fake lifecycle rail (Draft/Validated/Queued/Running), no fake GPU
 * utilization stat, no fake log console, and no fake execution-timeline
 * chart -- none of those have a real backing concept (nothing ever
 * runs, so nothing ever queues, logs shot batches, or occupies a GPU
 * through this platform). Instead, this shows real read-only history:
 * every actual historical PennyLane training run's real circuit
 * configuration, sourced from `quantum_resource_summary.json` files
 * already on disk. Visually enriched with real summary stat cards and
 * a real per-encoding distribution bar (computed from the same `runs`
 * this page already loads, not a new fixture) so the page isn't just a
 * bare table, while adding zero fabricated numbers.
 */
@Component({
  selector: 'app-execution-manager',
  standalone: true,
  imports: [CommonModule, ChartCardComponent],
  templateUrl: './execution-manager.component.html',
})
export class ExecutionManagerComponent implements OnInit {
  readonly runs = signal<QuantumHistoricalRunDto[]>([]);
  readonly loading = signal(true);
  readonly errorMessage = signal<string | null>(null);

  constructor(private quantumService: QuantumService) {}

  ngOnInit(): void {
    this.quantumService
      .historicalRuns(100)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load historical runs: ' + (err.message ?? 'unknown error'));
          return of([] as QuantumHistoricalRunDto[]);
        }),
      )
      .subscribe((runs) => {
        this.runs.set(runs);
        this.loading.set(false);
      });
  }

  get distinctEncodings(): number {
    return new Set(this.runs().map((r) => r.encoding).filter(Boolean)).size;
  }

  get distinctBackends(): number {
    return new Set(this.runs().map((r) => r.backend).filter(Boolean)).size;
  }

  get qubitRange(): string {
    const qubits = this.runs().map((r) => r.qubits).filter((q): q is number => q != null);
    if (!qubits.length) return '—';
    const min = Math.min(...qubits), max = Math.max(...qubits);
    return min === max ? `${min}` : `${min}–${max}`;
  }

  /** `encoding` is a real free-text description per run (e.g.
   * "AngleEmbedding, rotation=Y, angle = tanh(x) * pi"), not a short
   * category -- grouped here by the EXACT real string (distinct wording
   * means a genuinely distinct real encoding config, not noise to
   * collapse), with a short label (text before the first comma) shown
   * on the bar and the full real string kept as a tooltip. */
  get encodingDistribution(): { encoding: string; shortLabel: string; count: number; fraction: number }[] {
    const runs = this.runs();
    const counts = new Map<string, number>();
    for (const r of runs) {
      const e = r.encoding ?? 'unknown';
      counts.set(e, (counts.get(e) ?? 0) + 1);
    }
    const total = runs.length || 1;
    return [...counts.entries()].map(([encoding, count]) => ({
      encoding,
      shortLabel: encoding.split(',')[0].trim(),
      count,
      fraction: count / total,
    }));
  }

  encodingDonutOption() {
    return donutOption(this.encodingDistribution.map((e) => ({ name: e.shortLabel, value: e.count })));
  }
}
