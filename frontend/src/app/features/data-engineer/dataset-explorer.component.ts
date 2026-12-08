import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { ArtifactFileDto, CsvPreviewDto, DatasetVersionDto, ProjectDto } from '../../core/models/models';

/**
 * Real implementation of "Dataset Explorer" (was mock-only in
 * UI design/quantum-supply-prototype/data-engineer/dataset-explorer.html).
 * Lists the real files a ready dataset version actually wrote to disk
 * (via the new DatasetArtifactService backend endpoints) and previews
 * real CSV rows/columns -- "schema inspection" here means the real CSV
 * header, since there is no separate schema registry in this platform.
 * Search/filter is applied client-side over the already-fetched preview
 * rows (the backend only exposes a row-count limit, not a query
 * language, so this is as far as real filtering can go without a new
 * backend capability).
 *
 * Visually enriched (mockup had 29 Chart.js refs/8 canvases over
 * fixture data): a real per-column summary (numeric min/max/mean or
 * distinct-value count), computed client-side from the exact preview
 * rows already fetched -- not a new backend call, not fabricated.
 */
@Component({
  selector: 'app-dataset-explorer',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './dataset-explorer.component.html',
})
export class DatasetExplorerComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly files = signal<ArtifactFileDto[]>([]);
  readonly preview = signal<CsvPreviewDto | null>(null);
  readonly loadingDatasets = signal(false);
  readonly loadingFiles = signal(false);
  readonly loadingPreview = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';
  selectedDatasetId = '';
  selectedFilePath = '';
  searchTerm = '';
  pageIndex = 0;
  readonly pageSize = 10;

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
    this.files.set([]);
    this.preview.set(null);
    this.selectedDatasetId = '';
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
          this.loadFiles();
        }
      });
  }

  loadFiles(): void {
    if (!this.selectedDatasetId) return;
    this.preview.set(null);
    this.selectedFilePath = '';
    this.loadingFiles.set(true);
    this.errorMessage.set(null);
    this.datasetService
      .listFiles(this.selectedProjectId, this.selectedDatasetId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load dataset files: ' + (err.message ?? 'unknown error'));
          return of([] as ArtifactFileDto[]);
        }),
      )
      .subscribe((files) => {
        this.files.set(files.filter((f) => f.relativePath.endsWith('.csv')));
        this.loadingFiles.set(false);
      });
  }

  openFile(path: string): void {
    this.selectedFilePath = path;
    this.pageIndex = 0;
    this.searchTerm = '';
    this.loadingPreview.set(true);
    this.errorMessage.set(null);
    this.datasetService
      .previewFile(this.selectedProjectId, this.selectedDatasetId, path, 200)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not preview file: ' + (err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((preview) => {
        this.preview.set(preview);
        this.loadingPreview.set(false);
      });
  }

  /** Real per-column summary over the already-fetched preview rows
   * (numeric columns: min/max/mean; non-numeric: distinct value count)
   * -- note this reflects only the fetched preview rows (up to 200), not
   * necessarily the whole real file, which the preview's own
   * `totalDataRows`/`truncated` fields already disclose. */
  get columnSummaries(): { name: string; isNumeric: boolean; min?: number; max?: number; mean?: number; distinctCount?: number }[] {
    const preview = this.preview();
    if (!preview) return [];
    return preview.columns.map((name, colIdx) => {
      const values = preview.rows.map((row) => row[colIdx]).filter((v) => v !== undefined && v !== '');
      const numeric = values.map((v) => parseFloat(v));
      const allNumeric = values.length > 0 && numeric.every((v) => !Number.isNaN(v));
      if (allNumeric) {
        return {
          name,
          isNumeric: true,
          min: Math.min(...numeric),
          max: Math.max(...numeric),
          mean: numeric.reduce((a, b) => a + b, 0) / numeric.length,
        };
      }
      return { name, isNumeric: false, distinctCount: new Set(values).size };
    });
  }

  get filteredRows(): string[][] {
    const rows = this.preview()?.rows ?? [];
    if (!this.searchTerm.trim()) return rows;
    const term = this.searchTerm.trim().toLowerCase();
    return rows.filter((row) => row.some((cell) => cell.toLowerCase().includes(term)));
  }

  get pagedRows(): string[][] {
    const start = this.pageIndex * this.pageSize;
    return this.filteredRows.slice(start, start + this.pageSize);
  }

  get pageCount(): number {
    return Math.max(1, Math.ceil(this.filteredRows.length / this.pageSize));
  }

  get pageEnd(): number {
    return Math.min((this.pageIndex + 1) * this.pageSize, this.filteredRows.length);
  }

  nextPage(): void {
    if (this.pageIndex < this.pageCount - 1) this.pageIndex++;
  }

  prevPage(): void {
    if (this.pageIndex > 0) this.pageIndex--;
  }
}
