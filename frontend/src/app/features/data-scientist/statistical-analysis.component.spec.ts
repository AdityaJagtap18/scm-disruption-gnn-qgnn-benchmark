import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { ModelDto } from '../../core/models/models';
import { StatisticalAnalysisComponent } from './statistical-analysis.component';

describe('StatisticalAnalysisComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [StatisticalAnalysisComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  function makeModel(overrides: Partial<ModelDto>): ModelDto {
    return {
      id: overrides.id ?? 'm1',
      projectId: 'p1',
      benchmarkDatasetId: 'scm_v1_black_swan_seed43',
      architecture: 'graphsage',
      seed: 1,
      status: 'completed',
      stage: 'staging',
      hyperparameters: {},
      metrics: { test: { pr_auc: 0.5 } },
      checkpointPath: null,
      jobId: null,
      embeddingsPath: null,
      embeddingsPublishedAt: null,
      createdAt: new Date().toISOString(),
      ...overrides,
    };
  }

  it('groups completed models by architecture+benchmark and computes real mean/std across seeds', () => {
    const fixture = TestBed.createComponent(StatisticalAnalysisComponent);
    const component = fixture.componentInstance;
    component.models.set([
      makeModel({ id: 'a', seed: 1, metrics: { test: { pr_auc: 0.4 } } }),
      makeModel({ id: 'b', seed: 2, metrics: { test: { pr_auc: 0.6 } } }),
      makeModel({ id: 'c', benchmarkDatasetId: 'scm_v1_normal_seed42', seed: 1, metrics: { test: { pr_auc: 0.9 } } }),
      makeModel({ id: 'd', status: 'failed', metrics: null }),
    ]);

    const groups = component.seedGroups();
    const blackSwanGroup = groups.find((g) => g.benchmarkDatasetId === 'scm_v1_black_swan_seed43')!;

    expect(blackSwanGroup.seeds.length).toBe(2);
    expect(blackSwanGroup.mean).toBeCloseTo(0.5);
    expect(blackSwanGroup.min).toBeCloseTo(0.4);
    expect(blackSwanGroup.max).toBeCloseTo(0.6);

    const normalGroup = groups.find((g) => g.benchmarkDatasetId === 'scm_v1_normal_seed42')!;
    expect(normalGroup.seeds.length).toBe(1);
    expect(normalGroup.mean).toBeCloseTo(0.9);
  });

  it('excludes failed experiments and experiments with no numeric pr_auc from any group', () => {
    const fixture = TestBed.createComponent(StatisticalAnalysisComponent);
    const component = fixture.componentInstance;
    component.models.set([makeModel({ status: 'failed' }), makeModel({ metrics: null })]);

    expect(component.seedGroups().length).toBe(0);
  });
});
