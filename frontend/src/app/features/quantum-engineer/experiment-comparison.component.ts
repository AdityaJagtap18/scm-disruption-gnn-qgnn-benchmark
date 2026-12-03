import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { ClassicalVsQuantumReportDto } from '../../core/models/models';

/**
 * Real implementation of "Experiment Comparison" (was a fixture-backed
 * table/chart in
 * UI design/quantum-supply-prototype/quantum-engineer/experiment-comparison.html,
 * whose own "Quantum vs Classical" tab already stated "not a
 * superiority claim").
 *
 * Shows the real, already-computed `CLASSICAL_VS_QUANTUM_REPORT.csv` --
 * real paired statistical tests (permutation, Wilcoxon, t-test),
 * Cohen's d effect sizes, bootstrap 95% CIs, and Holm-corrected p-values
 * from `modeling/significance.py`/`effect_size.py`, already run by the
 * research package. Nothing here is recomputed or estimated.
 */
@Component({
  selector: 'app-experiment-comparison',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './experiment-comparison.component.html',
})
export class ExperimentComparisonComponent implements OnInit {
  readonly report = signal<ClassicalVsQuantumReportDto | null>(null);
  readonly loading = signal(true);
  readonly errorMessage = signal<string | null>(null);
  readonly encoderFilter = signal('');

  constructor(private quantumService: QuantumService) {}

  ngOnInit(): void {
    this.quantumService
      .classicalVsQuantumReport()
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load comparison report: ' + (err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((report) => {
        this.report.set(report);
        this.loading.set(false);
      });
  }

  get filteredRows(): Record<string, string>[] {
    const rows = this.report()?.rows ?? [];
    const term = this.encoderFilter().trim().toLowerCase();
    if (!term) return rows;
    return rows.filter((r) => r['encoder']?.toLowerCase().includes(term) || r['quantum_arm']?.toLowerCase().includes(term));
  }

  isSignificant(row: Record<string, string>): boolean {
    const p = parseFloat(row['permutation_p_holm']);
    return !Number.isNaN(p) && p < 0.05;
  }
}
