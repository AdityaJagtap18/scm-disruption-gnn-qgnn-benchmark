import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { DatasetVersionDto, ProjectDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { rankedBarOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Scenario Simulation" (was mock-only in
 * UI design/quantum-supply-prototype/supply-chain-sme/scenario-simulation.html).
 *
 * HONEST SCOPE: there is no "what-if" simulation engine that perturbs an
 * EXISTING network snapshot -- that capability doesn't exist anywhere in
 * this platform. What genuinely exists is the real synthetic generator's
 * 3 real scenario configs (`base.yaml`/`normal.yaml`/`black_swan.yaml`),
 * which this page submits via the same real `DatasetService.generate()`
 * call the Data Engineer workspace uses. A "scenario" here means a real,
 * newly generated dataset under a chosen real config -- not a live
 * impact simulation over current state. Stated plainly, not disguised.
 */
@Component({
  selector: 'app-scenario-simulation',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './scenario-simulation.component.html',
})
export class ScenarioSimulationComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly runs = signal<DatasetVersionDto[]>([]);
  readonly submitting = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';
  configName: 'base.yaml' | 'normal.yaml' | 'black_swan.yaml' = 'black_swan.yaml';
  versionLabel = 'sme-scenario-' + Date.now();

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
        if (projects.length) this.selectedProjectId = projects[0].id;
      });
  }

  runScenario(): void {
    if (!this.selectedProjectId) return;
    this.errorMessage.set(null);
    this.submitting.set(true);
    this.datasetService
      .generate(this.selectedProjectId, { configName: this.configName, versionLabel: this.versionLabel })
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Scenario run failed: ' + (err.error?.message ?? err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((run) => {
        this.submitting.set(false);
        if (run) {
          this.runs.update((r) => [run, ...r]);
          this.pollUntilSettled(run.id);
        }
      });
  }

  /** Real node counts for scenario runs that have settled ('ready'),
   * compared as a bar -- a real structural-size comparison across real
   * generated scenario datasets, not a fake "impact" chart (no impact
   * model exists). */
  get readyRuns(): DatasetVersionDto[] {
    return this.runs().filter((r) => r.status === 'ready' && r.nodeCount != null);
  }

  readyRunsHeight(): number {
    return Math.max(160, this.readyRuns.length * 32);
  }

  readyRunsBarOption() {
    return rankedBarOption(
      this.readyRuns.map((r) => ({ label: r.versionLabel, value: r.nodeCount ?? 0 })),
      { highlightTop: true },
    );
  }

  get maxReadyNodeCount(): number {
    return Math.max(...this.readyRuns.map((r) => r.nodeCount ?? 0), 1);
  }

  private pollUntilSettled(datasetId: string, attemptsLeft = 15): void {
    if (attemptsLeft <= 0) return;
    setTimeout(() => {
      this.datasetService.list(this.selectedProjectId).subscribe((datasets) => {
        this.runs.set([...datasets].sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()).slice(0, 10));
        const current = datasets.find((d) => d.id === datasetId);
        if (current && (current.status === 'generating' || current.status === 'queued' || current.status === 'validating')) {
          this.pollUntilSettled(datasetId, attemptsLeft - 1);
        }
      });
    }, 1500);
  }
}
