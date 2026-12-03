import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { DatasetVersionDto, ProjectDto } from '../../core/models/models';

/**
 * Real implementation of "Dataset Catalog & Versioning" (was mock-only in
 * UI design/quantum-supply-prototype/data-engineer/dataset-catalog.html).
 * Lists real dataset_versions rows for the active project, with a
 * drill-down into each one's real generator config and validation
 * report (both already returned by the existing, unmodified
 * generation pipeline -- see dataset_adapter.py's `build_event_validation_report`
 * call).
 *
 * NOT implemented: the prototype's version comparison, lineage graph,
 * and approval/publishing workflow. None of those have a backing field
 * in `dataset_versions` today (no "parent version", "consumers", or
 * approval-state column exists) -- faking them would violate the "no
 * fake functionality" requirement, so they are left out and reported as
 * NOT_STARTED in docs/platform-implementation/DATA_ENGINEER_STATUS.md
 * rather than built against invented data.
 */
@Component({
  selector: 'app-dataset-catalog',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './dataset-catalog.component.html',
})
export class DatasetCatalogComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly loadingProjects = signal(true);
  readonly loadingDatasets = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly expandedId = signal<string | null>(null);

  selectedProjectId = '';

  constructor(private projectService: ProjectService, private datasetService: DatasetService) {}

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
          this.loadDatasets();
        }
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

  toggleExpanded(id: string): void {
    this.expandedId.set(this.expandedId() === id ? null : id);
  }
}
