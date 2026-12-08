import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { DatasetVersionDto } from '../../core/models/models';
import { DataEngineerOverviewComponent } from './overview.component';

describe('DataEngineerOverviewComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DataEngineerOverviewComponent],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    }).compileComponents();
  });

  function makeDataset(overrides: Partial<DatasetVersionDto>): DatasetVersionDto {
    return {
      id: overrides.id ?? 'd1',
      projectId: 'p1',
      versionLabel: 'v1',
      status: 'ready',
      nodeCount: 100,
      edgeCount: 200,
      storagePath: '/tmp/x',
      validationReport: null,
      generatorConfig: {},
      benchmarkId: null,
      createdAt: new Date().toISOString(),
      ...overrides,
    };
  }

  it('picks the most recently created ready dataset as latestReady', () => {
    const fixture = TestBed.createComponent(DataEngineerOverviewComponent);
    const component = fixture.componentInstance;
    component.datasets.set([
      makeDataset({ id: 'old', nodeCount: 10, createdAt: '2026-01-01T00:00:00Z' }),
      makeDataset({ id: 'new', nodeCount: 20, createdAt: '2026-06-01T00:00:00Z' }),
      makeDataset({ id: 'failed', status: 'failed', nodeCount: 999, createdAt: '2026-12-01T00:00:00Z' }),
    ]);

    expect(component.latestReady()?.id).toBe('new');
  });

  it('computes a real quality score from validation-check pass/fail, not a fixed number', () => {
    const fixture = TestBed.createComponent(DataEngineerOverviewComponent);
    const component = fixture.componentInstance;
    component.datasets.set([
      makeDataset({
        id: 'd1',
        validationReport: {
          severity_monotonicity: { severity_5_exceeds_severity_1: true },
          geographic_isolation: { violations: [] },
          single_source_concentration: { violations: ['x'] },
        },
      }),
    ]);

    // 2 of 3 checks pass -> 67
    expect(component.qualityScore()).toBe(67);
  });

  it('returns null quality score when there is no ready dataset to derive it from', () => {
    const fixture = TestBed.createComponent(DataEngineerOverviewComponent);
    const component = fixture.componentInstance;
    component.datasets.set([makeDataset({ status: 'failed', validationReport: null })]);

    expect(component.qualityScore()).toBeNull();
  });

  it('counts in-flight dataset generations as active pipelines', () => {
    const fixture = TestBed.createComponent(DataEngineerOverviewComponent);
    const component = fixture.componentInstance;
    component.datasets.set([
      makeDataset({ id: '1', status: 'generating' }),
      makeDataset({ id: '2', status: 'queued' }),
      makeDataset({ id: '3', status: 'ready' }),
    ]);

    expect(component.activePipelines()).toBe(2);
  });
});
