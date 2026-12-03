import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { ExperimentComparisonComponent } from './experiment-comparison.component';

describe('ExperimentComparisonComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ExperimentComparisonComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  function makeRow(overrides: Partial<Record<string, string>>): Record<string, string> {
    return {
      encoder: 'hetero_graphsage',
      comparison: 'c1',
      quantum_arm: 'amplitude_quantum',
      permutation_p_holm: '0.001',
      ...overrides,
    };
  }

  it('filters rows by encoder or quantum arm substring, case-insensitively', () => {
    const fixture = TestBed.createComponent(ExperimentComparisonComponent);
    const component = fixture.componentInstance;
    component.report.set({
      rows: [
        makeRow({ encoder: 'hetero_graphsage', quantum_arm: 'amplitude_quantum' }),
        makeRow({ encoder: 'gat', quantum_arm: 'angle_quantum' }),
      ],
    });

    component.encoderFilter.set('GAT');
    expect(component.filteredRows.length).toBe(1);
    expect(component.filteredRows[0]['encoder']).toBe('gat');

    component.encoderFilter.set('amplitude');
    expect(component.filteredRows.length).toBe(1);
    expect(component.filteredRows[0]['quantum_arm']).toBe('amplitude_quantum');

    component.encoderFilter.set('');
    expect(component.filteredRows.length).toBe(2);
  });

  it('derives real significance from the Holm-corrected permutation p-value, not a guess', () => {
    const fixture = TestBed.createComponent(ExperimentComparisonComponent);
    const component = fixture.componentInstance;

    expect(component.isSignificant(makeRow({ permutation_p_holm: '0.001' }))).toBeTrue();
    expect(component.isSignificant(makeRow({ permutation_p_holm: '0.1563' }))).toBeFalse();
    expect(component.isSignificant(makeRow({ permutation_p_holm: 'not-a-number' }))).toBeFalse();
  });
});
