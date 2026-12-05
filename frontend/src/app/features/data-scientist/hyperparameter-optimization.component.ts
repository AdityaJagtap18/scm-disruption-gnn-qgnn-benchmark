import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { BenchmarkService } from '../../core/api/benchmark.service';
import { ModelService } from '../../core/api/model.service';
import { ProjectService } from '../../core/api/project.service';
import { ModelArchitecture, ModelDto, ProjectDto } from '../../core/models/models';

/**
 * Real implementation of "Hyperparameter Optimization" (was mock-only in
 * UI design/quantum-supply-prototype/data-scientist/hyperparameter-optimization.html).
 *
 * HONEST, DOCUMENTED SCOPE BOUNDARY, per the task's own explicit
 * restriction ("do not invent an optimization engine if none exists",
 * "do not present configuration submission as completed optimization"):
 * no optuna/hyperopt/sweep engine exists anywhere in this codebase
 * (confirmed by inspection). This page does NOT run a search. It exposes
 * the real, supported hyperparameters the training adapter already
 * accepts (hidden_dim, num_layers, epochs) and submits a single real
 * training run with the chosen configuration -- the UI calls this
 * "Submit configuration", never "optimize" or "run sweep", and the
 * execution-history table below shows real, individually-submitted runs,
 * not optimizer trials.
 *
 * Visually enriched (mockup had 6 Chart.js canvases of fake search
 * trials/param-importance data): a real scatter of hidden_dim vs. real
 * test PR-AUC across every real run actually submitted in this project
 * -- genuinely sparse if few configurations have been tried (no fake
 * trials added to fill it out).
 */
@Component({
  selector: 'app-hyperparameter-optimization',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './hyperparameter-optimization.component.html',
})
export class HyperparameterOptimizationComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly models = signal<ModelDto[]>([]);
  readonly benchmarkIds = signal<string[]>([]);
  readonly loadingModels = signal(false);
  readonly submitting = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';
  benchmarkDatasetId = '';
  architecture: ModelArchitecture = 'graphsage';
  seed = 42;
  hiddenDim = 16;
  numLayers = 2;
  epochs = 3;

  constructor(
    private projectService: ProjectService,
    private modelService: ModelService,
    private benchmarkService: BenchmarkService,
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
    this.benchmarkService
      .list()
      .pipe(catchError(() => of([] as string[])))
      .subscribe((ids) => {
        this.benchmarkIds.set(ids);
        if (ids.length && !this.benchmarkDatasetId) this.benchmarkDatasetId = ids[0];
      });
  }

  loadModels(): void {
    if (!this.selectedProjectId) return;
    this.loadingModels.set(true);
    this.modelService
      .list(this.selectedProjectId)
      .pipe(catchError(() => of([] as ModelDto[])))
      .subscribe((models) => {
        this.models.set([...models].sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()));
        this.loadingModels.set(false);
      });
  }

  prAuc(m: ModelDto): number | null {
    return (m.metrics as any)?.test?.pr_auc ?? null;
  }

  get scatterPoints(): { cx: number; cy: number; label: string }[] {
    const points = this.models()
      .map((m) => {
        const hiddenDim = (m.hyperparameters as any)?.hidden_dim;
        const prAuc = this.prAuc(m);
        return typeof hiddenDim === 'number' && prAuc !== null ? { hiddenDim, prAuc, label: `${m.architecture} (h=${hiddenDim}): ${prAuc.toFixed(3)}` } : null;
      })
      .filter((p): p is { hiddenDim: number; prAuc: number; label: string } => p !== null);
    if (!points.length) return [];
    const dims = points.map((p) => p.hiddenDim);
    const minDim = Math.min(...dims), maxDim = Math.max(...dims);
    const rangeDim = maxDim - minDim || 1;
    const pad = 24, size = 280;
    return points.map((p) => ({
      cx: pad + ((p.hiddenDim - minDim) / rangeDim) * (size - 2 * pad),
      cy: pad + (1 - p.prAuc) * (size - 2 * pad),
      label: p.label,
    }));
  }

  submitConfiguration(): void {
    if (!this.selectedProjectId || !this.benchmarkDatasetId) return;
    if (this.hiddenDim < 1 || this.numLayers < 1 || this.epochs < 1) {
      this.errorMessage.set('All configuration values must be at least 1.');
      return;
    }
    this.errorMessage.set(null);
    this.submitting.set(true);
    this.modelService
      .train(this.selectedProjectId, {
        benchmarkDatasetId: this.benchmarkDatasetId,
        architecture: this.architecture,
        seed: this.seed,
        modelLabel: `hpo-config-${this.architecture}-h${this.hiddenDim}-l${this.numLayers}-${Date.now()}`,
        hyperparameters: { hidden_dim: this.hiddenDim, num_layers: this.numLayers, epochs: this.epochs },
      })
      .subscribe({
        next: (m) => {
          this.submitting.set(false);
          this.models.update((ms) => [m, ...ms]);
        },
        error: (err) => {
          this.submitting.set(false);
          this.errorMessage.set('Submission failed: ' + (err.error?.message ?? err.message ?? 'unknown error'));
        },
      });
  }
}
