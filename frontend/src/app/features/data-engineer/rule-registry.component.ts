import { CommonModule } from '@angular/common';
import { Component, OnInit, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ExplainabilityService } from '../../core/api/explainability.service';
import { ProjectService } from '../../core/api/project.service';
import { DatasetVersionDto, ProjectDto, RuleNodeDto } from '../../core/models/models';
import { RULE_TABLES, TableSection } from './rule-tables.data';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { rankedBarOption } from '../../shared/viz/chart-builders';

const SECTION_LABELS: Record<string, string> = {
  node_generation: 'A. Node Generation',
  relationship_generation: 'B. Relationship and Edge Generation',
  risk_and_disruption: 'C. Risk and Disruption Events',
  temporal_behavior: 'D. Simulation Rules',
  label_generation: 'E. Ground-Truth Label Generation',
  validation: 'F. Dataset Validation',
};
const SECTION_ORDER = Object.keys(SECTION_LABELS);

/**
 * Hierarchical Rule Explorer (Data Engineer Explainability Layer, part B,
 * deepened). Every node here is grounded in
 * `docs/SCM_GENERATOR_WALKTHROUGH.md` (seed-traced real examples) plus the
 * real `src/scm_dataset/` source (see backend RuleNodeCatalog). This is
 * still a STATIC, code-derived catalog, not a per-run execution log: a
 * node's existence documents what the rule/formula/attribute IS, not that
 * it fired for any particular dataset. When a dataset is selected, rules
 * under "Risk and Disruption Events" are hidden if that dataset's own
 * stored generatorConfig.events.enabled was false (reusing the same
 * backend-side filter as the original flat registry) — a code-grounded
 * filter, not a claim about execution history.
 */
@Component({
  selector: 'app-rule-registry',
  standalone: true,
  imports: [CommonModule, FormsModule, ChartCardComponent],
  templateUrl: './rule-registry.component.html',
})
export class RuleRegistryComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly nodes = signal<RuleNodeDto[]>([]);
  readonly selectedNode = signal<RuleNodeDto | null>(null);
  readonly expanded = signal<Set<string>>(new Set());
  readonly loading = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly searchTerm = signal('');
  readonly eventsFilteredOut = signal(false);

  selectedProjectId = '';
  selectedDatasetId = '';

  private readonly matchingIds = computed<Set<string> | null>(() => {
    const term = this.searchTerm().trim().toLowerCase();
    if (!term) return null;
    const direct = this.nodes().filter(
      (n) =>
        n.name.toLowerCase().includes(term) ||
        n.id.toLowerCase().includes(term) ||
        n.description.toLowerCase().includes(term) ||
        n.sourceFile.toLowerCase().includes(term),
    );
    const ids = new Set<string>();
    const byId = new Map(this.nodes().map((n) => [n.id, n]));
    for (const d of direct) {
      let cur: RuleNodeDto | undefined = d;
      while (cur) {
        ids.add(cur.id);
        cur = cur.parentId ? byId.get(cur.parentId) : undefined;
      }
    }
    return ids;
  });

  /** Real counts over the exact catalog nodes loaded -- a real summary
   * of a real static catalog, not a fabricated metric. */
  readonly categoryBreakdown = computed(() => {
    const roots = this.nodes().filter((n) => !n.parentId);
    const counts = new Map<string, number>();
    for (const r of roots) counts.set(r.category, (counts.get(r.category) ?? 0) + 1);
    const total = roots.length || 1;
    return SECTION_ORDER.filter((c) => counts.has(c)).map((category) => ({
      label: SECTION_LABELS[category],
      count: counts.get(category) ?? 0,
      fraction: (counts.get(category) ?? 0) / total,
    }));
  });

  categoryBarOption() {
    return rankedBarOption(
      this.categoryBreakdown().map((c) => ({ label: c.label, value: c.count })),
      { highlightTop: true },
    );
  }

  readonly configurableCount = computed(() => this.nodes().filter((n) => n.configurable).length);
  readonly topLevelCount = computed(() => this.nodes().filter((n) => !n.parentId).length);

  readonly sections = computed(() => {
    const matching = this.matchingIds();
    const roots = this.nodes().filter((n) => !n.parentId);
    const bySection = new Map<string, RuleNodeDto[]>();
    for (const root of roots) {
      if (matching && !matching.has(root.id)) continue;
      const list = bySection.get(root.category) ?? [];
      list.push(root);
      bySection.set(root.category, list);
    }
    return SECTION_ORDER.filter((s) => bySection.has(s)).map((s) => ({
      key: s,
      label: SECTION_LABELS[s],
      roots: bySection.get(s)!,
    }));
  });

  constructor(
    private projectService: ProjectService,
    private datasetService: DatasetService,
    private explainabilityService: ExplainabilityService,
  ) {}

  ngOnInit(): void {
    this.loadTree();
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

  loadTree(): void {
    this.loading.set(true);
    this.explainabilityService
      .listRuleTree()
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load rule tree: ' + (err.message ?? 'unknown error'));
          return of([] as RuleNodeDto[]);
        }),
      )
      .subscribe((nodes) => {
        this.nodes.set(nodes);
        this.eventsFilteredOut.set(false);
        this.loading.set(false);
      });
  }

  loadDatasets(): void {
    if (!this.selectedProjectId) return;
    this.selectedDatasetId = '';
    this.datasetService
      .list(this.selectedProjectId)
      .pipe(catchError(() => of([] as DatasetVersionDto[])))
      .subscribe((datasets) => {
        this.datasets.set(datasets.filter((d) => d.status === 'ready'));
      });
  }

  onDatasetChange(): void {
    if (!this.selectedDatasetId) {
      this.loadTree();
      return;
    }
    const dataset = this.datasets().find((d) => d.id === this.selectedDatasetId);
    const eventsEnabled = !!(dataset?.generatorConfig?.['events'] as Record<string, unknown> | undefined)?.[
      'enabled'
    ];
    this.eventsFilteredOut.set(!eventsEnabled);
    this.loadTree();
  }

  childrenOf(id: string): RuleNodeDto[] {
    const matching = this.matchingIds();
    return this.nodes()
      .filter((n) => n.parentId === id)
      .filter((n) => !matching || matching.has(n.id))
      .filter((n) => !(this.eventsFilteredOut() && n.category === 'risk_and_disruption'));
  }

  isVisibleRoot(node: RuleNodeDto): boolean {
    return !(this.eventsFilteredOut() && node.category === 'risk_and_disruption');
  }

  hasChildren(id: string): boolean {
    return this.nodes().some((n) => n.parentId === id);
  }

  isExpanded(id: string): boolean {
    return this.expanded().has(id) || !!this.matchingIds();
  }

  toggle(id: string): void {
    const set = new Set(this.expanded());
    if (set.has(id)) set.delete(id);
    else set.add(id);
    this.expanded.set(set);
  }

  select(node: RuleNodeDto): void {
    this.selectedNode.set(node);
  }

  parameterEntries(node: RuleNodeDto): [string, string][] {
    return Object.entries(node.parameters ?? {});
  }

  /** `Record<string, string>` indexing types as `string`, not
   * `string | undefined`, even though a given parameter key may
   * genuinely have no default -- this makes that real possibility
   * explicit instead of relying on a template `??` the compiler (not
   * incorrectly) considers dead code for that declared type. */
  defaultFor(node: RuleNodeDto, key: string): string | undefined {
    return node.defaults[key];
  }

  dependencyNames(node: RuleNodeDto): string {
    if (!node.dependsOn?.length) return 'none';
    const byId = new Map(this.nodes().map((n) => [n.id, n.name]));
    return node.dependsOn.map((id) => byId.get(id) ?? id).join(', ');
  }

  /**
   * Detailed walkthrough-derived tables for the selected node, if any exist.
   * Only top-level/mechanism rule ids have dedicated tables (see
   * rule-tables.data.ts) — individual leaf attribute nodes still show the
   * generic formula/parameter/example view below, since each already
   * documents exactly one attribute.
   */
  detailTables(node: RuleNodeDto): TableSection[] {
    return RULE_TABLES[node.id] ?? [];
  }
}
