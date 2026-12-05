import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { BenchmarkService } from '../../core/api/benchmark.service';
import { ModelService } from '../../core/api/model.service';
import { ProjectService } from '../../core/api/project.service';
import { ModelArchitecture, ModelDto, ProjectDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { donutOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Experiment Manager" (was mock-only in
 * UI design/quantum-supply-prototype/data-scientist/experiment-manager.html).
 *
 * This platform has no separate "Experiment" database entity -- a
 * `GnnModel` row already *is* the experiment record (architecture, seed,
 * hyperparameters, benchmark, status, metrics, checkpoint, linked Job),
 * confirmed by inspecting `backend/.../model/GnnModel.java`. Rather than
 * invent a duplicate, parallel "Experiment" table, this page is a richer
 * management view over that same real data: submit (same real training
 * call Architecture Studio uses), full history across every status (not
 * just completed), detail drawer with the real linked Job's payload and
 * error message as "logs", and archive (new `ModelPromotionService.archive()`).
 *
 * "Cancel execution" is explicitly NOT implemented: no real job
 * cancellation mechanism exists anywhere in this platform (no Celery
 * `revoke` call, no cancel endpoint) -- a Cancel button would be
 * decorative, so it's omitted and the gap is stated here rather than
 * silently left unexplained.
 *
 * Visually enriched (mockup had 9 badges/grid cards over fixture data):
 * real stat cards and a real status breakdown, computed from the exact
 * experiment history already loaded.
 */
@Component({
  selector: 'app-experiment-manager',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './experiment-manager.component.html',
})
export class ExperimentManagerComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly models = signal<ModelDto[]>([]);
  readonly benchmarkIds = signal<string[]>([]);
  readonly loadingModels = signal(false);
  readonly submitting = signal(false);
  readonly actionInFlightId = signal<string | null>(null);
  readonly errorMessage = signal<string | null>(null);
  readonly expandedId = signal<string | null>(null);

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
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load experiments: ' + (err.message ?? 'unknown error'));
          return of([] as ModelDto[]);
        }),
      )
      .subscribe((models) => {
        this.models.set([...models].sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()));
        this.loadingModels.set(false);
      });
  }

  submit(): void {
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
          this.errorMessage.set('Submit failed: ' + (err.error?.message ?? err.message ?? 'unknown error'));
        },
      });
  }

  private pollUntilSettled(modelId: string, attemptsLeft = 40): void {
    if (attemptsLeft <= 0) return;
    setTimeout(() => {
      this.modelService.list(this.selectedProjectId).subscribe((models) => {
        this.models.set([...models].sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()));
        const current = models.find((m) => m.id === modelId);
        if (current && current.status !== 'completed' && current.status !== 'failed' && current.status !== 'cancelled') {
          this.pollUntilSettled(modelId, attemptsLeft - 1);
        }
      });
    }, 2000);
  }

  get statusBreakdown(): { status: string; count: number; fraction: number }[] {
    const models = this.models();
    const counts = new Map<string, number>();
    for (const m of models) counts.set(m.status, (counts.get(m.status) ?? 0) + 1);
    const total = models.length || 1;
    return [...counts.entries()].map(([status, count]) => ({ status, count, fraction: count / total }));
  }

  statusDonutOption() {
    return donutOption(this.statusBreakdown.map((s) => ({ name: s.status, value: s.count })));
  }

  get completedCount(): number {
    return this.models().filter((m) => m.status === 'completed').length;
  }

  toggleExpanded(id: string): void {
    this.expandedId.set(this.expandedId() === id ? null : id);
  }

  archive(model: ModelDto): void {
    this.errorMessage.set(null);
    this.actionInFlightId.set(model.id);
    this.modelService
      .archive(this.selectedProjectId, model.id)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Archive failed: ' + (err.error?.message ?? err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe(() => {
        this.actionInFlightId.set(null);
        this.loadModels();
      });
  }
}
