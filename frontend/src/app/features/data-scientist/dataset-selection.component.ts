import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { DatasetVersionDto, ProjectDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { donutOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Dataset Selection" (was mock-only, hardcoded
 * benchmark-only selection in
 * UI design/quantum-supply-prototype/data-scientist/dataset-selection.html).
 *
 * This is the real bridge Architecture Studio's own code comment used to
 * flag as missing: a Data Scientist can now browse real datasets
 * generated through the Data Engineer workspace, inspect their real
 * metadata/schema/validation status, and "promote" a ready one into a
 * real, trainable GNN benchmark via the new
 * `DatasetBenchmarkPromotionService` (backend) /
 * `benchmark_adapter.py` (python-runtime) -- no fabricated bridge, no
 * client-side pretending. Once promoted, "Use in Architecture Studio"
 * carries the real benchmark id forward via a router query param, which
 * `TrainModelComponent` reads and pre-selects.
 *
 * Visually enriched (mockup had 3 Chart.js canvases/1 SVG over fixture
 * data): real stat cards and a real dataset-status breakdown, computed
 * from the exact datasets already loaded.
 */
@Component({
  selector: 'app-dataset-selection',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './dataset-selection.component.html',
})
export class DatasetSelectionComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly loadingDatasets = signal(false);
  readonly promotingId = signal<string | null>(null);
  readonly errorMessage = signal<string | null>(null);
  readonly expandedId = signal<string | null>(null);
  readonly searchTerm = signal('');

  selectedProjectId = '';

  constructor(
    private projectService: ProjectService,
    private datasetService: DatasetService,
    private router: Router,
  ) {}

  ngOnInit(): void {
    this.projectService
      .list()
      .pipe(catchError(() => of([] as ProjectDto[])))
      .subscribe((projects) => {
        this.projects.set(projects);
        if (projects.length) {
          this.selectedProjectId = projects[0].id;
          this.loadDatasets();
        }
      });
  }

  loadDatasets(): void {
    if (!this.selectedProjectId) return;
    this.loadingDatasets.set(true);
    this.errorMessage.set(null);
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
        this.loadingDatasets.set(false);
      });
  }

  get promotedCount(): number {
    return this.datasets().filter((d) => d.benchmarkId).length;
  }

  get statusBreakdown(): { status: string; count: number; fraction: number }[] {
    const datasets = this.datasets();
    const counts = new Map<string, number>();
    for (const d of datasets) counts.set(d.status, (counts.get(d.status) ?? 0) + 1);
    const total = datasets.length || 1;
    return [...counts.entries()].map(([status, count]) => ({ status, count, fraction: count / total }));
  }

  statusDonutOption() {
    return donutOption(this.statusBreakdown.map((s) => ({ name: s.status, value: s.count })));
  }

  get filteredDatasets(): DatasetVersionDto[] {
    const term = this.searchTerm().trim().toLowerCase();
    const all = [...this.datasets()].sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime());
    if (!term) return all;
    return all.filter((d) => d.versionLabel.toLowerCase().includes(term) || d.status.toLowerCase().includes(term));
  }

  toggleExpanded(id: string): void {
    this.expandedId.set(this.expandedId() === id ? null : id);
  }

  qualityChecks(dataset: DatasetVersionDto): { label: string; passed: boolean }[] {
    const report = dataset.validationReport as any;
    if (!report) return [];
    const checks: { label: string; passed: boolean }[] = [];
    if (report.severity_monotonicity) {
      checks.push({ label: 'Severity monotonicity', passed: !!report.severity_monotonicity.severity_5_exceeds_severity_1 });
    }
    if (report.geographic_isolation) {
      checks.push({ label: 'Geographic isolation', passed: (report.geographic_isolation.violations ?? []).length === 0 });
    }
    if (report.single_source_concentration) {
      checks.push({ label: 'Single-source concentration', passed: (report.single_source_concentration.violations ?? []).length === 0 });
    }
    return checks;
  }

  promote(dataset: DatasetVersionDto): void {
    this.errorMessage.set(null);
    this.promotingId.set(dataset.id);
    this.datasetService
      .promoteToBenchmark(this.selectedProjectId, dataset.id)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not promote dataset to a training benchmark: ' + (err.error?.message ?? err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe(() => {
        this.promotingId.set(null);
        this.loadDatasets();
      });
  }

  useInArchitectureStudio(dataset: DatasetVersionDto): void {
    if (!dataset.benchmarkId) return;
    this.router.navigate(['/data-scientist'], { queryParams: { benchmark: dataset.benchmarkId } });
  }
}
