import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { ModelService } from '../../core/api/model.service';
import { ProjectService } from '../../core/api/project.service';
import { ModelDto, ProjectDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { lollipopOption } from '../../shared/viz/chart-builders';
import { MultiSeedExperimentAnalysisComponent } from '../../shared/research/multi-seed-experiment-analysis.component';

/**
 * Real implementation of "Model Comparison" (was mock-only in
 * UI design/quantum-supply-prototype/data-scientist/model-comparison.html).
 * Compares real, already-persisted experiments (GnnModel rows) -- no new
 * research experiments are run to populate this page, per the task's own
 * restriction. Sorting/filtering are applied client-side over the real
 * fetched list.
 *
 * Visually enriched (mockup had 8 Chart.js canvases over fixture data):
 * a real PR-AUC comparison bar across every completed experiment, and
 * (once 2+ are checked) a real side-by-side bar for just the selected
 * subset -- the same real numbers the tables below already show.
 */
@Component({
  selector: 'app-model-comparison',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent, MultiSeedExperimentAnalysisComponent],
  templateUrl: './model-comparison.component.html',
})
export class ModelComparisonComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly models = signal<ModelDto[]>([]);
  readonly selectedIds = signal<Set<string>>(new Set());
  readonly loadingModels = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';
  sortBy: 'pr_auc' | 'roc_auc' | 'createdAt' = 'pr_auc';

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
        this.models.set(models.filter((m) => m.status === 'completed'));
        this.loadingModels.set(false);
      });
  }

  toggleSelected(id: string): void {
    const set = new Set(this.selectedIds());
    if (set.has(id)) set.delete(id);
    else set.add(id);
    this.selectedIds.set(set);
  }

  prAuc(m: ModelDto): number | null {
    return (m.metrics as any)?.test?.pr_auc ?? null;
  }

  rocAuc(m: ModelDto): number | null {
    return (m.metrics as any)?.test?.roc_auc ?? null;
  }

  get sortedModels(): ModelDto[] {
    const list = [...this.models()];
    if (this.sortBy === 'createdAt') {
      return list.sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime());
    }
    const key = this.sortBy;
    return list.sort((a, b) => {
      const av = key === 'pr_auc' ? this.prAuc(a) : this.rocAuc(a);
      const bv = key === 'pr_auc' ? this.prAuc(b) : this.rocAuc(b);
      return (bv ?? -1) - (av ?? -1);
    });
  }

  get comparedModels(): ModelDto[] {
    return this.sortedModels.filter((m) => this.selectedIds().has(m.id));
  }

  get allWithPrAuc(): { model: ModelDto; prAuc: number }[] {
    return this.sortedModels
      .map((model) => ({ model, prAuc: this.prAuc(model) }))
      .filter((r): r is { model: ModelDto; prAuc: number } => r.prAuc !== null);
  }

  get maxPrAuc(): number {
    return Math.max(...this.allWithPrAuc.map((r) => r.prAuc), 0.001);
  }

  rankingHeight(): number {
    return Math.max(160, this.allWithPrAuc.length * 32);
  }

  prAucRankingOption() {
    return lollipopOption(
      this.allWithPrAuc.map((r) => ({ label: `${r.model.architecture} (${r.model.id.slice(0, 8)})`, value: r.prAuc })),
      { valueFormatter: (v) => v.toFixed(3) },
    );
  }
}
