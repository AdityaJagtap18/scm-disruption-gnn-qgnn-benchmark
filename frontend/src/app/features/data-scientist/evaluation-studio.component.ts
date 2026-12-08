import { CommonModule } from '@angular/common';
import { Component, OnInit, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { ModelService } from '../../core/api/model.service';
import { ProjectService } from '../../core/api/project.service';
import { ModelDto, ProjectDto } from '../../core/models/models';
import { NgxEchartsDirective } from 'ngx-echarts';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { groupedBarOption, heatmapOption } from '../../shared/viz/chart-builders';

interface SplitMetrics {
  pr_auc?: number | null;
  roc_auc?: number | null;
  roc_auc_note?: string | null;
  precision?: number;
  recall?: number;
  f1?: number;
  accuracy?: number;
  confusion_matrix?: { tp: number; fp: number; fn: number; tn: number };
}

/**
 * Real implementation of "Evaluation Studio" (was mock-only in
 * UI design/quantum-supply-prototype/data-scientist/evaluation-studio.html).
 * Every number here comes from a completed model's real, already-stored
 * `metrics` JSON (populated by `ModelTrainingJobPoller.applyToModel()` at
 * the end of a real training run) -- no new backend endpoint needed, no
 * fabricated values. If a selected model has no metrics (not yet
 * completed, or failed), that is shown explicitly, never silently
 * substituted.
 *
 * Visually enriched (mockup had 8 Chart.js canvases -- fake ROC/PR
 * curves, a fake confusion-matrix heatmap): a real 2x2 confusion-matrix
 * grid (shaded by real count, not a fake heatmap) and a real
 * test-vs-validation PR-AUC/ROC-AUC comparison, from the exact real
 * metrics already loaded. No ROC/PR CURVE is shown -- only the single
 * real (precision, recall) operating point and the real PR-AUC/ROC-AUC
 * scalars are ever stored (`evaluate.py` never saves the full curve
 * arrays), so a full curve plot would have to be fabricated.
 */
@Component({
  selector: 'app-evaluation-studio',
  standalone: true,
  imports: [CommonModule, FormsModule, NgxEchartsDirective, ChartCardComponent],
  templateUrl: './evaluation-studio.component.html',
})
export class EvaluationStudioComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly models = signal<ModelDto[]>([]);
  readonly loadingModels = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';
  selectedModelId = '';

  constructor(
    private projectService: ProjectService,
    private modelService: ModelService,
  ) {}

  ngOnInit(): void {
    this.projectService
      .list()
      .pipe(catchError(() => of([] as ProjectDto[])))
      .subscribe((projects) => {
        this.projects.set(projects);
        if (projects.length) {
          this.selectedProjectId = projects[0].id;
          this.loadModels();
        }
      });
  }

  loadModels(): void {
    if (!this.selectedProjectId) return;
    this.loadingModels.set(true);
    this.modelService
      .list(this.selectedProjectId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load models: ' + (err.message ?? 'unknown error'));
          return of([] as ModelDto[]);
        }),
      )
      .subscribe((models) => {
        this.models.set(models);
        this.loadingModels.set(false);
        const completed = models.filter((m) => m.status === 'completed');
        if (completed.length && !this.selectedModelId) this.selectedModelId = completed[0].id;
      });
  }

  get selectedModel(): ModelDto | null {
    return this.models().find((m) => m.id === this.selectedModelId) ?? null;
  }

  get testMetrics(): SplitMetrics | null {
    return (this.selectedModel?.metrics as any)?.test ?? null;
  }

  get validationMetrics(): SplitMetrics | null {
    return (this.selectedModel?.metrics as any)?.validation ?? null;
  }

  confusionCells(cm: { tp: number; fp: number; fn: number; tn: number } | undefined): { label: string; value: number }[] {
    if (!cm) return [];
    return [
      { label: 'True positive', value: cm.tp },
      { label: 'False positive', value: cm.fp },
      { label: 'False negative', value: cm.fn },
      { label: 'True negative', value: cm.tn },
    ];
  }


  /** Real test-vs-validation comparison for the 3 metrics both splits
   * always have -- PR-AUC/ROC-AUC can be undefined for a degenerate
   * single-class split, so each bar pair is only shown when both real
   * values exist. */
  get splitComparison(): { metric: string; test: number; validation: number }[] {
    const test = this.testMetrics, val = this.validationMetrics;
    if (!test || !val) return [];
    const rows: { metric: string; test: number; validation: number }[] = [];
    if (test.pr_auc != null && val.pr_auc != null) rows.push({ metric: 'PR-AUC', test: test.pr_auc, validation: val.pr_auc });
    if (test.roc_auc != null && val.roc_auc != null) rows.push({ metric: 'ROC-AUC', test: test.roc_auc, validation: val.roc_auc });
    if (test.f1 != null && val.f1 != null) rows.push({ metric: 'F1', test: test.f1, validation: val.f1 });
    return rows;
  }

  // Memoized by selectedModelId: the template calls these as plain methods
  // (needed since their inputs -- splitComparison / a confusion_matrix object
  // -- aren't signals), and ngx-echarts' ngOnChanges treats any new object
  // reference passed to [options] as a change, calling chart.setOption()
  // again. Without caching, every Angular change-detection tick (e.g. a
  // mousemove over the chart, which triggers CD) produced a fresh option
  // object and re-triggered setOption, endlessly restarting the bar-grow
  // animation before it could ever finish -- bars stayed stuck near zero
  // height forever ("tearing apart" visually) instead of reaching their
  // real value.
  private splitComparisonOptionCache: { key: string; option: ReturnType<typeof groupedBarOption> } | null = null;

  splitComparisonOption() {
    const key = this.selectedModelId;
    if (this.splitComparisonOptionCache?.key === key) return this.splitComparisonOptionCache.option;
    const rows = this.splitComparison;
    const option = groupedBarOption(
      rows.map((r) => r.metric),
      [
        { name: 'test', data: rows.map((r) => r.test) },
        { name: 'validation', data: rows.map((r) => r.validation) },
      ],
      { yMax: 1, valueFormatter: (v: number) => v.toFixed(3) },
    );
    this.splitComparisonOptionCache = { key, option };
    return option;
  }

  private confusionHeatmapOptionCache: { key: string; option: ReturnType<typeof heatmapOption> } | null = null;

  confusionHeatmapOption(cm: { tp: number; fp: number; fn: number; tn: number } | undefined) {
    const key = this.selectedModelId;
    if (this.confusionHeatmapOptionCache?.key === key) return this.confusionHeatmapOptionCache.option;
    if (!cm) return {};
    const option = heatmapOption(['Predicted negative', 'Predicted positive'], ['Actual negative', 'Actual positive'], [
      { x: 1, y: 1, value: cm.tp },
      { x: 1, y: 0, value: cm.fp },
      { x: 0, y: 1, value: cm.fn },
      { x: 0, y: 0, value: cm.tn },
    ]);
    this.confusionHeatmapOptionCache = { key, option };
    return option;
  }

  exportReport(): void {
    const model = this.selectedModel;
    if (!model) return;
    const report = {
      modelId: model.id,
      architecture: model.architecture,
      benchmarkDatasetId: model.benchmarkDatasetId,
      seed: model.seed,
      metrics: model.metrics,
      checkpointPath: model.checkpointPath,
      exportedAt: new Date().toISOString(),
    };
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `evaluation-report-${model.id.slice(0, 8)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }
}
