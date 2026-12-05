import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { SmeService } from '../../core/api/sme.service';
import { DatasetVersionDto, ProjectDto, RegionSummaryRow } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { donutOption, rankedBarOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Control Tower" (was mock-only in
 * UI design/quantum-supply-prototype/supply-chain-sme/index.html, whose
 * 3 Chart.js canvases -- inventory, on-time-delivery, a risk donut --
 * were all hand-authored fixture data, not computed from any real
 * file).
 *
 * CORRECTED SCOPE (user-reported): this page previously showed
 * `data/processed/region_risk_calibration.csv` -- genuinely real World
 * Governance Indicators + INFORM Risk Index numbers, for genuinely real
 * countries (Somalia, Afghanistan, ...) -- but that file is NOT
 * connected to any dataset this platform has ever generated.
 * `use_real_region_calibration` defaults to `False`
 * (`generator/config.py`), and no dataset in this project enabled it:
 * every real dataset's own region nodes use synthetic labels like
 * "stable_0"/"volatile_12", with their OWN independently-generated real
 * risk scores -- nothing to do with Somalia or Afghanistan. Showing the
 * calibration file's countries as "this project's regional risk" was
 * real data, wrongly presented as relevant to data it never touched.
 *
 * Fixed: this page now shows each selected dataset's OWN real region
 * risk, read directly from that dataset's real `graph/nodes.csv` region
 * rows (`SmeAnalyticsService.regionSummary`) -- genuinely connected to
 * the supply chain being explored, not an unrelated external table.
 * `usesRealWorldCalibration` is reported plainly per dataset, since a
 * dataset that DID enable real calibration would genuinely have real
 * country names here.
 */
@Component({
  selector: 'app-control-tower',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './control-tower.component.html',
})
export class ControlTowerComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly regions = signal<RegionSummaryRow[]>([]);
  readonly usesRealWorldCalibration = signal(false);
  readonly loadingDatasets = signal(false);
  readonly loadingRegions = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';
  selectedDatasetId = '';

  constructor(
    private smeService: SmeService,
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
    this.regions.set([]);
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
        this.datasets.set(datasets);
        this.loadingDatasets.set(false);
        const ready = datasets.filter((d) => d.status === 'ready');
        if (ready.length) {
          this.selectedDatasetId = ready[0].id;
          this.loadRegions();
        }
      });
  }

  loadRegions(): void {
    if (!this.selectedProjectId || !this.selectedDatasetId) return;
    this.loadingRegions.set(true);
    this.errorMessage.set(null);
    this.smeService
      .regionSummary(this.selectedProjectId, this.selectedDatasetId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load region summary: ' + (err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((summary) => {
        this.regions.set(summary?.regions ?? []);
        this.usesRealWorldCalibration.set(summary?.usesRealWorldCalibration ?? false);
        this.loadingRegions.set(false);
      });
  }

  get readyDatasets(): DatasetVersionDto[] {
    return this.datasets().filter((d) => d.status === 'ready');
  }

  get topRiskRegions(): RegionSummaryRow[] {
    return [...this.regions()]
      .sort((a, b) => this.avgRisk(b) - this.avgRisk(a))
      .slice(0, 10);
  }

  avgRisk(r: RegionSummaryRow): number {
    const values = [r.geopoliticalRisk, r.tradeRisk, r.naturalDisasterRisk, r.infrastructureRisk].filter(
      (v): v is number => v != null,
    );
    return values.length ? values.reduce((a, b) => a + b, 0) / values.length : 0;
  }

  get readyDatasetCount(): number {
    return this.datasets().filter((d) => d.status === 'ready').length;
  }

  get maxTopRisk(): number {
    return Math.max(...this.topRiskRegions.map((r) => this.avgRisk(r)), 0.001);
  }

  /** Real counts of the active project's own datasets by real status --
   * replaces the mockup's fake risk donut (which had no real per-status
   * breakdown behind it at all). */
  get datasetStatusBreakdown(): { status: string; count: number; fraction: number }[] {
    const datasets = this.datasets();
    const counts = new Map<string, number>();
    for (const d of datasets) counts.set(d.status, (counts.get(d.status) ?? 0) + 1);
    const total = datasets.length || 1;
    return [...counts.entries()].map(([status, count]) => ({ status, count, fraction: count / total }));
  }

  topRiskOption() {
    return rankedBarOption(
      this.topRiskRegions.map((r) => ({ label: r.countryOrRegion ?? r.regionId, value: this.avgRisk(r) })),
      { highlightTop: true },
    );
  }

  statusDonutOption() {
    return donutOption(this.datasetStatusBreakdown.map((s) => ({ name: s.status, value: s.count })));
  }
}
