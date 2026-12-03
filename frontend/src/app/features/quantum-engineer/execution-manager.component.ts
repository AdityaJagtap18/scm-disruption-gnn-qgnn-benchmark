import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { QuantumHistoricalRunDto } from '../../core/models/models';

/**
 * Real implementation of "Execution Manager" (was an in-memory fake job
 * queue with fake log console lines in
 * UI design/quantum-supply-prototype/quantum-engineer/execution-manager.html).
 *
 * HONEST SCOPE: no live circuit-execution engine exists anywhere in
 * this platform -- `run_quantum_experiment_task` is an explicit,
 * unmodified `NotImplementedError` stub (a real limitation, not
 * something this page works around). There is no "Submit job" button
 * here. Instead, this shows real read-only history: every actual
 * historical PennyLane training run's real circuit configuration,
 * sourced from `quantum_resource_summary.json` files already on disk.
 */
@Component({
  selector: 'app-execution-manager',
  standalone: true,
  imports: [CommonModule],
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
}
