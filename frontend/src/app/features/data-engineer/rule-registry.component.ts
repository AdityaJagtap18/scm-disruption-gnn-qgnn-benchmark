import { CommonModule } from '@angular/common';
import { Component, OnInit, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { DatasetService } from '../../core/api/dataset.service';
import { ExplainabilityService } from '../../core/api/explainability.service';
import { ProjectService } from '../../core/api/project.service';
import { DatasetVersionDto, GenerationRuleDto, ProjectDto } from '../../core/models/models';

/**
 * Generation Rule Registry (Data Engineer Explainability Layer, part B).
 *
 * This is a STATIC, code-derived catalog of the real rules implemented in
 * `src/scm_dataset/generator/` and `src/scm_dataset/events/` -- transcribed
 * from actual docstrings, function signatures and dataclass defaults during
 * a source-code audit (see backend `GenerationRuleCatalog.java` and
 * `docs/platform-implementation/DATA_ENGINEER_EXPLAINABILITY.md`). It is
 * NOT a per-execution log: no instrumentation records which rule fired for
 * which specific dataset run. When a dataset is selected, the risk/
 * disruption-event rules are filtered out if that dataset's own stored
 * `generatorConfig.events.enabled` was false -- an honest, code-grounded
 * filter (those rules provably could not have produced anything), not a
 * claim about which rules *did* fire.
 */
@Component({
  selector: 'app-rule-registry',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './rule-registry.component.html',
})
export class RuleRegistryComponent implements OnInit {
  readonly projects = signal<ProjectDto[]>([]);
  readonly datasets = signal<DatasetVersionDto[]>([]);
  readonly rules = signal<GenerationRuleDto[]>([]);
  readonly selectedRule = signal<GenerationRuleDto | null>(null);
  readonly loading = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly searchTerm = signal('');

  selectedProjectId = '';
  selectedDatasetId = '';

  readonly categories = computed(() => {
    const set = new Set(this.rules().map((r) => r.category));
    return [...set].sort();
  });

  readonly filteredRules = computed(() => {
    const term = this.searchTerm().trim().toLowerCase();
    if (!term) return this.rules();
    return this.rules().filter(
      (r) =>
        r.name.toLowerCase().includes(term) ||
        r.id.toLowerCase().includes(term) ||
        r.category.toLowerCase().includes(term) ||
        r.sourceFile.toLowerCase().includes(term),
    );
  });

  constructor(
    private projectService: ProjectService,
    private datasetService: DatasetService,
    private explainabilityService: ExplainabilityService,
  ) {}

  ngOnInit(): void {
    this.loadGlobalRules();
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

  loadGlobalRules(): void {
    this.loading.set(true);
    this.explainabilityService
      .listRules()
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load rule registry: ' + (err.message ?? 'unknown error'));
          return of([] as GenerationRuleDto[]);
        }),
      )
      .subscribe((rules) => {
        this.rules.set(rules);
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
      this.loadGlobalRules();
      return;
    }
    this.loading.set(true);
    this.errorMessage.set(null);
    this.explainabilityService
      .listRulesForDataset(this.selectedProjectId, this.selectedDatasetId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load rules for dataset: ' + (err.message ?? 'unknown error'));
          return of([] as GenerationRuleDto[]);
        }),
      )
      .subscribe((rules) => {
        this.rules.set(rules);
        this.loading.set(false);
      });
  }

  select(rule: GenerationRuleDto): void {
    this.selectedRule.set(rule);
  }

  parameterEntries(rule: GenerationRuleDto): [string, string][] {
    return Object.entries(rule.parameters ?? {});
  }

  defaultEntries(rule: GenerationRuleDto): [string, string][] {
    return Object.entries(rule.defaults ?? {});
  }
}
