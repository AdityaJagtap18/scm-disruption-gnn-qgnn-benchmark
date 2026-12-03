import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { CsvPreviewDto, DatasetVersionDto, ProjectDto } from '../../core/models/models';

/**
 * ONE real, reusable component backing 4 Supply Chain SME prototype
 * pages (Supplier Intelligence, Inventory Intelligence, Plants &
 * Logistics, Procurement Intelligence) -- configured per-route via
 * `data.title`/`data.subtitle`/`data.filePaths`. Each page previews the
 * real on-disk CSV artifact(s) relevant to it, reusing the SAME
 * `DatasetArtifactService` endpoints Dataset Explorer (Data Engineer)
 * already uses -- no new backend capability, no fabricated supplier
 * "risk scores" or metrics beyond what a generated dataset actually
 * recorded. No real-time inference exists anywhere in this platform (no
 * `predict_snapshot()`-equivalent), so this is real attribute/operations
 * data only, not predictions.
 */
@Component({
  selector: 'app-operations-explorer',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './operations-explorer.component.html',
})
export class OperationsExplorerComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly preview = signal<CsvPreviewDto | null>(null);
  readonly loadingDatasets = signal(false);
  readonly loadingPreview = signal(false);
  readonly errorMessage = signal<string | null>(null);

  title = 'Operations Explorer';
  subtitle = '';
  filePaths: string[] = [];
  selectedProjectId = '';
  selectedDatasetId = '';
  selectedFilePath = '';

  constructor(
    private projectService: ProjectService,
    private datasetService: DatasetService,
    private route: ActivatedRoute,
  ) {}

  ngOnInit(): void {
    const data = this.route.snapshot.data;
    this.title = data['title'] ?? this.title;
    this.subtitle = data['subtitle'] ?? '';
    this.filePaths = data['filePaths'] ?? [];
    this.selectedFilePath = this.filePaths[0] ?? '';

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
    this.preview.set(null);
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
          this.loadPreview();
        }
      });
  }

  loadPreview(): void {
    if (!this.selectedDatasetId || !this.selectedFilePath) return;
    this.loadingPreview.set(true);
    this.errorMessage.set(null);
    this.datasetService
      .previewFile(this.selectedProjectId, this.selectedDatasetId, this.selectedFilePath, 100)
      .pipe(
        catchError((err) => {
          this.errorMessage.set(
            'Could not preview ' + this.selectedFilePath + ' — it may not exist for this dataset: ' + (err.message ?? 'unknown error'),
          );
          return of(null);
        }),
      )
      .subscribe((preview) => {
        this.preview.set(preview);
        this.loadingPreview.set(false);
      });
  }
}
