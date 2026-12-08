import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { SmeService } from '../../core/api/sme.service';
import { DatasetVersionDto, InventorySummaryDto, MaterialSummaryRow, ProjectDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { donutOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Inventory & Product Intelligence" (was fake
 * Chart.js category + demand-forecast charts in
 * UI design/quantum-supply-prototype/supply-chain-sme/inventory-intelligence.html).
 *
 * Real data from a new backend aggregation
 * (`SmeAnalyticsService.inventorySummary`, reading the chosen dataset's
 * full real `graph/nodes.csv` (material/product attributes) +
 * `operations/inventory.csv` (real recorded inventory levels) +
 * `operations/backlog.csv` (real recorded product backlog), not the
 * 500-row-capped generic preview). The mockup's demand-forecast chart
 * has no real equivalent (no forecasting model exists anywhere in this
 * platform) -- dropped, not estimated. Real material category
 * distribution is shown instead of a fake category chart.
 */
@Component({
  selector: 'app-inventory-intelligence',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './inventory-intelligence.component.html',
})
export class InventoryIntelligenceComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly summary = signal<InventorySummaryDto | null>(null);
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
      .inventorySummary(this.selectedProjectId, this.selectedDatasetId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load inventory summary: ' + (err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((summary) => {
        this.summary.set(summary);
        this.loadingSummary.set(false);
      });
  }

  isBelowSafetyStock(m: MaterialSummaryRow): boolean {
    return m.meanRealInventoryLevel != null && m.safetyStock != null && m.meanRealInventoryLevel < m.safetyStock;
  }

  get materialsBelowSafetyStock(): number {
    return (this.summary()?.materials ?? []).filter((m) => this.isBelowSafetyStock(m)).length;
  }

  get categoryDistribution(): { category: string; count: number; fraction: number }[] {
    const materials = this.summary()?.materials ?? [];
    const counts = new Map<string, number>();
    for (const m of materials) {
      const cat = m.materialCategory ?? 'uncategorized';
      counts.set(cat, (counts.get(cat) ?? 0) + 1);
    }
    const total = materials.length || 1;
    return [...counts.entries()].map(([category, count]) => ({ category, count, fraction: count / total }));
  }

  categoryDonutOption() {
    return donutOption(this.categoryDistribution.map((c) => ({ name: c.category, value: c.count })));
  }

  get sortedMaterials(): MaterialSummaryRow[] {
    return [...(this.summary()?.materials ?? [])].sort(
      (a, b) => (a.meanRealInventoryLevel ?? Infinity) - (b.meanRealInventoryLevel ?? Infinity),
    );
  }

  get sortedProducts() {
    return [...(this.summary()?.products ?? [])].sort((a, b) => (b.meanRealBacklog ?? 0) - (a.meanRealBacklog ?? 0));
  }
}
