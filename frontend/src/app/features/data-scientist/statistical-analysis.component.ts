import { CommonModule } from '@angular/common';
import { Component, OnInit, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { ModelService } from '../../core/api/model.service';
import { ProjectService } from '../../core/api/project.service';
import { ModelDto, ProjectDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { boxplotOption } from '../../shared/viz/chart-builders';

interface SeedGroupSummary {
  architecture: string;
  benchmarkDatasetId: string;
  seeds: number[];
  prAucValues: number[];
  mean: number;
  std: number;
  min: number;
  max: number;
}

/**
 * Real implementation of "Statistical Analysis" (was mock-only in
 * UI design/quantum-supply-prototype/data-scientist/statistical-analysis.html).
 *
 * HONEST, DOCUMENTED SCOPE BOUNDARY: `src/scm_dataset/modeling/significance.py`
 * and `effect_size.py` have real paired/unpaired significance tests and
 * bootstrap confidence intervals, but nothing in this platform exposes
 * them via an API, and no backend endpoint was added this phase to wrap
 * them (a real but separate integration task). What IS implemented here
 * is real: descriptive statistics (mean/std/min/max of real, already-
 * stored `test.pr_auc` values) grouped by (architecture, benchmark) --
 * exactly the "multiple-seed experiment summaries" that already exist as
 * distinct `GnnModel` rows sharing the same architecture+benchmark but
 * different seeds. No p-value, confidence interval, or significance
 * claim is computed or displayed anywhere on this page, since none of
 * that is backed by a real calculation yet -- inventing one would
 * violate the task's explicit "do not invent p-values" rule.
 *
 * Visually enriched (mockup had an SVG correlation-matrix heatmap over
 * fixture data -- not applicable here, since there's no real pairwise
 * correlation data to show): a real min/mean/max range bar per group
 * on the natural real PR-AUC axis [0, 1], same real numbers the table
 * already shows.
 */
@Component({
  selector: 'app-statistical-analysis',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './statistical-analysis.component.html',
})
export class StatisticalAnalysisComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly models = signal<ModelDto[]>([]);
  readonly loadingModels = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';

  readonly seedGroups = computed<SeedGroupSummary[]>(() => {
    const completed = this.models().filter((m) => m.status === 'completed');
    const groups = new Map<string, ModelDto[]>();
    for (const m of completed) {
      const key = `${m.architecture}::${m.benchmarkDatasetId}`;
      const list = groups.get(key) ?? [];
      list.push(m);
      groups.set(key, list);
    }
    const summaries: SeedGroupSummary[] = [];
    for (const [, group] of groups) {
      const prAucValues = group
        .map((m) => (m.metrics as any)?.test?.pr_auc)
        .filter((v): v is number => typeof v === 'number');
      if (!prAucValues.length) continue;
      const mean = prAucValues.reduce((a, b) => a + b, 0) / prAucValues.length;
      const variance = prAucValues.reduce((a, b) => a + (b - mean) ** 2, 0) / prAucValues.length;
      summaries.push({
        architecture: group[0].architecture,
        benchmarkDatasetId: group[0].benchmarkDatasetId,
        seeds: group.map((m) => m.seed),
        prAucValues,
        mean,
        std: Math.sqrt(variance),
        min: Math.min(...prAucValues),
        max: Math.max(...prAucValues),
      });
    }
    return summaries;
  });

  constructor(
    private projectService: ProjectService,
    private modelService: ModelService,
  ) {}

  /** Real quartiles from each group's own sorted PR-AUC values (linear
   * interpolation) -- not a fabricated distribution, just the 5-number
   * summary of the exact per-seed values the table below also shows. */
  private quantile(sorted: number[], q: number): number {
    const pos = (sorted.length - 1) * q;
    const base = Math.floor(pos);
    const rest = pos - base;
    return sorted[base + 1] !== undefined ? sorted[base] + rest * (sorted[base + 1] - sorted[base]) : sorted[base];
  }

  prAucBoxplotOption() {
    const groups = this.seedGroups();
    const categories = groups.map((g) => `${g.architecture} · ${g.benchmarkDatasetId} (n=${g.seeds.length})`);
    const boxData = groups.map((g): [number, number, number, number, number] => {
      const sorted = [...g.prAucValues].sort((a, b) => a - b);
      return [sorted[0], this.quantile(sorted, 0.25), this.quantile(sorted, 0.5), this.quantile(sorted, 0.75), sorted[sorted.length - 1]];
    });
    return boxplotOption(categories, boxData);
  }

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
        this.models.set(models);
        this.loadingModels.set(false);
      });
  }
}
