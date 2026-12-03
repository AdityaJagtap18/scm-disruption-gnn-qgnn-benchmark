import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { ModelService } from '../../core/api/model.service';
import { ProjectService } from '../../core/api/project.service';
import { ModelDto, ProjectDto } from '../../core/models/models';

/**
 * Real implementation of "Explainability" (was mock-only in
 * UI design/quantum-supply-prototype/data-scientist/explainability.html).
 *
 * HONEST, DOCUMENTED SCOPE BOUNDARY: no SHAP or any other feature-
 * importance/explainability code exists anywhere in
 * `src/scm_dataset/modeling/` (confirmed by inspection -- the closest
 * thing, `representation_analysis.py`/`embedding_analysis.py`, computes
 * embedding-geometry diagnostics, not per-feature importance, and is a
 * different capability). A trained model can still be selected here, but
 * no model has any explainability artifact, because none is ever
 * computed -- so this page always shows the "not available" state,
 * honestly, rather than fabricating feature-importance values or
 * repurposing an unrelated diagnostic as if it were one.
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
}
