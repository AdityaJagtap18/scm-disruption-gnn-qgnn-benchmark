import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, firstValueFrom, of } from 'rxjs';
import { BenchmarkService } from '../../core/api/benchmark.service';
import { DatasetService } from '../../core/api/dataset.service';
import { ModelService } from '../../core/api/model.service';
import { ProjectService } from '../../core/api/project.service';
import { DatasetVersionDto, ModelArchitecture, ModelDto, ProjectDto } from '../../core/models/models';

interface PipelineRun {
  id: string;
  startedAt: Date;
  steps: { name: string; status: 'pending' | 'running' | 'completed' | 'failed'; detail: string }[];
}

/**
 * Real implementation of "Pipeline Builder" (was mock-only in
 * UI design/quantum-supply-prototype/data-engineer/pipeline-builder.html).
 *
 * HONEST SCOPE: there is no generic pipeline-execution engine or DSL in
 * this platform -- only two real, independently executable backend
 * operations exist: dataset generation and model training. This page is
 * a real two-step orchestrator over those two real operations (each
 * step is a real API call with real polling to completion/failure), not
 * a drag-and-drop builder over an arbitrary step library that doesn't
 * exist server-side. The generated dataset is NOT fed into the training
 * step -- that gap is a real, documented backend limitation (no adapter
 * bridges dataset-generation output to the benchmark format training
 * expects; see docs/platform-implementation/BLOCKERS_AND_DEPENDENCIES.md)
 * -- so step 2 trains on an existing benchmark, independently, and this
 * page says so rather than pretending otherwise.
 *
 * UPDATED this phase: the benchmark dropdown is now the real, dynamic
 * list from `GET /api/v1/benchmarks` (same source Architecture Studio
 * uses), which includes any dataset promoted via the new Data Scientist
 * "Dataset Selection" page -- not a hardcoded array anymore. This is the
 * one minimal Data Engineer change made during the Data Scientist phase,
 * since Dataset Selection's benchmark-promotion bridge depends on it.
 *
 * "Pipeline history" persists only for this browser session: there is no
 * backend endpoint to list past jobs (only GET /jobs/{id} by id exists),
 * so a full cross-session history is a documented, real gap, not
 * fabricated data.
 *
 * Visually enriched (mockup had a styled flow-diagram canvas): each real
 * run's steps are now drawn as connected boxes with real status colors,
 * not a plain vertical badge list -- same real step data, clearer
 * flow-diagram presentation.
 */
@Component({
  selector: 'app-pipeline-builder',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './pipeline-builder.component.html',
})
export class PipelineBuilderComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly runs = signal<PipelineRun[]>([]);
  readonly running = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly benchmarkIds = signal<string[]>([]);

  selectedProjectId = '';
  includeTrainingStep = true;
  configName: 'base.yaml' | 'normal.yaml' | 'black_swan.yaml' = 'base.yaml';
  versionLabel = 'pipeline-run-' + Date.now();
  benchmarkDatasetId = '';
  architecture: ModelArchitecture = 'graphsage';

  constructor(
    private projectService: ProjectService,
    private datasetService: DatasetService,
    private modelService: ModelService,
    private benchmarkService: BenchmarkService,
  ) {}

  ngOnInit(): void {
    this.projectService
      .list()
      .pipe(catchError(() => of([] as ProjectDto[])))
      .subscribe((projects) => {
        this.projects.set(projects);
        if (projects.length) this.selectedProjectId = projects[0].id;
      });
    this.benchmarkService
      .list()
      .pipe(catchError(() => of([] as string[])))
      .subscribe((ids) => {
        this.benchmarkIds.set(ids);
        if (ids.length && !this.benchmarkDatasetId) this.benchmarkDatasetId = ids[0];
      });
  }

  async runPipeline(): Promise<void> {
    if (!this.selectedProjectId) return;
    this.errorMessage.set(null);
    this.running.set(true);

    const run: PipelineRun = {
      id: crypto.randomUUID(),
      startedAt: new Date(),
      steps: [
        { name: 'Generate dataset (' + this.configName + ')', status: 'pending', detail: '' },
        ...(this.includeTrainingStep ? [{ name: 'Train model (' + this.architecture + ')', status: 'pending' as const, detail: '' }] : []),
      ],
    };
    this.runs.update((list) => [run, ...list]);

    try {
      run.steps[0].status = 'running';
      this.runs.set([...this.runs()]);
      const dataset = await this.generateAndWait(run);
      run.steps[0].status = dataset.status === 'ready' ? 'completed' : 'failed';
      run.steps[0].detail = `${dataset.versionLabel}: ${dataset.status} (${dataset.nodeCount ?? '?'} nodes / ${dataset.edgeCount ?? '?'} edges)`;
      this.runs.set([...this.runs()]);

      if (this.includeTrainingStep && dataset.status === 'ready') {
        run.steps[1].status = 'running';
        this.runs.set([...this.runs()]);
        const model = await this.trainAndWait(run);
        run.steps[1].status = model.status === 'completed' ? 'completed' : 'failed';
        run.steps[1].detail = `${model.status}`;
        this.runs.set([...this.runs()]);
      } else if (this.includeTrainingStep) {
        run.steps[1].status = 'failed';
        run.steps[1].detail = 'Skipped: dataset generation did not reach ready';
        this.runs.set([...this.runs()]);
      }
    } catch (err: any) {
      this.errorMessage.set('Pipeline step failed: ' + (err.message ?? 'unknown error'));
    } finally {
      this.running.set(false);
    }
  }

  private async generateAndWait(run: PipelineRun): Promise<DatasetVersionDto> {
    let current = await firstValueFrom(
      this.datasetService.generate(this.selectedProjectId, { configName: this.configName, versionLabel: this.versionLabel }),
    );
    for (let attempt = 0; attempt < 20 && (current.status === 'generating' || current.status === 'queued' || current.status === 'validating'); attempt++) {
      await new Promise((r) => setTimeout(r, 1500));
      const list = await firstValueFrom(this.datasetService.list(this.selectedProjectId));
      current = list.find((d) => d.id === current.id) ?? current;
    }
    return current;
  }

  private async trainAndWait(run: PipelineRun): Promise<ModelDto> {
    let current = await firstValueFrom(
      this.modelService.train(this.selectedProjectId, {
        benchmarkDatasetId: this.benchmarkDatasetId,
        architecture: this.architecture,
        seed: 42,
        modelLabel: 'pipeline-' + Date.now(),
        hyperparameters: { hidden_dim: 16, num_layers: 2, epochs: 3 },
      }),
    );
    for (let attempt = 0; attempt < 40 && (current.status === 'queued' || current.status === 'training' || current.status === 'evaluating'); attempt++) {
      await new Promise((r) => setTimeout(r, 2000));
      const list = await firstValueFrom(this.modelService.list(this.selectedProjectId));
      current = list.find((m) => m.id === current.id) ?? current;
    }
    return current;
  }
}
