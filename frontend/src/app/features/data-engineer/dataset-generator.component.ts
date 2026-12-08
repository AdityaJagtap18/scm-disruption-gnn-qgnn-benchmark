import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { AuthService } from '../../core/auth/auth.service';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { DEV_PERSONAS } from '../../core/dev-personas';
import { DatasetVersionDto, ProjectDto, ProjectMemberDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { donutOption, rankedBarOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of the "Synthetic Generator" page (was mock-only in
 * UI design/quantum-supply-prototype/data-engineer/synthetic-generator.html).
 * Wired to the backend's already-working dataset-generation flow
 * (DatasetController -> DatasetGenerationService -> python-runtime ->
 * Celery -> scm_dataset.generator). No mock data on this page's
 * operational paths; on API failure the error is shown, never silently
 * swallowed into a fake success.
 *
 * Visually enriched (mockup had 24 Chart.js refs / 7 canvases over
 * fixture data -- none of that is real here): a real config-type
 * distribution (base/normal/black_swan.yaml, from each real dataset's
 * own stored `generatorConfig.configName`) and a real node-count
 * comparison across this project's own dataset versions.
 */
@Component({
  selector: 'app-dataset-generator',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './dataset-generator.component.html',
})
export class DatasetGeneratorComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly members = signal<ProjectMemberDto[]>([]);
  readonly loadingProjects = signal(true);
  readonly loadingDatasets = signal(false);
  readonly loadingMembers = signal(false);
  readonly submitting = signal(false);
  readonly addingMember = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';
  newProjectName = '';
  configName: 'base.yaml' | 'normal.yaml' | 'black_swan.yaml' = 'base.yaml';
  seed: number | null = null;
  versionLabel = '';
  memberEmail = '';
  memberRole: 'editor' | 'viewer' = 'editor';

  get selectedProject(): ProjectDto | undefined {
    return this.projects().find((p) => p.id === this.selectedProjectId);
  }

  get canWrite(): boolean {
    return this.selectedProject?.myRole !== 'viewer';
  }

  /** Dev personas not already the owner or a member — who's actually left to invite. */
  get availablePersonas() {
    const taken = new Set(this.members().map((m) => m.email));
    const myEmail = this.auth.currentUser()?.email;
    if (myEmail) taken.add(myEmail);
    return DEV_PERSONAS.filter((p) => !taken.has(p.email));
  }

  constructor(
    private projectService: ProjectService,
    private datasetService: DatasetService,
    private auth: AuthService,
  ) {}

  ngOnInit(): void {
    this.loadProjects();
  }

  loadProjects(): void {
    this.loadingProjects.set(true);
    this.projectService
      .list()
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load projects: ' + (err.message ?? 'unknown error'));
          return of([] as ProjectDto[]);
        }),
      )
      .subscribe((projects) => {
        this.projects.set(projects);
        this.loadingProjects.set(false);
        if (projects.length && !this.selectedProjectId) {
          this.selectedProjectId = projects[0].id;
          this.onProjectChange();
        }
      });
  }

  createProject(): void {
    if (!this.newProjectName.trim()) return;
    this.projectService.create(this.newProjectName.trim()).subscribe({
      next: (project) => {
        this.newProjectName = '';
        this.projects.update((ps) => [...ps, project]);
        this.selectedProjectId = project.id;
        this.onProjectChange();
      },
      error: (err) => this.errorMessage.set('Could not create project: ' + (err.message ?? 'unknown error')),
    });
  }

  onProjectChange(): void {
    this.loadDatasets();
    this.loadMembers();
  }

  loadMembers(): void {
    if (!this.selectedProjectId) return;
    this.loadingMembers.set(true);
    this.projectService
      .listMembers(this.selectedProjectId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load project members: ' + (err.message ?? 'unknown error'));
          return of([] as ProjectMemberDto[]);
        }),
      )
      .subscribe((members) => {
        this.members.set(members);
        this.loadingMembers.set(false);
        this.syncMemberEmailDefault();
      });
  }

  private syncMemberEmailDefault(): void {
    this.memberEmail = this.availablePersonas[0]?.email ?? '';
  }

  addMember(): void {
    if (!this.selectedProjectId || !this.memberEmail.trim()) return;
    this.errorMessage.set(null);
    this.addingMember.set(true);
    this.projectService.addMember(this.selectedProjectId, this.memberEmail.trim(), this.memberRole).subscribe({
      next: (member) => {
        this.addingMember.set(false);
        this.members.update((ms) => [...ms, member]);
        this.syncMemberEmailDefault();
      },
      error: (err) => {
        this.addingMember.set(false);
        this.errorMessage.set('Could not add member: ' + (err.error?.message ?? err.message ?? 'unknown error'));
      },
    });
  }

  removeMember(userId: string): void {
    if (!this.selectedProjectId) return;
    this.projectService.removeMember(this.selectedProjectId, userId).subscribe({
      next: () => {
        this.members.update((ms) => ms.filter((m) => m.userId !== userId));
        this.syncMemberEmailDefault();
      },
      error: (err) =>
        this.errorMessage.set('Could not remove member: ' + (err.error?.message ?? err.message ?? 'unknown error')),
    });
  }

  loadDatasets(): void {
    if (!this.selectedProjectId) return;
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
      });
  }

  get configDistribution(): { configName: string; count: number; fraction: number }[] {
    const datasets = this.datasets();
    const counts = new Map<string, number>();
    for (const d of datasets) {
      const name = (d.generatorConfig?.['configName'] as string) ?? 'unknown';
      counts.set(name, (counts.get(name) ?? 0) + 1);
    }
    const total = datasets.length || 1;
    return [...counts.entries()].map(([configName, count]) => ({ configName, count, fraction: count / total }));
  }

  get datasetsByNodeCount(): DatasetVersionDto[] {
    return [...this.datasets()].filter((d) => d.nodeCount != null).sort((a, b) => (b.nodeCount ?? 0) - (a.nodeCount ?? 0));
  }

  get maxNodeCount(): number {
    return Math.max(...this.datasetsByNodeCount.map((d) => d.nodeCount ?? 0), 1);
  }

  configDonutOption() {
    return donutOption(this.configDistribution.map((c) => ({ name: c.configName, value: c.count })));
  }

  nodeCountBarOption() {
    return rankedBarOption(this.datasetsByNodeCount.map((d) => ({ label: d.versionLabel, value: d.nodeCount ?? 0 })), { highlightTop: true });
  }

  generate(): void {
    if (!this.selectedProjectId || !this.versionLabel.trim() || !this.canWrite) return;
    this.errorMessage.set(null);
    this.submitting.set(true);
    this.datasetService
      .generate(this.selectedProjectId, {
        configName: this.configName,
        seed: this.seed ?? undefined,
        versionLabel: this.versionLabel.trim(),
      })
      .subscribe({
        next: (dv) => {
          this.submitting.set(false);
          this.versionLabel = '';
          this.datasets.update((ds) => [dv, ...ds]);
          // The job runs async on the backend; poll the list a few times
          // to reflect real status transitions (queued -> generating -> ready),
          // rather than freezing the UI on the initial "generating" snapshot.
          this.pollUntilSettled(dv.id);
        },
        error: (err) => {
          this.submitting.set(false);
          this.errorMessage.set(
            'Dataset generation request failed: ' + (err.error?.message ?? err.message ?? 'unknown error'),
          );
        },
      });
  }

  private pollUntilSettled(datasetId: string, attemptsLeft = 10): void {
    if (attemptsLeft <= 0) return;
    setTimeout(() => {
      this.datasetService.list(this.selectedProjectId).subscribe((datasets) => {
        this.datasets.set(datasets);
        const current = datasets.find((d) => d.id === datasetId);
        if (current && current.status !== 'ready' && current.status !== 'failed') {
          this.pollUntilSettled(datasetId, attemptsLeft - 1);
        }
      });
    }, 1500);
  }
}
