import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ModelService } from '../../core/api/model.service';
import { ProjectService } from '../../core/api/project.service';
import { SmeService } from '../../core/api/sme.service';
import { DatasetVersionDto, ModelDto, PredictSupplierRiskDto, ProjectDto, SupplierSummaryRow } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { rankedBarOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Supplier Intelligence" (was a fake Chart.js
 * risk/criticality scatter + fake spend-concentration bar + a fake
 * per-supplier "Explain" drawer with a fabricated "predicted risk
 * probability", fake upstream/downstream narrative, fake at-risk
 * orders, and fake "suggested mitigations" copy, in
 * UI design/quantum-supply-prototype/supply-chain-sme/supplier-intelligence.html).
 *
 * UPDATE: a real, trained-model prediction IS now available (added
 * alongside this page) via `ModelService.predictRisk`, which calls a new
 * `prediction_adapter.predict_supplier_risk` in python-runtime -- the
 * project's own, already-tested `evaluate.generate_predictions`/
 * `build_risk_ranking` functions (the exact code that produces
 * `supplier_risk_ranking.csv` for the real offline evaluation report),
 * run against a completed GAT/GraphSAGE/GCN model's real checkpoint.
 * Scope, stated plainly: this is the model's real sigmoid output on this
 * dataset's own existing held-out TEST-split examples (the most recent
 * test-split prediction time) -- not live inference on brand-new,
 * as-yet-unlabeled data (that would need a label-free prediction-example
 * builder that doesn't exist yet; a real, larger follow-up). Still real,
 * still a genuine forward pass of a genuinely trained model -- never
 * fabricated. Below it, the structural/historical-rate view (unchanged)
 * remains available for every dataset, even ones with no completed model.
 */
@Component({
  selector: 'app-supplier-intelligence',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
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

  readonly models = signal<ModelDto[]>([]);
  readonly loadingModels = signal(false);
  readonly predicting = signal(false);
  readonly prediction = signal<PredictSupplierRiskDto | null>(null);
  readonly predictionError = signal<string | null>(null);

  selectedProjectId = '';
  selectedDatasetId = '';
  selectedModelId = '';

  constructor(
    private projectService: ProjectService,
    private datasetService: DatasetService,
    private smeService: SmeService,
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
          this.loadDatasets();
          this.loadModels();
        }
      });
  }

  loadModels(): void {
    if (!this.selectedProjectId) return;
    this.loadingModels.set(true);
    this.prediction.set(null);
    this.modelService
      .list(this.selectedProjectId)
      .pipe(catchError(() => of([] as ModelDto[])))
      .subscribe((models) => {
        this.models.set(models.filter((m) => m.status === 'completed'));
        this.loadingModels.set(false);
        this.selectedModelId = this.models().length ? this.models()[0].id : '';
      });
  }

  predictRisk(): void {
    if (!this.selectedProjectId || !this.selectedModelId) return;
    this.predicting.set(true);
    this.predictionError.set(null);
    this.modelService.predictRisk(this.selectedProjectId, this.selectedModelId).subscribe({
      next: (result) => {
        this.predicting.set(false);
        this.prediction.set(result);
      },
      error: (err) => {
        this.predicting.set(false);
        this.predictionError.set('Could not compute real predictions: ' + (err.error?.message ?? err.message ?? 'unknown error'));
      },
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

  topCapacityOption() {
    return rankedBarOption(
      this.topByCapacity.map((s) => ({ label: s.supplierId, value: s.capacity ?? 0 })),
      { highlightTop: true },
    );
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
