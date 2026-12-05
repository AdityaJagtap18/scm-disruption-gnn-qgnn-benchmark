import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { DatasetVersionDto, ProjectDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { lineChartOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Historical Analytics" (was a fake Chart.js
 * timeline chart in
 * UI design/quantum-supply-prototype/supply-chain-sme/historical-analytics.html).
 * Reuses the exact same real validation-history data Data Engineer's
 * "Data Monitoring" page already shows (`validationReport` already
 * returned by the existing datasets endpoint) -- same data, SME framing
 * (data quality over time as an operational-history signal), no new
 * backend endpoint.
 *
 * Added: a real chronological bar of node/edge counts per dataset
 * version -- these datasets have real `createdAt` timestamps and real
 * node/edge counts (unlike, e.g., the Quantum Engineer historical runs,
 * which have no real chronological ordering), so a real timeline is
 * genuinely supportable here, not fabricated.
 */
@Component({
  selector: 'app-historical-analytics',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './historical-analytics.component.html',
})
export class HistoricalAnalyticsComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly loading = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';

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
          this.errorMessage.set('Could not load history: ' + (err.message ?? 'unknown error'));
          return of([] as DatasetVersionDto[]);
        }),
      )
      .subscribe((datasets) => {
        this.datasets.set([...datasets].sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()));
        this.loading.set(false);
      });
  }

  singleSourceCount(d: DatasetVersionDto): number | null {
    const report = d.validationReport as any;
    return report?.single_source_concentration?.num_single_source_materials ?? null;
  }

  get chronological(): DatasetVersionDto[] {
    return [...this.datasets()].sort((a, b) => new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime());
  }

  nodeCountLineOption() {
    return lineChartOption([
      { name: 'Node count', area: true, data: this.chronological.map((d) => ({ x: new Date(d.createdAt).toLocaleDateString(), y: d.nodeCount ?? 0 })) },
    ]);
  }

  get maxNodeCount(): number {
    return Math.max(...this.chronological.map((d) => d.nodeCount ?? 0), 1);
  }
}
