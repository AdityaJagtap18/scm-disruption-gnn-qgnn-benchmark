import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { ClassicalVsQuantumReportDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { groupedBarOption } from '../../shared/viz/chart-builders';
import { getChartPalette } from '../../shared/viz/chart-theme';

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
 *
 * The mockup's "PR-AUC & ROC-AUC" bar chart and "Execution time vs.
 * memory" scatter were built from `QEData.experiments`, a hardcoded
 * fixture with no corresponding real per-run exec-time/memory data in
 * this report -- dropped rather than faked. Its "Measurement
 * distribution" chart used `Math.random` bitstring counts with no real
 * shots behind them anywhere in this platform -- also dropped. Added
 * instead: a real paired PR-AUC bar comparison (classical vs. quantum
 * mean, per real comparison row) -- the one chart this report's own
 * columns actually support.
 */
@Component({
  selector: 'app-experiment-comparison',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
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

  /** Real paired classical/quantum mean PR-AUC per comparison row, with
   * a shared scale for the bar pair -- not recomputed, just read. */
  get prAucChartRows(): { label: string; classical: number; quantum: number; maxVal: number }[] {
    const maxVal = Math.max(
      ...this.filteredRows.flatMap((r) => [parseFloat(r['nonlinear_mean_pr_auc']), parseFloat(r['quantum_mean_pr_auc'])]).filter((v) => !Number.isNaN(v)),
      0.001,
    );
    return this.filteredRows
      .map((r) => ({
        label: `${r['encoder']} · ${r['quantum_arm']}`,
        classical: parseFloat(r['nonlinear_mean_pr_auc']),
        quantum: parseFloat(r['quantum_mean_pr_auc']),
        maxVal,
      }))
      .filter((r) => !Number.isNaN(r.classical) && !Number.isNaN(r.quantum));
  }

  // Memoized by (report identity, encoderFilter): the template calls this as
  // a plain method, and ngx-echarts' ngOnChanges treats any new object
  // reference passed to [options] as a change, re-calling chart.setOption().
  // Without caching, every Angular change-detection tick produced a fresh
  // option object and re-triggered setOption, endlessly restarting the
  // bar-grow animation before it could finish -- bars stuck near zero height
  // forever instead of reaching their real value.
  private prAucComparisonOptionCache: { report: ClassicalVsQuantumReportDto | null; filter: string; option: ReturnType<typeof groupedBarOption> } | null = null;

  prAucComparisonOption() {
    const report = this.report();
    const filter = this.encoderFilter();
    if (this.prAucComparisonOptionCache?.report === report && this.prAucComparisonOptionCache?.filter === filter) {
      return this.prAucComparisonOptionCache.option;
    }
    const rows = this.prAucChartRows;
    const p = getChartPalette();
    const option = groupedBarOption(
      rows.map((r) => r.label),
      [
        { name: 'Classical', data: rows.map((r) => r.classical), color: p.neutral },
        { name: 'Quantum', data: rows.map((r) => r.quantum), color: p.primary },
      ],
      { valueFormatter: (v) => v.toFixed(3) },
    );
    this.prAucComparisonOptionCache = { report, filter, option };
    return option;
  }
}
