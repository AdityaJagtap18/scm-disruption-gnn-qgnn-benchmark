import { CommonModule } from '@angular/common';
import { Component, OnInit, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';
import { catchError, forkJoin, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { CsvPreviewDto, DatasetVersionDto, ProjectDto } from '../../core/models/models';

const NODE_TYPE_COLORS: Record<string, string> = {
  region: '#9a9388',
  supplier: '#3b82f6',
  material: '#f59e0b',
  plant: '#10b981',
  product: '#8b5cf6',
  procurement: '#ec4899',
};
const GRAPH_RENDER_CAP = 150;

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
 *
 * Visually enriched (mockup had a canvas-based node graph + 12 Chart.js
 * refs over fixture data): a real circular-layout SVG graph diagram,
 * built from the exact real node/edge rows already fetched (capped to
 * the top 150 by real degree, stated plainly when truncated), colored
 * by real node type, clickable to inspect -- same real data the
 * tables below already show, just a real diagram instead of plain rows.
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
    private sanitizer: DomSanitizer,
  ) {}

  private get degreeByNodeId(): Map<string, number> {
    const degree = new Map<string, number>();
    for (const e of this.edgeSummaryRows()) {
      if (e.source) degree.set(e.source, (degree.get(e.source) ?? 0) + 1);
      if (e.target) degree.set(e.target, (degree.get(e.target) ?? 0) + 1);
    }
    return degree;
  }

  get graphNodesTruncated(): boolean {
    return this.nodeSummaryRows.length > GRAPH_RENDER_CAP;
  }

  get graphSvg(): SafeHtml {
    const degree = this.degreeByNodeId;
    const nodes = [...this.nodeSummaryRows]
      .sort((a, b) => (degree.get(b.id) ?? 0) - (degree.get(a.id) ?? 0))
      .slice(0, GRAPH_RENDER_CAP);
    if (!nodes.length) return this.sanitizer.bypassSecurityTrustHtml('');

    const ids = new Set(nodes.map((n) => n.id));
    const edges = this.edgeSummaryRows().filter((e) => ids.has(e.source) && ids.has(e.target));

    const size = 560;
    const cx = size / 2, cy = size / 2, r = size / 2 - 40;
    const positions = new Map<string, { x: number; y: number }>();
    nodes.forEach((n, i) => {
      const angle = (i / nodes.length) * 2 * Math.PI;
      positions.set(n.id, { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle) });
    });

    const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    let svg = '';
    for (const e of edges) {
      const a = positions.get(e.source), b = positions.get(e.target);
      if (!a || !b) continue;
      svg += `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="var(--border-subtle)" stroke-width="1" opacity="0.5" />`;
    }
    for (const n of nodes) {
      const p = positions.get(n.id)!;
      const radius = 3 + Math.min(10, Math.sqrt(degree.get(n.id) ?? 0));
      const color = NODE_TYPE_COLORS[n.type] ?? '#9a9388';
      svg += `<circle cx="${p.x}" cy="${p.y}" r="${radius}" fill="${color}" data-node-id="${esc(n.id)}" style="cursor:pointer;" opacity="0.88"><title>${esc(n.id)} (${esc(n.type)}) — degree ${degree.get(n.id) ?? 0}</title></circle>`;
    }
    const full = `<svg viewBox="0 0 ${size} ${size}" width="${size}" height="${size}">${svg}</svg>`;
    return this.sanitizer.bypassSecurityTrustHtml(full);
  }

  onGraphClick(event: MouseEvent): void {
    const target = (event.target as HTMLElement).closest('[data-node-id]');
    if (!target) return;
    const id = target.getAttribute('data-node-id');
    if (id) this.selectNode(id);
  }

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
