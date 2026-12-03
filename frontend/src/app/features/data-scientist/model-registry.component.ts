import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { ModelService } from '../../core/api/model.service';
import { ProjectService } from '../../core/api/project.service';
import { ModelDto, ProjectDto } from '../../core/models/models';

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
 * next to the model's checkpoint. Discoverability by an actual Quantum
 * Engineer workspace page is still blocked (that workspace remains
 * NOT_STARTED entirely — see QUANTUM_ENGINEER_STATUS.md) but the
 * artifact and its publication metadata (path + timestamp) are now real
 * and persisted, not simulated.
 */
@Component({
  selector: 'app-model-registry',
  standalone: true,
  imports: [CommonModule, FormsModule],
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
