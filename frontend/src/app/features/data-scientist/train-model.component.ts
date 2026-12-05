import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { catchError, of } from 'rxjs';
import { BenchmarkService } from '../../core/api/benchmark.service';
import { ModelService } from '../../core/api/model.service';
import { ProjectService } from '../../core/api/project.service';
import { ModelArchitecture, ModelDto, ProjectDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { lollipopOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of the "Architecture Studio" page (mock-only in
 * UI design/quantum-supply-prototype/data-scientist/). Wired to the
 * backend's already-working training flow (ModelController ->
 * ModelTrainingService -> python-runtime -> Celery -> modeling.train_graphsage,
 * unmodified). No GNN/QGNN research code touched by this page.
 *
 * `benchmarkDatasetId` is now a REAL, DYNAMIC list from
 * `GET /api/v1/benchmarks` (backed by the real `data/benchmark/`
 * directory on disk) instead of a hardcoded 4-id array -- it includes the
 * original 4 pre-built benchmarks AND any dataset promoted via the Data
 * Engineer -> Data Scientist "Dataset Selection" page's new
 * `promoteToBenchmark()` bridge (see `dataset-selection.component.ts`
 * and `BACKEND_INTEGRATION.md` for the new `benchmark_adapter.py`).
 *
 * Visually enriched (mockup had an SVG architecture diagram + 15
 * cards): a real layer-box diagram drawn from the exact hidden_dim/
 * num_layers values currently configured in the form above it (not a
 * generic illustration), and a real test-PR-AUC comparison bar across
 * completed models, extracted from each model's own real stored
 * `metrics` JSON -- the same numbers the raw JSON dump below already
 * shows, just pulled out for a quick visual comparison.
 */
@Component({
  selector: 'app-train-model',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './train-model.component.html',
})
export class TrainModelComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly models = signal<ModelDto[]>([]);
  readonly benchmarkIds = signal<string[]>([]);
  readonly loadingProjects = signal(true);
  readonly loadingModels = signal(false);
  readonly submitting = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';
  benchmarkDatasetId = '';
  architecture: ModelArchitecture = 'graphsage';
  seed = 42;
  modelLabel = '';
  hiddenDim = 16;
  numLayers = 2;
  epochs = 3;

  constructor(
    private projectService: ProjectService,
    private modelService: ModelService,
    private benchmarkService: BenchmarkService,
    private route: ActivatedRoute,
  ) {}

  ngOnInit(): void {
    this.loadProjects();
    this.loadBenchmarks();
  }

  loadBenchmarks(): void {
    const requested = this.route.snapshot.queryParamMap.get('benchmark');
    this.benchmarkService
      .list()
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load available benchmarks: ' + (err.message ?? 'unknown error'));
          return of([] as string[]);
        }),
      )
      .subscribe((ids) => {
        this.benchmarkIds.set(ids);
        if (requested && ids.includes(requested)) {
          this.benchmarkDatasetId = requested;
        } else if (ids.length && !this.benchmarkDatasetId) {
          this.benchmarkDatasetId = ids[0];
        }
      });
  }

  loadProjects(): void {
    this.loadingProjects.set(true);
    this.projectService
      .list()
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load projects: ' + (err.message ?? 'unknown error'));
          return of([] as ProjectDto[]);
        }),
      )
      .subscribe((projects) => {
        this.projects.set(projects);
        this.loadingProjects.set(false);
        if (projects.length && !this.selectedProjectId) {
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
      });
  }

  train(): void {
    if (!this.selectedProjectId || !this.modelLabel.trim() || !this.benchmarkDatasetId) return;
    this.errorMessage.set(null);
    this.submitting.set(true);
    this.modelService
      .train(this.selectedProjectId, {
        benchmarkDatasetId: this.benchmarkDatasetId,
        architecture: this.architecture,
        seed: this.seed,
        modelLabel: this.modelLabel.trim(),
        hyperparameters: { hidden_dim: this.hiddenDim, num_layers: this.numLayers, epochs: this.epochs },
      })
      .subscribe({
        next: (m) => {
          this.submitting.set(false);
          this.modelLabel = '';
          this.models.update((ms) => [m, ...ms]);
          this.pollUntilSettled(m.id);
        },
        error: (err) => {
          this.submitting.set(false);
          this.errorMessage.set('Training request failed: ' + (err.error?.message ?? err.message ?? 'unknown error'));
        },
      });
  }

  private pollUntilSettled(modelId: string, attemptsLeft = 40): void {
    if (attemptsLeft <= 0) return;
    setTimeout(() => {
      this.modelService.list(this.selectedProjectId).subscribe((models) => {
        this.models.set(models);
        const current = models.find((m) => m.id === modelId);
        if (current && current.status !== 'completed' && current.status !== 'failed' && current.status !== 'cancelled') {
          this.pollUntilSettled(modelId, attemptsLeft - 1);
        }
      });
    }, 2000);
  }

  metricEntries(metrics: Record<string, unknown> | null): [string, unknown][] {
    return metrics ? Object.entries(metrics) : [];
  }

  private testPrAuc(m: ModelDto): number | null {
    const test = (m.metrics as any)?.test;
    const v = test?.pr_auc;
    return typeof v === 'number' ? v : null;
  }

  get modelsWithPrAuc(): { model: ModelDto; prAuc: number }[] {
    return this.models()
      .map((model) => ({ model, prAuc: this.testPrAuc(model) }))
      .filter((r): r is { model: ModelDto; prAuc: number } => r.prAuc !== null);
  }

  get maxPrAuc(): number {
    return Math.max(...this.modelsWithPrAuc.map((r) => r.prAuc), 0.001);
  }

  rankingHeight(): number {
    return Math.max(160, this.modelsWithPrAuc.length * 32);
  }

  prAucRankingOption() {
    return lollipopOption(
      this.modelsWithPrAuc.map((r) => ({ label: `${r.model.architecture} · ${r.model.benchmarkDatasetId}`, value: r.prAuc })),
      { valueFormatter: (v) => v.toFixed(3) },
    );
  }

  get layerIndices(): number[] {
    return Array.from({ length: Math.max(0, this.numLayers) }, (_, i) => i);
  }
}
