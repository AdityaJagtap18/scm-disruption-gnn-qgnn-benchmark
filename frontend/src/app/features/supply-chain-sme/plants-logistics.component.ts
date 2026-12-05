import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { SmeService } from '../../core/api/sme.service';
import { DatasetVersionDto, PlantsLogisticsSummaryDto, ProjectDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { donutOption, rankedBarOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Plants & Logistics" (was an inline SVG
 * geo-map with fake plant coordinates in
 * UI design/quantum-supply-prototype/supply-chain-sme/plants-logistics.html).
 *
 * HONEST SCOPE: this dataset's schema has no real latitude/longitude or
 * any other real geographic coordinate for a plant (`schema/nodes.py`'s
 * `Plant` dataclass has `region_id` only) -- a geo-map would have to
 * invent fake coordinates, so none is shown. Real data instead, from a
 * new backend aggregation (`SmeAnalyticsService.plantsLogisticsSummary`,
 * reading the chosen dataset's full real `graph/nodes.csv` (plant
 * attributes) + `operations/production.csv` + `operations/deliveries.csv`,
 * not the 500-row-capped generic preview): each plant's real structural
 * attributes (capacity, utilization, resilience, downtime cost,
 * recovery rate) plus its real total recorded production and delivered
 * quantity.
 */
@Component({
  selector: 'app-plants-logistics',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './plants-logistics.component.html',
})
export class PlantsLogisticsComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly summary = signal<PlantsLogisticsSummaryDto | null>(null);
  readonly loadingDatasets = signal(false);
  readonly loadingSummary = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';
  selectedDatasetId = '';

  constructor(
    private projectService: ProjectService,
    private datasetService: DatasetService,
    private smeService: SmeService,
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
    this.summary.set(null);
    this.loadingDatasets.set(true);
    this.datasetService
      .list(this.selectedProjectId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load datasets: ' + (err.message ?? 'unknown error'));
          return of([] as DatasetVersionDto[]);
        }),
      )
      .subscribe((datasets) => {
        this.datasets.set(datasets.filter((d) => d.status === 'ready'));
        this.loadingDatasets.set(false);
        if (this.datasets().length) {
          this.selectedDatasetId = this.datasets()[0].id;
          this.loadSummary();
        }
      });
  }

  loadSummary(): void {
    if (!this.selectedProjectId || !this.selectedDatasetId) return;
    this.loadingSummary.set(true);
    this.errorMessage.set(null);
    this.smeService
      .plantsLogisticsSummary(this.selectedProjectId, this.selectedDatasetId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load plants/logistics summary: ' + (err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((summary) => {
        this.summary.set(summary);
        this.loadingSummary.set(false);
      });
  }

  get sortedByProduction() {
    return [...(this.summary()?.plants ?? [])].sort(
      (a, b) => (b.totalRealProduction ?? 0) - (a.totalRealProduction ?? 0),
    );
  }

  get maxProduction(): number {
    return Math.max(...this.sortedByProduction.map((p) => p.totalRealProduction ?? 0), 0.001);
  }

  get regionCounts(): { regionId: string; count: number; fraction: number }[] {
    const plants = this.summary()?.plants ?? [];
    const counts = new Map<string, number>();
    for (const p of plants) {
      const r = p.regionId ?? 'unknown';
      counts.set(r, (counts.get(r) ?? 0) + 1);
    }
    const total = plants.length || 1;
    return [...counts.entries()].map(([regionId, count]) => ({ regionId, count, fraction: count / total }));
  }

  regionDonutOption() {
    return donutOption(this.regionCounts.map((r) => ({ name: r.regionId, value: r.count })));
  }

  rankingHeight(): number {
    return Math.max(160, this.sortedByProduction.length * 28);
  }

  productionBarOption() {
    return rankedBarOption(
      this.sortedByProduction.map((p) => ({ label: p.plantId, value: p.totalRealProduction ?? 0 })),
      { highlightTop: true },
    );
  }
}
