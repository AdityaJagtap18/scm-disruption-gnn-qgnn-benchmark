import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { SmeService } from '../../core/api/sme.service';
import { DatasetVersionDto, ProcurementSummaryDto, ProjectDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { rankedBarOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Procurement & Orders" (was a fake Chart.js
 * order-status chart in
 * UI design/quantum-supply-prototype/supply-chain-sme/procurement-intelligence.html).
 *
 * Real data from a new backend aggregation
 * (`SmeAnalyticsService.procurementSummary`, reading the chosen
 * dataset's full real `operations/procurement.csv` -- real ordered vs.
 * fulfilled quantities per order, not the 500-row-capped generic
 * preview, since this file has ~11,700 real rows). Fulfillment rate per
 * supplier is a real ratio of real recorded quantities, not an
 * estimate.
 */
@Component({
  selector: 'app-procurement-intelligence',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './procurement-intelligence.component.html',
})
export class ProcurementIntelligenceComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly summary = signal<ProcurementSummaryDto | null>(null);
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
      .procurementSummary(this.selectedProjectId, this.selectedDatasetId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load procurement summary: ' + (err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((summary) => {
        this.summary.set(summary);
        this.loadingSummary.set(false);
      });
  }

  get worstFulfillment() {
    return [...(this.summary()?.bySupplier ?? [])]
      .filter((r) => r.fulfillmentRate !== null)
      .sort((a, b) => (a.fulfillmentRate ?? 1) - (b.fulfillmentRate ?? 1))
      .slice(0, 15);
  }

  worstFulfillmentOption() {
    return rankedBarOption(
      this.worstFulfillment.map((r) => ({ label: r.supplierId, value: (r.fulfillmentRate ?? 0) * 100 })),
      { valueSuffix: '%' },
    );
  }
}
