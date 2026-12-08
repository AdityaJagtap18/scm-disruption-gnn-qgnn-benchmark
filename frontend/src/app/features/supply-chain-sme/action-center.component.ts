import { CommonModule } from '@angular/common';
import { Component, OnInit, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { DatasetVersionDto, ProjectDto } from '../../core/models/models';

interface Alert {
  datasetId: string;
  versionLabel: string;
  severity: 'high' | 'medium';
  message: string;
  createdAt: string;
}

/**
 * Real implementation of "Action Center" (was mock-only in
 * UI design/quantum-supply-prototype/supply-chain-sme/action-center.html).
 * Real alerts derived from actual validation-check failures already
 * recorded in each dataset version's real `validationReport` -- no new
 * backend endpoint, no fabricated alert feed. "Acknowledge"/"Resolve"
 * persistence is NOT implemented (no backend field exists to store
 * alert status) -- read-only, stated plainly rather than faking a
 * stateful workflow.
 */
@Component({
  selector: 'app-action-center',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './action-center.component.html',
})
export class ActionCenterComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly loading = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';

  readonly alerts = computed<Alert[]>(() => {
    const out: Alert[] = [];
    for (const d of this.datasets()) {
      const report = d.validationReport as any;
      if (!report) continue;
      if (d.status === 'failed') {
        out.push({ datasetId: d.id, versionLabel: d.versionLabel, severity: 'high', message: 'Dataset generation failed', createdAt: d.createdAt });
      }
      if (report.severity_monotonicity && !report.severity_monotonicity.severity_5_exceeds_severity_1) {
        out.push({ datasetId: d.id, versionLabel: d.versionLabel, severity: 'medium', message: 'Severity monotonicity check failed', createdAt: d.createdAt });
      }
      if ((report.geographic_isolation?.violations ?? []).length > 0) {
        out.push({ datasetId: d.id, versionLabel: d.versionLabel, severity: 'medium', message: `${report.geographic_isolation.violations.length} geographic isolation violation(s)`, createdAt: d.createdAt });
      }
      if ((report.single_source_concentration?.violations ?? []).length > 0) {
        out.push({ datasetId: d.id, versionLabel: d.versionLabel, severity: 'medium', message: `${report.single_source_concentration.violations.length} single-source concentration violation(s)`, createdAt: d.createdAt });
      }
    }
    return out.sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime());
  });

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
          this.errorMessage.set('Could not load alerts: ' + (err.message ?? 'unknown error'));
          return of([] as DatasetVersionDto[]);
        }),
      )
      .subscribe((datasets) => {
        this.datasets.set(datasets);
        this.loading.set(false);
      });
  }
}
