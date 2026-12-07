import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, forkJoin, of } from 'rxjs';
import { ResearchExperimentsService } from '../../core/api/research-experiments.service';
import {
  ResearchCoverageMatrixDto,
  ResearchMultiSeedSummaryDto,
  ResearchSignificanceTableDto,
} from '../../core/models/models';
import { ChartCardComponent } from '../viz/chart-card.component';
import {
  boxplotOption,
  computeBoxplotStats,
  ErrorBarGroupDatum,
  groupedBarWithErrorBarsOption,
  heatmapOption,
} from '../viz/chart-builders';

export const RESEARCH_ARCHITECTURES = ['graphsage', 'gat', 'gcn'] as const;
export const RESEARCH_CONFIGURATIONS = ['classical_full', 'classical_matched', 'quantum_tanh', 'quantum_amplitude'] as const;
export const RESEARCH_METRICS = ['pr_auc', 'roc_auc', 'precision', 'recall', 'f1'] as const;
export const CONFIGURATION_LABELS: Record<string, string> = {
  classical_full: 'Classical (Full Features)',
  classical_matched: 'Classical (Matched Features)',
  quantum_tanh: 'Quantum (tanh encoding)',
  quantum_amplitude: 'Quantum (Amplitude Encoding)',
};
export const ARCHITECTURE_LABELS: Record<string, string> = { graphsage: 'GraphSAGE', gat: 'GAT', gcn: 'GCN' };

interface StabilityRow {
  architecture: string;
  configuration: string;
  std: number;
  cv: number;
  iqr: number;
  bestSeedValue: number;
  worstSeedValue: number;
}

/**
 * Real "Multi-Seed Experiment Analysis" -- a 30-seed (42-71) comparison
 * across 3 architectures (GraphSAGE/GAT/GCN) x 4 configurations
 * (classical full/matched, quantum tanh-encoding/amplitude-encoding),
 * reading already-completed GNN/QGNN research artifacts under
 * `experiments/` via ResearchExperimentsController ->
 * research_experiments_adapter.py. No new experiment is ever run here.
 *
 * Shared between the Data Scientist's Model Comparison page and the
 * Quantum Engineer persona -- same real dataset in both places, so it's
 * one component rather than two copies that could drift apart.
 *
 * Shows all 5 metrics simultaneously (PR-AUC/ROC-AUC/Precision/Recall/F1)
 * rather than behind a single-metric switcher, per explicit user request
 * -- PR-AUC is still the metric used for the stability analysis below,
 * since the task's own constraint is "do not combine metrics with
 * different meanings into a single arbitrary score."
 */
@Component({
  selector: 'app-multi-seed-experiment-analysis',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './multi-seed-experiment-analysis.component.html',
})
export class MultiSeedExperimentAnalysisComponent implements OnInit {
  readonly architectures = RESEARCH_ARCHITECTURES;
  readonly configurations = RESEARCH_CONFIGURATIONS;
  readonly metrics = RESEARCH_METRICS;
  readonly configurationLabels = CONFIGURATION_LABELS;
  readonly architectureLabels = ARCHITECTURE_LABELS;
  readonly metricLabels: Record<string, string> = {
    pr_auc: 'PR-AUC',
    roc_auc: 'ROC-AUC',
    precision: 'Precision',
    recall: 'Recall',
    f1: 'F1',
  };

  readonly loadingResearch = signal(false);
  readonly researchError = signal<string | null>(null);
  readonly coverage = signal<ResearchCoverageMatrixDto | null>(null);
  readonly summaries = signal<Map<string, ResearchMultiSeedSummaryDto>>(new Map());
  readonly significanceTable = signal<ResearchSignificanceTableDto | null>(null);
  readonly distributionValues = signal<Map<string, number[]>>(new Map());

  selectedDistributionArch: (typeof RESEARCH_ARCHITECTURES)[number] = 'gat';

  constructor(private researchService: ResearchExperimentsService) {}

  ngOnInit(): void {
    this.loadResearchCoverage();
    this.loadResearchSummaries();
    this.loadSignificanceTable();
    this.loadDistribution();
  }

  loadResearchCoverage(): void {
    this.researchService
      .coverage()
      .pipe(catchError(() => of(null)))
      .subscribe((c) => this.coverage.set(c));
  }

  loadResearchSummaries(): void {
    this.loadingResearch.set(true);
    const calls = this.architectures.flatMap((arch) =>
      this.configurations.flatMap((cfg) =>
        this.metrics.map((metric) =>
          this.researchService.summary(arch, cfg, metric).pipe(catchError(() => of(null))),
        ),
      ),
    );
    forkJoin(calls).subscribe((results) => {
      const map = new Map<string, ResearchMultiSeedSummaryDto>();
      for (const r of results) {
        if (r) map.set(`${r.architecture}::${r.configuration}::${r.metric}`, r);
      }
      this.summaries.set(map);
      this.loadingResearch.set(false);
    });
  }

  loadSignificanceTable(): void {
    this.researchService
      .significance()
      .pipe(catchError(() => of(null)))
      .subscribe((t) => this.significanceTable.set(t));
  }

  loadDistribution(): void {
    const arch = this.selectedDistributionArch;
    const calls = this.configurations.flatMap((cfg) =>
      this.metrics.map((metric) =>
        this.researchService.seeds(arch, cfg, metric).pipe(catchError(() => of(null))),
      ),
    );
    forkJoin(calls).subscribe((results) => {
      const map = new Map<string, number[]>();
      let i = 0;
      for (const cfg of this.configurations) {
        for (const metric of this.metrics) {
          const r = results[i++];
          if (r) map.set(`${cfg}::${metric}`, r.values.map((v) => v.value));
        }
      }
      this.distributionValues.set(map);
    });
  }

  onDistributionArchChange(): void {
    this.loadDistribution();
  }

  summaryFor(architecture: string, configuration: string, metric: string): ResearchMultiSeedSummaryDto | undefined {
    return this.summaries().get(`${architecture}::${configuration}::${metric}`);
  }

  coverageStatusFor(architecture: string, configuration: string): string {
    const row = this.coverage()?.rows.find((r) => r.architecture === architecture && r.configuration === configuration);
    return row?.status ?? 'missing';
  }

  multiSeedBarOption(metric: string) {
    const series = this.configurations.map((cfg) => ({
      name: this.configurationLabels[cfg],
      data: this.architectures.map((arch): ErrorBarGroupDatum | null => {
        const s = this.summaryFor(arch, cfg, metric);
        if (!s || s.mean === null || s.std === null || s.min === null || s.max === null) return null;
        return { mean: s.mean, std: s.std, n: s.n, min: s.min, max: s.max, ci95Low: s.ci95_low, ci95High: s.ci95_high };
      }),
    }));
    return groupedBarWithErrorBarsOption(this.architectures.map((a) => this.architectureLabels[a]), series);
  }

  distributionBoxplotOption(metric: string) {
    const map = this.distributionValues();
    const categories = this.configurations.map((c) => this.configurationLabels[c]);
    const boxData = this.configurations.map((cfg) => computeBoxplotStats(map.get(`${cfg}::${metric}`) ?? [0]));
    return boxplotOption(categories, boxData);
  }

  stabilityRows(): StabilityRow[] {
    const rows: StabilityRow[] = [];
    for (const arch of this.architectures) {
      for (const cfg of this.configurations) {
        const s = this.summaryFor(arch, cfg, 'pr_auc');
        if (!s || s.mean === null || s.std === null || s.min === null || s.max === null) continue;
        const values = arch === this.selectedDistributionArch ? this.distributionValues().get(`${cfg}::pr_auc`) : undefined;
        const sorted = values ? [...values].sort((a, b) => a - b) : null;
        const [q1, , q3] = sorted ? (computeBoxplotStats(sorted).slice(1, 4) as [number, number, number]) : [s.min, s.mean, s.max];
        rows.push({
          architecture: arch,
          configuration: cfg,
          std: s.std,
          cv: s.mean !== 0 ? s.std / s.mean : 0,
          iqr: q3 - q1,
          bestSeedValue: s.max,
          worstSeedValue: s.min,
        });
      }
    }
    return rows;
  }

  significanceHeatmapOption() {
    const table = this.significanceTable();
    if (!table || !table.rows.length) return null;
    const comparisons = table.rows.map((r) => r.comparison);
    const cells = table.rows.map((r, i) => ({ x: 0, y: i, value: Number(r.holm_adjusted_p_ttest ?? r.raw_p_ttest ?? 1) }));
    return heatmapOption(['Holm-adjusted p (t-test)'], comparisons, cells, { valueFormatter: (v) => v.toFixed(4), min: 0, max: 0.1 });
  }

  exportSummaryCsv(): void {
    const header = 'architecture,configuration,metric,n,mean,std,min,max,median,ci95_low,ci95_high,completeness\n';
    const lines: string[] = [];
    for (const arch of this.architectures) {
      for (const cfg of this.configurations) {
        for (const metric of this.metrics) {
          const s = this.summaryFor(arch, cfg, metric);
          if (!s) continue;
          lines.push([arch, cfg, s.metric, s.n, s.mean, s.std, s.min, s.max, s.median, s.ci95_low, s.ci95_high, s.completeness].join(','));
        }
      }
    }
    this.downloadFile('multi-seed-summary.csv', header + lines.join('\n'), 'text/csv');
  }

  exportSummaryJson(): void {
    const payload = Array.from(this.summaries().values());
    this.downloadFile('multi-seed-summary.json', JSON.stringify(payload, null, 2), 'application/json');
  }

  exportSignificanceCsv(): void {
    const table = this.significanceTable();
    if (!table || !table.rows.length) return;
    const headers = Object.keys(table.rows[0]);
    const lines = [headers.join(','), ...table.rows.map((r) => headers.map((h) => r[h] ?? '').join(','))];
    this.downloadFile('significance-results.csv', lines.join('\n'), 'text/csv');
  }

  private downloadFile(filename: string, content: string, mimeType: string): void {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }
}
