import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { DatasetVersionDto } from '../../core/models/models';
import { ActionCenterComponent } from './action-center.component';

describe('ActionCenterComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ActionCenterComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  function makeDataset(overrides: Partial<DatasetVersionDto>): DatasetVersionDto {
    return {
      id: 'd1', projectId: 'p1', versionLabel: 'v1', status: 'ready', nodeCount: 1, edgeCount: 1,
      storagePath: null, validationReport: null, generatorConfig: {}, benchmarkId: null,
      createdAt: new Date().toISOString(), ...overrides,
    };
  }

  it('derives a real high-severity alert from a failed dataset', () => {
    const fixture = TestBed.createComponent(ActionCenterComponent);
    const component = fixture.componentInstance;
    component.datasets.set([makeDataset({ status: 'failed', validationReport: {} })]);

    const alerts = component.alerts();
    expect(alerts.length).toBe(1);
    expect(alerts[0].severity).toBe('high');
  });

  it('derives real medium-severity alerts from real validation-check violations, not fabricated ones', () => {
    const fixture = TestBed.createComponent(ActionCenterComponent);
    const component = fixture.componentInstance;
    component.datasets.set([
      makeDataset({
        validationReport: {
          severity_monotonicity: { severity_5_exceeds_severity_1: false },
          geographic_isolation: { violations: ['a'] },
          single_source_concentration: { violations: [] },
        },
      }),
    ]);

    const alerts = component.alerts();
    expect(alerts.length).toBe(2);
    expect(alerts.every((a) => a.severity === 'medium')).toBeTrue();
  });

  it('produces no alerts when every real validation check passed', () => {
    const fixture = TestBed.createComponent(ActionCenterComponent);
    const component = fixture.componentInstance;
    component.datasets.set([
      makeDataset({
        validationReport: {
          severity_monotonicity: { severity_5_exceeds_severity_1: true },
          geographic_isolation: { violations: [] },
          single_source_concentration: { violations: [] },
        },
      }),
    ]);

    expect(component.alerts().length).toBe(0);
  });
});
