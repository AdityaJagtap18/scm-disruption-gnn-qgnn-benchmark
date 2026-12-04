import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ProjectService } from '../../core/api/project.service';
import { SmeService } from '../../core/api/sme.service';
import { DatasetVersionDto, NetworkNodeDto, NetworkSummaryDto, ProjectDto } from '../../core/models/models';

const NODE_COLORS: Record<string, string> = {
  region: '#9a9388',
  supplier: '#3b82f6',
  material: '#f59e0b',
  plant: '#10b981',
  product: '#8b5cf6',
  procurement: '#ec4899',
};

/**
 * Real implementation of "Network Explorer" (was an interactive,
 * draggable/zoomable Cytoscape-style graph with a path-finder, built
 * from hand-authored fake node/edge relationships in
 * UI design/quantum-supply-prototype/supply-chain-sme/network-explorer.html).
 *
 * Real data, from a new backend aggregation
 * (`SmeAnalyticsService.networkSummary`, reading the chosen dataset's
 * full real `graph/nodes.csv` + `graph/edges.csv`, not the 500-row-
 * capped generic preview -- this dataset's real graph has ~2,700 nodes
 * and ~7,700 edges). Rendered as a real, static circular layout (nodes
 * sorted by real node_type, colored by real node_type, edges drawn
 * between their real endpoints) rather than a draggable physics
 * simulation -- the relationships and degree counts are real, the
 * LAYOUT is a plain deterministic circle, stated as such. Capped to the
 * top 150 real nodes by real degree (stated plainly when truncated) so
 * the page stays legible and fast; no path-finder (no such real query
 * capability exists server-side yet).
 */
@Component({
  selector: 'app-network-explorer',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './network-explorer.component.html',
})
export class NetworkExplorerComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly summary = signal<NetworkSummaryDto | null>(null);
  readonly loadingDatasets = signal(false);
  readonly loadingSummary = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly selectedNode = signal<NetworkNodeDto | null>(null);

  selectedProjectId = '';
  selectedDatasetId = '';

  constructor(
    private projectService: ProjectService,
    private datasetService: DatasetService,
    private smeService: SmeService,
    private sanitizer: DomSanitizer,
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
    this.summary.set(null);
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
          this.loadSummary();
        }
      });
  }

  loadSummary(): void {
    if (!this.selectedProjectId || !this.selectedDatasetId) return;
    this.loadingSummary.set(true);
    this.errorMessage.set(null);
    this.selectedNode.set(null);
    this.smeService
      .networkSummary(this.selectedProjectId, this.selectedDatasetId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load network summary: ' + (err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((summary) => {
        this.summary.set(summary);
        this.loadingSummary.set(false);
      });
  }

  get nodeTypeCountEntries(): [string, number][] {
    const counts = this.summary()?.nodeTypeCounts ?? {};
    return Object.entries(counts).sort((a, b) => b[1] - a[1]);
  }

  get edgeTypeCountEntries(): [string, number][] {
    const counts = this.summary()?.edgeTypeCounts ?? {};
    return Object.entries(counts).sort((a, b) => b[1] - a[1]);
  }

  colorFor(nodeType: string): string {
    return NODE_COLORS[nodeType] ?? '#9a9388';
  }

  onGraphClick(event: MouseEvent): void {
    const target = (event.target as HTMLElement).closest('[data-node-id]');
    if (!target) return;
    const id = target.getAttribute('data-node-id');
    const node = this.summary()?.nodes.find((n) => n.id === id);
    if (node) this.selectedNode.set(node);
  }

  get graphSvg(): SafeHtml {
    const summary = this.summary();
    if (!summary || !summary.nodes.length) return this.sanitizer.bypassSecurityTrustHtml('');

    const nodes = [...summary.nodes].sort((a, b) => a.nodeType.localeCompare(b.nodeType) || a.id.localeCompare(b.id));
    const size = 640;
    const cx = size / 2, cy = size / 2, r = size / 2 - 50;
    const positions = new Map<string, { x: number; y: number }>();
    nodes.forEach((n, i) => {
      const angle = (i / nodes.length) * 2 * Math.PI;
      positions.set(n.id, { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle) });
    });

    const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    let svg = '';
    for (const e of summary.edges) {
      const a = positions.get(e.source), b = positions.get(e.target);
      if (!a || !b) continue;
      svg += `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="var(--border-subtle)" stroke-width="1" opacity="0.5" />`;
    }
    for (const n of nodes) {
      const p = positions.get(n.id)!;
      const radius = 3 + Math.min(10, Math.sqrt(n.degree));
      svg += `<circle cx="${p.x}" cy="${p.y}" r="${radius}" fill="${this.colorFor(n.nodeType)}" data-node-id="${esc(n.id)}" style="cursor:pointer;" opacity="0.88"><title>${esc(n.id)} (${esc(n.nodeType)}) — degree ${n.degree}</title></circle>`;
    }
    const full = `<svg viewBox="0 0 ${size} ${size}" width="${size}" height="${size}">${svg}</svg>`;
    return this.sanitizer.bypassSecurityTrustHtml(full);
  }
}
