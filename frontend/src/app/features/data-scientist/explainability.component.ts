import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { ModelService } from '../../core/api/model.service';
import { ProjectService } from '../../core/api/project.service';
import { ModelDto, ProjectDto, SupplierExplanationDto } from '../../core/models/models';

/**
 * Real implementation of "Explainability" (was mock-only in
 * UI design/quantum-supply-prototype/data-scientist/explainability.html).
 *
 * Real per-supplier feature-importance via PyG's GNNExplainer (not SHAP --
 * see explain_adapter.py's module docstring for why SHAP is the wrong tool
 * for a GNN). Minimal first slice, honestly scoped: per-INPUT-FEATURE
 * importance for one supplier at the latest test-split time it has an
 * example for. Does NOT include edge/neighbor importance (the ego-graph
 * the original mockup's `cyNeighborhood` wants) -- GNNExplainer's hetero
 * edge masks fail for relation types outside this model's receptive
 * field, which needs its own follow-up to handle honestly.
 */
@Component({
  selector: 'app-explainability',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './explainability.component.html',
})
export class ExplainabilityComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly models = signal<ModelDto[]>([]);
  readonly loadingModels = signal(false);
  readonly explaining = signal(false);
  readonly explanation = signal<SupplierExplanationDto | null>(null);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';
  selectedModelId = '';
  supplierId = 'supplier_0';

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
          this.errorMessage.set('Could not load experiments: ' + (err.message ?? 'unknown error'));
          return of([] as ModelDto[]);
        }),
      )
      .subscribe((models) => {
        this.models.set(models.filter((m) => m.status === 'completed'));
        this.loadingModels.set(false);
        if (this.models().length && !this.selectedModelId) this.selectedModelId = this.models()[0].id;
      });
  }

  explain(): void {
    if (!this.selectedProjectId || !this.selectedModelId || !this.supplierId.trim()) return;
    this.errorMessage.set(null);
    this.explanation.set(null);
    this.explaining.set(true);
    this.modelService.explain(this.selectedProjectId, this.selectedModelId, this.supplierId.trim()).subscribe({
      next: (explanation) => {
        this.explaining.set(false);
        this.explanation.set(explanation);
      },
      error: (err) => {
        this.explaining.set(false);
        this.errorMessage.set('Could not compute explanation: ' + (err.error?.message ?? err.message ?? 'unknown error'));
      },
    });
  }
}
