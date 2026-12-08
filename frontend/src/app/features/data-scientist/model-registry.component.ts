import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { ModelService } from '../../core/api/model.service';
import { ProjectService } from '../../core/api/project.service';
import { ModelDto, ProjectDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { donutOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Model Registry" (was mock-only client-side
 * state in UI design/quantum-supply-prototype/data-scientist/model-registry.html).
 * Promote/rollback call the real backend (ModelPromotionService), which
 * enforces the same "at most one production model per project" rule the
 * prototype's mock JS simulated client-side.
 *
 * "Publish embeddings to Quantum Engineer" is now REAL: calls
 * `EmbeddingPublicationService` (backend) -> `embedding_adapter.py`
 * (python-runtime), which runs the frozen trained encoder over the real
 * benchmark and writes a real per-supplier, per-timestep embeddings CSV
 * next to the model's checkpoint.
 *
 * UPDATE (this phase): discoverability is now real end-to-end -- the
 * Quantum Engineer workspace's "Embedding Studio" page genuinely calls
 * `GET /quantum/embeddings` (`myPublishedEmbeddings()`) to list and
 * project exactly the embeddings published from here, then runs a real
 * PCA projection over them. The stale claim that the Quantum Engineer
 * workspace "remains entirely NOT_STARTED" is removed below; that
 * persona was fully built out this phase.
 *
 * Visually enriched (mockup had 12 badges/grid cards over fixture
 * data): real stat cards and a real per-stage breakdown, computed from
 * the exact models already loaded.
 */
@Component({
  selector: 'app-model-registry',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './model-registry.component.html',
})
export class ModelRegistryComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly models = signal<ModelDto[]>([]);
  readonly loadingProjects = signal(true);
  readonly loadingModels = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly actionInFlightId = signal<string | null>(null);

  selectedProjectId = '';

  constructor(
    private projectService: ProjectService,
    private modelService: ModelService,
  ) {}

  ngOnInit(): void {
    this.loadProjects();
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

  get stageBreakdown(): { stage: string; count: number; fraction: number }[] {
    const models = this.models();
    const counts = new Map<string, number>();
    for (const m of models) counts.set(m.stage, (counts.get(m.stage) ?? 0) + 1);
    const total = models.length || 1;
    return [...counts.entries()].map(([stage, count]) => ({ stage, count, fraction: count / total }));
  }

  stageDonutOption() {
    return donutOption(this.stageBreakdown.map((s) => ({ name: s.stage, value: s.count })));
  }

  get publishedCount(): number {
    return this.models().filter((m) => m.embeddingsPath).length;
  }

  prAuc(model: ModelDto): string {
    const metrics = model.metrics as any;
    const value = metrics?.test?.pr_auc ?? metrics?.bestValPrAuc ?? null;
    return typeof value === 'number' ? value.toFixed(3) : '—';
  }

  promote(model: ModelDto): void {
    this.errorMessage.set(null);
    this.actionInFlightId.set(model.id);
    this.modelService
      .promote(this.selectedProjectId, model.id)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Promote failed: ' + (err.error?.message ?? err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe(() => {
        this.actionInFlightId.set(null);
        this.loadModels();
      });
  }

  rollback(model: ModelDto): void {
    this.errorMessage.set(null);
    this.actionInFlightId.set(model.id);
    this.modelService
      .rollback(this.selectedProjectId, model.id)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Rollback failed: ' + (err.error?.message ?? err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe(() => {
        this.actionInFlightId.set(null);
        this.loadModels();
      });
  }

  publishEmbeddings(model: ModelDto): void {
    this.errorMessage.set(null);
    this.actionInFlightId.set(model.id);
    this.modelService
      .publishEmbeddings(this.selectedProjectId, model.id)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Publish embeddings failed: ' + (err.error?.message ?? err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe(() => {
        this.actionInFlightId.set(null);
        this.loadModels();
      });
  }
}
