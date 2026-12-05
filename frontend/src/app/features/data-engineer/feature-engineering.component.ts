import { CommonModule } from '@angular/common';
import { Component, OnInit, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { ArtifactFileDto, CsvPreviewDto, DatasetVersionDto, ProjectDto } from '../../core/models/models';
import { NgxEchartsDirective } from 'ngx-echarts';
import { histogramOption } from '../../shared/viz/chart-builders';

interface ColumnStats {
  name: string;
  inferredType: 'numeric' | 'categorical';
  distinctCount: number;
  min?: number;
  max?: number;
  mean?: number;
}

/**
 * Real implementation of "Feature Engineering" (was mock-only in
 * UI design/quantum-supply-prototype/data-engineer/feature-engineering.html).
 * "Features" here are the real columns of a dataset version's real
 * operations/labels CSV artifacts; stats (min/max/mean/distinct count)
 * are computed client-side from the real preview rows returned by
 * DatasetArtifactService -- not invented.
 *
 * SCOPE LIMIT, documented rather than faked: there is no feature-store
 * or transformation-execution backend anywhere in this platform. Feature
 * *selection* here persists only in this browser's memory for the
 * current session (not server-side, not shared across devices) and
 * "transformation configuration" is NOT implemented, since applying a
 * transformation would require a real execution engine that does not
 * exist. This is surfaced explicitly below, not silently dropped.
 *
 * Visually enriched (mockup had 19 Chart.js refs/8 canvases over
 * fixture data): a real 10-bucket histogram for any selected numeric
 * column, computed client-side from the exact real preview values
 * already fetched -- not a new backend call, not fabricated.
 */
@Component({
  selector: 'app-feature-engineering',
  standalone: true,
  imports: [CommonModule, FormsModule, NgxEchartsDirective],
  templateUrl: './feature-engineering.component.html',
})
export class FeatureEngineeringComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly files = signal<ArtifactFileDto[]>([]);
  readonly preview = signal<CsvPreviewDto | null>(null);
  readonly selectedFeatures = signal<Set<string>>(new Set());
  readonly loading = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly histogramColumn = signal<string>('');

  selectedProjectId = '';
  selectedDatasetId = '';
  selectedFilePath = '';

  readonly columnStats = computed<ColumnStats[]>(() => {
    const preview = this.preview();
    if (!preview) return [];
    return preview.columns.map((name, idx) => {
      const values = preview.rows.map((r) => r[idx]).filter((v) => v !== undefined && v !== '');
      const numeric = values.map(Number).filter((n) => !Number.isNaN(n));
      const distinct = new Set(values).size;
      if (numeric.length === values.length && values.length > 0) {
        const min = Math.min(...numeric);
        const max = Math.max(...numeric);
        const mean = numeric.reduce((a, b) => a + b, 0) / numeric.length;
        return { name, inferredType: 'numeric', distinctCount: distinct, min, max, mean };
      }
      return { name, inferredType: 'categorical', distinctCount: distinct };
    });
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
    this.files.set([]);
    this.preview.set(null);
    this.selectedDatasetId = '';
    this.datasetService
      .list(this.selectedProjectId)
      .pipe(catchError(() => of([] as DatasetVersionDto[])))
      .subscribe((datasets) => {
        this.datasets.set(datasets.filter((d) => d.status === 'ready'));
        if (this.datasets().length) {
          this.selectedDatasetId = this.datasets()[0].id;
          this.loadFiles();
        }
      });
  }

  loadFiles(): void {
    if (!this.selectedDatasetId) return;
    this.preview.set(null);
    this.datasetService
      .listFiles(this.selectedProjectId, this.selectedDatasetId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load files: ' + (err.message ?? 'unknown error'));
          return of([] as ArtifactFileDto[]);
        }),
      )
      .subscribe((files) => {
        this.files.set(files.filter((f) => f.category === 'operations' || f.category === 'labels'));
        if (this.files().length) this.openFile(this.files()[0].relativePath);
      });
  }

  openFile(path: string): void {
    this.selectedFilePath = path;
    this.loading.set(true);
    this.errorMessage.set(null);
    this.datasetService
      .previewFile(this.selectedProjectId, this.selectedDatasetId, path, 100)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not preview file: ' + (err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((preview) => {
        this.preview.set(preview);
        this.loading.set(false);
        const firstNumeric = this.columnStats().find((c) => c.inferredType === 'numeric');
        this.histogramColumn.set(firstNumeric?.name ?? '');
      });
  }

  get numericColumns(): string[] {
    return this.columnStats().filter((c) => c.inferredType === 'numeric').map((c) => c.name);
  }

  /** Real 10-bucket histogram of the selected numeric column's actual
   * preview values (equal-width buckets between the real min and max). */
  get histogram(): { range: string; count: number; fraction: number }[] {
    const preview = this.preview();
    const colName = this.histogramColumn();
    if (!preview || !colName) return [];
    const idx = preview.columns.indexOf(colName);
    if (idx < 0) return [];
    const values = preview.rows.map((r) => parseFloat(r[idx])).filter((v) => !Number.isNaN(v));
    if (!values.length) return [];
    const min = Math.min(...values), max = Math.max(...values);
    const bucketCount = 10;
    const width = (max - min) / bucketCount || 1;
    const buckets = Array(bucketCount).fill(0);
    for (const v of values) {
      const i = Math.min(bucketCount - 1, Math.floor((v - min) / width));
      buckets[i]++;
    }
    const total = values.length;
    return buckets.map((count, i) => ({
      range: `${(min + i * width).toFixed(1)}–${(min + (i + 1) * width).toFixed(1)}`,
      count,
      fraction: count / total,
    }));
  }

  histogramChartOption() {
    return histogramOption(
      this.histogram.map((b) => b.range),
      this.histogram.map((b) => b.count),
      { xName: this.histogramColumn() },
    );
  }


  toggleFeature(name: string): void {
    const set = new Set(this.selectedFeatures());
    if (set.has(name)) set.delete(name);
    else set.add(name);
    this.selectedFeatures.set(set);
  }

  isSelected(name: string): boolean {
    return this.selectedFeatures().has(name);
  }

  get selectedFeatureList(): string[] {
    return [...this.selectedFeatures()];
  }
}
