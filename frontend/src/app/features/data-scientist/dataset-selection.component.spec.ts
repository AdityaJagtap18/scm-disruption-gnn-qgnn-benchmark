import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { DatasetVersionDto } from '../../core/models/models';
import { DatasetSelectionComponent } from './dataset-selection.component';

describe('DatasetSelectionComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DatasetSelectionComponent],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    }).compileComponents();
  });

  function makeDataset(overrides: Partial<DatasetVersionDto>): DatasetVersionDto {
    return {
      id: 'd1',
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

  it('derives real pass/fail quality checks from the validation report, not a fixed set', () => {
    const fixture = TestBed.createComponent(DatasetSelectionComponent);
    const component = fixture.componentInstance;
    const dataset = makeDataset({
      validationReport: {
        severity_monotonicity: { severity_5_exceeds_severity_1: true },
        geographic_isolation: { violations: [] },
        single_source_concentration: { violations: ['x', 'y'] },
      },
    });

    const checks = component.qualityChecks(dataset);
    expect(checks).toEqual([
      { label: 'Severity monotonicity', passed: true },
      { label: 'Geographic isolation', passed: true },
      { label: 'Single-source concentration', passed: false },
    ]);
  });

  it('returns no checks when a dataset has no validation report yet', () => {
    const fixture = TestBed.createComponent(DatasetSelectionComponent);
    const component = fixture.componentInstance;
    expect(component.qualityChecks(makeDataset({ validationReport: null }))).toEqual([]);
  });

  it('filters datasets by version label or status via the search term', () => {
    const fixture = TestBed.createComponent(DatasetSelectionComponent);
    const component = fixture.componentInstance;
    component.datasets.set([
      makeDataset({ id: 'a', versionLabel: 'alpha-run', status: 'ready' }),
      makeDataset({ id: 'b', versionLabel: 'beta-run', status: 'failed' }),
    ]);

    component.searchTerm.set('alpha');
    expect(component.filteredDatasets.map((d) => d.id)).toEqual(['a']);

    component.searchTerm.set('failed');
    expect(component.filteredDatasets.map((d) => d.id)).toEqual(['b']);

    component.searchTerm.set('');
    expect(component.filteredDatasets.length).toBe(2);
  });
});
