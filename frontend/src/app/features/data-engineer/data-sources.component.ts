import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { catchError, forkJoin, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { DatasetVersionDto } from '../../core/models/models';

interface DataSource {
  name: string;
  configFile: string;
  description: string;
  status: 'connected';
}

/**
 * Real implementation of "Data Sources" (was mock-only in
 * UI design/quantum-supply-prototype/data-engineer/data-sources.html,
 * whose own fake "health %" bar used Math.random).
 *
 * HONEST SCOPE: this platform has exactly one real data source — the
 * synthetic generator's own config templates
 * (backend/.../DatasetGenerationService.ALLOWED_CONFIG_NAMES, mirrored in
 * python-runtime's own allowlist). There is no external database,
 * warehouse, ERP, or API connector integrated anywhere. Rather than
 * invent fake "Connected" source cards for integrations that do not
 * exist, this page lists only the one real source and says plainly that
 * nothing else is connected.
 *
 * Added: a real "times used" count per config, across every project this
 * user can see (real dataset versions' own stored `generatorConfig.configName`)
 * -- not a fabricated health percentage.
 */
@Component({
  selector: 'app-data-sources',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './data-sources.component.html',
})
export class DataSourcesComponent implements OnInit {
  readonly sources: DataSource[] = [
    {
      name: 'Base scenario generator',
      configFile: 'base.yaml',
      description: 'Baseline synthetic supply-chain network generation config.',
      status: 'connected',
    },
    {
      name: 'Normal operations generator',
      configFile: 'normal.yaml',
      description: 'Steady-state operating conditions, no injected shocks.',
      status: 'connected',
    },
    {
      name: 'Black swan scenario generator',
      configFile: 'black_swan.yaml',
      description: 'Injects severe, low-probability disruption events for stress testing.',
      status: 'connected',
    },
  ];

  readonly usageCounts = signal<Map<string, number>>(new Map());
  readonly loadingUsage = signal(true);

  constructor(
    private projectService: ProjectService,
    private datasetService: DatasetService,
  ) {}

  ngOnInit(): void {
    this.projectService
      .list()
      .pipe(catchError(() => of([])))
      .subscribe((projects) => {
        if (!projects.length) {
          this.loadingUsage.set(false);
          return;
        }
        forkJoin(projects.map((p) => this.datasetService.list(p.id).pipe(catchError(() => of([] as DatasetVersionDto[])))))
          .subscribe((allLists) => {
            const counts = new Map<string, number>();
            for (const list of allLists) {
              for (const d of list) {
                const name = d.generatorConfig?.['configName'] as string | undefined;
                if (name) counts.set(name, (counts.get(name) ?? 0) + 1);
              }
            }
            this.usageCounts.set(counts);
            this.loadingUsage.set(false);
          });
      });
  }

  usageCount(configFile: string): number {
    return this.usageCounts().get(configFile) ?? 0;
  }
}
