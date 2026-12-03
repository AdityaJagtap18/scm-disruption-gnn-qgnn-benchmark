import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { SmeService } from '../../core/api/sme.service';
import { DatasetVersionDto, ProjectDto, RegionalRiskRow } from '../../core/models/models';

/**
 * Real implementation of "Control Tower" (was mock-only in
 * UI design/quantum-supply-prototype/supply-chain-sme/index.html).
 * Real regional risk from `data/processed/region_risk_calibration.csv`
 * (real World Governance Indicators + INFORM Risk Index, calibrated --
 * the exact file the dataset generator itself loads) + real dataset
 * stats from the active project. No supplier-level or shipment-level
 * real-time risk prediction exists anywhere in this platform.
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
}
