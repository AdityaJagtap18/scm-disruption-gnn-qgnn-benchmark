import { CommonModule } from '@angular/common';
import { Component, OnInit, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, forkJoin, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { CsvPreviewDto, DatasetVersionDto, ProjectDto } from '../../core/models/models';

interface GraphNode {
  id: string;
  type: string;
}

interface GraphEdge {
  values: string[];
}

/**
 * Real implementation of "Graph Studio" (was mock-only in
 * UI design/quantum-supply-prototype/data-engineer/graph-studio.html).
 *
 * IMPORTANT SCOPE NOTE: Neo4j is NOT integrated (confirmed BLOCKED in
 * docs/platform-audit/DATABASE_INFRASTRUCTURE_AUDIT.md and unchanged by
 * this phase) -- there is no graph database to query. What this page
 * actually does is read the real `graph/nodes.csv` and `graph/edges.csv`
 * artifact files a dataset version wrote to disk (via
 * DatasetArtifactService, the same real preview endpoint the Dataset
 * Explorer page uses) and render real node/edge counts, a real
 * breakdown by node type, and a searchable real node/edge table. This is
 * an honest, scoped-down read-only inspector of the real graph artifact,
 * not a graph-database-backed visualization tool.
 */
@Component({
  selector: 'app-graph-studio',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './graph-studio.component.html',
})
export class GraphStudioComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly nodesPreview = signal<CsvPreviewDto | null>(null);
  readonly edgesPreview = signal<CsvPreviewDto | null>(null);
  readonly loadingDatasets = signal(false);
  readonly loadingGraph = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedProjectId = '';
  selectedDatasetId = '';
  nodeSearch = '';
  selectedNodeId = '';

  readonly nodeTypeBreakdown = computed(() => {
    const preview = this.nodesPreview();
    if (!preview) return [] as { type: string; count: number }[];
    const typeIdx = preview.columns.findIndex((c) => c.toLowerCase().includes('type'));
    if (typeIdx < 0) return [];
    const counts = new Map<string, number>();
    for (const row of preview.rows) {
      const t = row[typeIdx] ?? 'unknown';
      counts.set(t, (counts.get(t) ?? 0) + 1);
    }
    return [...counts.entries()].map(([type, count]) => ({ type, count })).sort((a, b) => b.count - a.count);
  });

  // Plain getters, not computed(): they depend on ngModel-bound plain
  // properties (nodeSearch, selectedNodeId), not signals, so computed()'s
  // signal-dependency tracking would never see them change and the view
  // would show stale, cached results after typing in the search box.
  get nodeSummaryRows(): { id: string; type: string }[] {
    const preview = this.nodesPreview();
    if (!preview) return [];
    const idIdx = Math.max(0, preview.columns.findIndex((c) => c.toLowerCase().includes('id')));
    const typeIdx = Math.max(0, preview.columns.findIndex((c) => c.toLowerCase().includes('type')));
    const term = this.nodeSearch.trim().toLowerCase();
    return preview.rows
      .map((row) => ({ id: row[idIdx] ?? '', type: row[typeIdx] ?? '' }))
      .filter((n) => !term || n.id.toLowerCase().includes(term) || n.type.toLowerCase().includes(term));
  }

  readonly edgeSummaryRows = computed(() => {
    const preview = this.edgesPreview();
    if (!preview) return [] as { source: string; target: string; type: string }[];
    const sourceIdx = Math.max(0, preview.columns.findIndex((c) => c.toLowerCase().includes('source')));
    const targetIdx = Math.max(0, preview.columns.findIndex((c) => c.toLowerCase().includes('target')));
    const typeIdx = Math.max(0, preview.columns.findIndex((c) => c.toLowerCase().includes('type')));
    return preview.rows.map((row) => ({ source: row[sourceIdx] ?? '', target: row[targetIdx] ?? '', type: row[typeIdx] ?? '' }));
  });

  get edgesForSelectedNodeList(): { source: string; target: string; type: string }[] {
    if (!this.selectedNodeId) return [];
    return this.edgeSummaryRows().filter((e) => e.source === this.selectedNodeId || e.target === this.selectedNodeId);
  }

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
    this.nodesPreview.set(null);
    this.edgesPreview.set(null);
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
          this.loadGraph();
        }
      });
  }

  loadGraph(): void {
    if (!this.selectedDatasetId) return;
    this.loadingGraph.set(true);
    this.errorMessage.set(null);
    this.selectedNodeId = '';
    forkJoin({
      nodes: this.datasetService.previewFile(this.selectedProjectId, this.selectedDatasetId, 'graph/nodes.csv', 500).pipe(
        catchError((err) => {
          this.errorMessage.set(
            'Could not load graph/nodes.csv for this dataset — it may not have a graph artifact: ' + (err.message ?? 'unknown error'),
          );
          return of(null);
        }),
      ),
      edges: this.datasetService.previewFile(this.selectedProjectId, this.selectedDatasetId, 'graph/edges.csv', 500).pipe(
        catchError(() => of(null)),
      ),
    }).subscribe(({ nodes, edges }) => {
      this.nodesPreview.set(nodes);
      this.edgesPreview.set(edges);
      this.loadingGraph.set(false);
    });
  }

  selectNode(nodeId: string): void {
    this.selectedNodeId = nodeId;
  }
}
