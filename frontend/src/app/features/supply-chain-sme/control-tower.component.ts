import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { SmeService } from '../../core/api/sme.service';
import { DatasetVersionDto, ProjectDto, RegionalRiskRow } from '../../core/models/models';

/**
 * Real implementation of "Control Tower" (was mock-only in
 * UI design/quantum-supply-prototype/supply-chain-sme/index.html, whose
 * 3 Chart.js canvases -- inventory, on-time-delivery, a risk donut --
 * were all hand-authored fixture data, not computed from any real
 * file). Real regional risk from `data/processed/region_risk_calibration.csv`
 * (real World Governance Indicators + INFORM Risk Index, calibrated --
 * the exact file the dataset generator itself loads) + real dataset
 * stats from the active project. No supplier-level or shipment-level
 * real-time risk prediction exists anywhere in this platform.
 *
 * The mockup's inventory/OTD charts have no real equivalent reachable
 * from this page (that's real operations data, shown for real on the
 * dedicated Inventory Intelligence / Plants & Logistics pages instead,
 * not duplicated here as a fixture). Added: a real risk-by-country bar
 * (the same top-10 rows already in the table, as a visual) and a real
 * dataset-status breakdown (ready/generating/failed counts across the
 * active project's own datasets) in place of the fake risk donut.
 */
@Component({
  selector: 'app-control-tower',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './control-tower.component.html',
})
export class ControlTowerComponent implements OnInit {
  readonly regions = signal<RegionalRiskRow[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly loading = signal(true);
  readonly errorMessage = signal<string | null>(null);

  constructor(
    private smeService: SmeService,
    private projectService: ProjectService,
    private datasetService: DatasetService,
  ) {}

  ngOnInit(): void {
    this.smeService
      .regionalRisk()
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load regional risk data: ' + (err.message ?? 'unknown error'));
          return of([] as RegionalRiskRow[]);
        }),
      )
      .subscribe((regions) => {
        this.regions.set(regions);
        this.loading.set(false);
      });

    this.projectService
      .list()
      .pipe(catchError(() => of([] as ProjectDto[])))
      .subscribe((projects) => {
        if (projects.length) {
          this.datasetService
            .list(projects[0].id)
            .pipe(catchError(() => of([] as DatasetVersionDto[])))
            .subscribe((datasets) => this.datasets.set(datasets));
        }
      });
  }

  get topRiskRegions(): RegionalRiskRow[] {
    return [...this.regions()]
      .sort((a, b) => this.avgRisk(b) - this.avgRisk(a))
      .slice(0, 10);
  }

  avgRisk(r: RegionalRiskRow): number {
    return (r.geopolitical_risk + r.trade_risk + r.natural_disaster_risk + r.infrastructure_risk) / 4;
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
}
