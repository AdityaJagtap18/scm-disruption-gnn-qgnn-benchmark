import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, forkJoin, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { CsvPreviewDto, DatasetVersionDto, ProjectDto } from '../../core/models/models';

interface EventRow {
  eventId: string;
  eventType: string;
  startTime: number | null;
  duration: number | null;
  severity: number | null;
  affectedRegions: string[];
  affectedSuppliers: string[];
  affectedPlants: string[];
  cascadeSeverity: number | null;
  totalAffectedNodes: number | null;
  timeToImpact: number | null;
  recoveryTime: number | null;
}

/**
 * Real implementation of "Risk Propagation" (was an animated,
 * draggable Cytoscape-style "play propagation" wave graph over
 * hand-authored fake relationships in
 * UI design/quantum-supply-prototype/supply-chain-sme/risk-propagation.html).
 *
 * HONEST SCOPE: no live, node-by-node propagation simulation exists
 * anywhere in this platform -- there is no real per-timestep cascade
 * trace to animate. What IS real: `events/events.csv` (the real
 * disruption events the generator actually injected into this dataset)
 * and `events/event_impact.csv` (the real, already-computed cascade
 * impact of each event -- cascade_severity, total_affected_nodes,
 * time_to_impact, recovery_time), joined on event_id. Both files are
 * small (a handful to a few dozen rows even for the richest
 * black-swan datasets), so the existing 500-row-capped preview endpoint
 * is already a full read, not a truncation. Selecting an event shows
 * its real affected regions/suppliers/plants (semicolon-joined fields
 * in events.csv) and its real cascade impact -- a real snapshot, not an
 * animated fabrication.
 */
@Component({
  selector: 'app-risk-propagation',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './risk-propagation.component.html',
})
export class RiskPropagationComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly events = signal<EventRow[]>([]);
  readonly loadingDatasets = signal(false);
  readonly loadingEvents = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly selectedEvent = signal<EventRow | null>(null);

  selectedProjectId = '';
  selectedDatasetId = '';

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
    this.events.set([]);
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
          this.loadEvents();
        }
      });
  }

  private col(preview: CsvPreviewDto, name: string): number {
    return preview.columns.indexOf(name);
  }

  private num(row: string[], i: number): number | null {
    if (i < 0 || i >= row.length || row[i] === '') return null;
    const v = parseFloat(row[i]);
    return Number.isNaN(v) ? null : v;
  }

  private list(row: string[], i: number): string[] {
    if (i < 0 || i >= row.length || !row[i]) return [];
    return row[i].split(';').filter(Boolean);
  }

  private static readonly EMPTY_PREVIEW: CsvPreviewDto = { columns: [], rows: [], totalDataRows: 0, truncated: false };

  loadEvents(): void {
    if (!this.selectedProjectId || !this.selectedDatasetId) return;
    this.loadingEvents.set(true);
    this.errorMessage.set(null);
    this.selectedEvent.set(null);
    // Each file is fetched independently: a dataset with no injected
    // events (e.g. a "normal"/"base" config run) genuinely has no
    // events/event_impact.csv on disk at all (a real 404, not an
    // error) -- that means "zero real events," not a page error.
    forkJoin({
      events: this.datasetService
        .previewFile(this.selectedProjectId, this.selectedDatasetId, 'events/events.csv', 500)
        .pipe(catchError(() => of(RiskPropagationComponent.EMPTY_PREVIEW))),
      impact: this.datasetService
        .previewFile(this.selectedProjectId, this.selectedDatasetId, 'events/event_impact.csv', 500)
        .pipe(catchError(() => of(RiskPropagationComponent.EMPTY_PREVIEW))),
    }).subscribe((res) => {
      this.events.set(this.joinEvents(res.events, res.impact));
      this.loadingEvents.set(false);
    });
  }

  private joinEvents(events: CsvPreviewDto, impact: CsvPreviewDto): EventRow[] {
    const eiId = this.col(events, 'event_id');
    const eiType = this.col(events, 'event_type');
    const eiStart = this.col(events, 'start_time');
    const eiDuration = this.col(events, 'duration');
    const eiSeverity = this.col(events, 'severity');
    const eiRegions = this.col(events, 'affected_regions');
    const eiSuppliers = this.col(events, 'affected_suppliers');
    const eiPlants = this.col(events, 'affected_plants');

    const impIdCol = this.col(impact, 'event_id');
    const impCascade = this.col(impact, 'cascade_severity');
    const impNodes = this.col(impact, 'total_affected_nodes');
    const impTimeToImpact = this.col(impact, 'time_to_impact');
    const impRecovery = this.col(impact, 'recovery_time');

    const impactById = new Map<string, string[]>();
    for (const row of impact.rows) {
      const id = row[impIdCol];
      if (id) impactById.set(id, row);
    }

    return events.rows.map((row) => {
      const id = row[eiId];
      const impRow = impactById.get(id);
      return {
        eventId: id,
        eventType: row[eiType] ?? '',
        startTime: this.num(row, eiStart),
        duration: this.num(row, eiDuration),
        severity: this.num(row, eiSeverity),
        affectedRegions: this.list(row, eiRegions),
        affectedSuppliers: this.list(row, eiSuppliers),
        affectedPlants: this.list(row, eiPlants),
        cascadeSeverity: impRow ? this.num(impRow, impCascade) : null,
        totalAffectedNodes: impRow ? this.num(impRow, impNodes) : null,
        timeToImpact: impRow ? this.num(impRow, impTimeToImpact) : null,
        recoveryTime: impRow ? this.num(impRow, impRecovery) : null,
      };
    });
  }

  get sortedBySeverity(): EventRow[] {
    return [...this.events()].sort((a, b) => (b.cascadeSeverity ?? 0) - (a.cascadeSeverity ?? 0));
  }

  get meanCascadeSeverity(): number | null {
    const vals = this.events().map((e) => e.cascadeSeverity).filter((v): v is number => v != null);
    return vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : null;
  }

  get meanAffectedNodes(): number | null {
    const vals = this.events().map((e) => e.totalAffectedNodes).filter((v): v is number => v != null);
    return vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : null;
  }

  select(e: EventRow): void {
    this.selectedEvent.set(e);
  }
}
