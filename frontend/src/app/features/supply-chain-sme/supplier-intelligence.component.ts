import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { SmeService } from '../../core/api/sme.service';
import { DatasetVersionDto, ProjectDto, SupplierSummaryRow } from '../../core/models/models';

/**
 * Real implementation of "Supplier Intelligence" (was a fake Chart.js
 * risk/criticality scatter + fake spend-concentration bar + a fake
 * per-supplier "Explain" drawer with a fabricated "predicted risk
 * probability", fake upstream/downstream narrative, fake at-risk
 * orders, and fake "suggested mitigations" copy, in
 * UI design/quantum-supply-prototype/supply-chain-sme/supplier-intelligence.html).
 *
 * HONEST SCOPE: there is no supplier-level risk-prediction model or
 * inference service anywhere in this platform (confirmed on Control
 * Tower) -- "predicted risk probability" has no real equivalent, so it
 * is NOT shown. What IS real and shown instead, from a new backend
 * aggregation (`SmeAnalyticsService.supplierSummary`, reading the full
 * real `graph/nodes.csv` + `labels/supplier_labels.csv` for the chosen
 * dataset, not the 500-row-capped generic preview): each supplier's
 * real structural attributes (tier, industry, capacity, reliability,
 * financial health, lead time, quality score, criticality, exposure
 * scores) and a real historical disruption rate + mean recorded risk
 * score computed directly from that dataset's own real per-timestep
 * labels -- a measured historical rate, never a forecast. The fake
 * "Explain" drawer's upstream/downstream narrative and suggested
 * mitigations are dropped entirely (no such modeling exists); replaced
 * with a plain real-attribute inspector panel.
 */
@Component({
  selector: 'app-supplier-intelligence',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './supplier-intelligence.component.html',
})
export class SupplierIntelligenceComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly suppliers = signal<SupplierSummaryRow[]>([]);
  readonly labelsAvailable = signal(true);
  readonly loadingDatasets = signal(false);
  readonly loadingSummary = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly selectedSupplier = signal<SupplierSummaryRow | null>(null);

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
    this.suppliers.set([]);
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
    this.selectedSupplier.set(null);
    this.smeService
      .supplierSummary(this.selectedProjectId, this.selectedDatasetId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load supplier summary: ' + (err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((summary) => {
        this.suppliers.set(summary?.suppliers ?? []);
        this.labelsAvailable.set(summary?.labelsAvailable ?? false);
        this.loadingSummary.set(false);
      });
  }

  get sortedByDisruptionRate(): SupplierSummaryRow[] {
    return [...this.suppliers()].sort((a, b) => (b.realDisruptionRate ?? -1) - (a.realDisruptionRate ?? -1));
  }

  get topByCapacity(): SupplierSummaryRow[] {
    return [...this.suppliers()]
      .filter((s) => s.capacity != null)
      .sort((a, b) => (b.capacity ?? 0) - (a.capacity ?? 0))
      .slice(0, 10);
  }

  get maxCapacity(): number {
    return Math.max(...this.topByCapacity.map((s) => s.capacity ?? 0), 0.001);
  }

  get meanDisruptionRate(): number | null {
    const rates = this.suppliers().map((s) => s.realDisruptionRate).filter((r): r is number => r != null);
    return rates.length ? rates.reduce((a, b) => a + b, 0) / rates.length : null;
  }

  get suppliersWithAnyDisruption(): number {
    return this.suppliers().filter((s) => (s.realDisruptionRate ?? 0) > 0).length;
  }

  select(s: SupplierSummaryRow): void {
    this.selectedSupplier.set(s);
  }
}
