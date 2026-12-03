import { CommonModule } from '@angular/common';
import { Component, OnInit, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { DatasetVersionDto, ProjectDto } from '../../core/models/models';

interface MonitoringRow {
  dataset: DatasetVersionDto;
  severityMonotonicityOk: boolean | null;
  geoIsolationViolations: number | null;
  singleSourceViolations: number | null;
}

/**
 * Real implementation of "Data Monitoring" (was mock-only in
 * UI design/quantum-supply-prototype/data-engineer/data-monitoring.html).
 * Builds a real history view from every dataset version's own real
 * `validationReport` (already returned by the existing
 * GET /projects/{id}/datasets endpoint) -- no new backend endpoint
 * needed, and no fabricated historical trend lines: only dataset
 * versions that actually exist appear here.
 */
@Component({
  selector: 'app-data-monitoring',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './data-monitoring.component.html',
})
export class DataMonitoringComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly loading = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';

  readonly rows = computed<MonitoringRow[]>(() =>
    [...this.datasets()]
      .sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime())
      .map((dataset) => {
        const report = dataset.validationReport as any;
        return {
          dataset,
          severityMonotonicityOk: report?.severity_monotonicity ? !!report.severity_monotonicity.severity_5_exceeds_severity_1 : null,
          geoIsolationViolations: report?.geographic_isolation ? (report.geographic_isolation.violations ?? []).length : null,
          singleSourceViolations: report?.single_source_concentration ? (report.single_source_concentration.violations ?? []).length : null,
        };
      }),
  );

  readonly failedCount = computed(() => this.datasets().filter((d) => d.status === 'failed').length);
  readonly readyCount = computed(() => this.datasets().filter((d) => d.status === 'ready').length);

  constructor(
    private projectService: ProjectService,
    private datasetService: DatasetService,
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
