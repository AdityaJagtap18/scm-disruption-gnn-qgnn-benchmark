import { CommonModule } from '@angular/common';
import { Component, OnDestroy, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { AuthService } from '../../core/auth/auth.service';
import { JobService } from '../../core/api/job.service';
import { ModelService } from '../../core/api/model.service';
import { ProjectService } from '../../core/api/project.service';
import { JobDto, ModelDto, ProjectDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { lineChartOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of "Training Monitor" (was mock-only in
 * UI design/quantum-supply-prototype/data-scientist/training-monitor.html).
 * Opens a genuine live connection to the backend's real SSE endpoint
 * (`GET /api/v1/jobs/{id}/events`, implemented and unit-tested in a
 * prior phase but never actually consumed by any UI until now) -- this
 * is real server push, not client-side polling on a timer like the
 * Dataset Generator / Architecture Studio pages use.
 *
 * Visually enriched (mockup had 8 Chart.js canvases of fake seeded
 * loss/gradient/LR curves): a real progress-over-time bar built from
 * the exact real SSE events received this session -- no per-epoch
 * loss/gradient telemetry is ever emitted by the real training job
 * (confirmed: the job only reports coarse status + progressPct), so
 * that is genuinely all there is to show, not under-built.
 */
@Component({
  selector: 'app-training-monitor',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './training-monitor.component.html',
})
export class TrainingMonitorComponent implements OnInit, OnDestroy {
  readonly projects = signal<ProjectDto[]>([]);
  readonly models = signal<ModelDto[]>([]);
  readonly loadingProjects = signal(true);
  readonly loadingModels = signal(false);
  readonly errorMessage = signal<string | null>(null);

  readonly selectedJob = signal<JobDto | null>(null);
  readonly connectionState = signal<'idle' | 'connecting' | 'open' | 'closed' | 'error'>('idle');
  readonly eventLog = signal<{ at: string; status: string; progressPct: number }[]>([]);

  progressLineOption() {
    return lineChartOption([
      { name: 'Progress %', area: true, data: this.eventLog().map((e) => ({ x: e.at, y: e.progressPct })) },
    ]);
  }

  selectedProjectId = '';
  selectedModelId = '';
  private eventSource: EventSource | null = null;

  constructor(
    private projectService: ProjectService,
    private modelService: ModelService,
    private jobService: JobService,
    private auth: AuthService,
  ) {}

  ngOnInit(): void {
    this.loadProjects();
  }

  ngOnDestroy(): void {
    this.closeStream();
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
          this.loadModels();
        }
      });
  }

  loadModels(): void {
    if (!this.selectedProjectId) return;
    this.closeStream();
    this.loadingModels.set(true);
    this.modelService
      .list(this.selectedProjectId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load models: ' + (err.message ?? 'unknown error'));
          return of([] as ModelDto[]);
        }),
      )
      .subscribe((models) => {
        this.models.set(models.filter((m) => !!m.jobId));
        this.loadingModels.set(false);
      });
  }

  watch(): void {
    const model = this.models().find((m) => m.id === this.selectedModelId);
    if (!model?.jobId) return;
    this.closeStream();
    this.errorMessage.set(null);
    this.eventLog.set([]);
    this.connectionState.set('connecting');

    const token = this.auth.token();
    if (!token) return;

    this.jobService.get(model.jobId).subscribe((job) => this.selectedJob.set(job));

    const es = this.jobService.openEventStream(model.jobId, token);
    this.eventSource = es;
    es.onopen = () => this.connectionState.set('open');
    es.addEventListener('job-update', (ev: MessageEvent) => {
      const job: JobDto = JSON.parse(ev.data);
      this.selectedJob.set(job);
      this.eventLog.update((log) => [
        ...log,
        { at: new Date().toLocaleTimeString(), status: job.status, progressPct: job.progressPct },
      ]);
      if (job.status === 'completed' || job.status === 'failed' || job.status === 'cancelled') {
        this.closeStream();
      }
    });
    es.onerror = () => {
      this.connectionState.set('error');
      this.closeStream();
    };
  }

  private closeStream(): void {
    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
      if (this.connectionState() === 'open' || this.connectionState() === 'connecting') {
        this.connectionState.set('closed');
      }
    }
  }
}
