import { CommonModule } from '@angular/common';
import { Component, OnInit, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { DatasetVersionDto, ProjectDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { donutOption, lineChartOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Data Engineering Overview" (was mock-only
 * static numbers in UI design/quantum-supply-prototype/data-engineer/index.html).
 * Every number here is derived from the real DatasetVersionDto[] already
 * returned by DatasetService.list() -- no new backend endpoint needed.
 * "Drift alerts" from the prototype has NO backing data anywhere in this
 * platform (no drift-detection job exists) and is intentionally shown as
 * "Not available" rather than fabricated.
 *
 * Visually enriched (mockup had 4 Chart.js canvases over fixture data;
 * none of that is real here, so instead of faking charts this adds real
 * visuals from data already loaded): a real dataset-status breakdown
 * bar, a real per-check quality breakdown (the 3 real validation checks
 * individually, not just their aggregate score), and a real
 * chronological node-count bar across this project's own dataset
 * history (real createdAt timestamps, same pattern used on Supply Chain
 * SME's Historical Analytics).
 */
@Component({
  selector: 'app-data-engineer-overview',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, ChartCardComponent],
  templateUrl: './overview.component.html',
})
export class DataEngineerOverviewComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly loading = signal(true);
  readonly errorMessage = signal<string | null>(null);

  readonly latestReady = computed(() => {
    const ready = this.datasets()
      .filter((d) => d.status === 'ready')
      .sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime());
    return ready[0] ?? null;
  });

  readonly activePipelines = computed(
    () => this.datasets().filter((d) => d.status === 'generating' || d.status === 'validating' || d.status === 'queued').length,
  );

  readonly qualityScore = computed(() => {
    const report = this.latestReady()?.validationReport as any;
    if (!report) return null;
    const checks: boolean[] = [];
    if (report.severity_monotonicity) checks.push(!!report.severity_monotonicity.severity_5_exceeds_severity_1);
    if (report.geographic_isolation) checks.push((report.geographic_isolation.violations ?? []).length === 0);
    if (report.single_source_concentration) checks.push((report.single_source_concentration.violations ?? []).length === 0);
    if (!checks.length) return null;
    return Math.round((checks.filter(Boolean).length / checks.length) * 100);
  });

  readonly recentDatasets = computed(() =>
    [...this.datasets()].sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()).slice(0, 5),
  );

  selectedProjectId = '';

  constructor(
    private projectService: ProjectService,
    private datasetService: DatasetService,
  ) {}

  ngOnInit(): void {
    this.loading.set(true);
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
        if (projects.length) {
          this.selectedProjectId = projects[0].id;
          this.loadDatasets();
        } else {
          this.loading.set(false);
        }
      });
  }

  get datasetStatusBreakdown(): { status: string; count: number; fraction: number }[] {
    const datasets = this.datasets();
    const counts = new Map<string, number>();
    for (const d of datasets) counts.set(d.status, (counts.get(d.status) ?? 0) + 1);
    const total = datasets.length || 1;
    return [...counts.entries()].map(([status, count]) => ({ status, count, fraction: count / total }));
  }

  /** The latest ready dataset's 3 real validation checks, individually
   * -- not just the aggregate score the stat card shows. */
  get qualityChecks(): { name: string; passed: boolean | null }[] {
    const report = this.latestReady()?.validationReport as any;
    if (!report) return [];
    const checks: { name: string; passed: boolean | null }[] = [];
    if (report.severity_monotonicity) {
      checks.push({ name: 'Severity monotonicity', passed: !!report.severity_monotonicity.severity_5_exceeds_severity_1 });
    }
    if (report.geographic_isolation) {
      checks.push({ name: 'Geographic isolation', passed: (report.geographic_isolation.violations ?? []).length === 0 });
    }
    if (report.single_source_concentration) {
      checks.push({ name: 'Single-source concentration', passed: (report.single_source_concentration.violations ?? []).length === 0 });
    }
    return checks;
  }

  get chronologicalDatasets(): DatasetVersionDto[] {
    return [...this.datasets()]
      .filter((d) => d.nodeCount != null)
      .sort((a, b) => new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime());
  }

  get maxChronologicalNodeCount(): number {
    return Math.max(...this.chronologicalDatasets.map((d) => d.nodeCount ?? 0), 1);
  }

  statusDonutOption() {
    return donutOption(this.datasetStatusBreakdown.map((s) => ({ name: s.status, value: s.count })));
  }

  nodeCountLineOption() {
    return lineChartOption([
      {
        name: 'Node count',
        area: true,
        data: this.chronologicalDatasets.map((d) => ({ x: new Date(d.createdAt).toLocaleDateString(), y: d.nodeCount ?? 0 })),
      },
    ]);
  }

  loadDatasets(): void {
    if (!this.selectedProjectId) return;
    this.loading.set(true);
    this.datasetService
      .list(this.selectedProjectId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load datasets: ' + (err.message ?? 'unknown error'));
          return of([] as DatasetVersionDto[]);
        }),
      )
      .subscribe((datasets) => {
        this.datasets.set(datasets);
        this.loading.set(false);
      });
  }
}
