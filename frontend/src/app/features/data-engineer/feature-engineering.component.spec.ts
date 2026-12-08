import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { FeatureEngineeringComponent } from './feature-engineering.component';

describe('FeatureEngineeringComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [FeatureEngineeringComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  it('infers numeric vs categorical columns and computes real min/max/mean', () => {
    const fixture = TestBed.createComponent(FeatureEngineeringComponent);
    const component = fixture.componentInstance;
    component.preview.set({
      columns: ['plant_id', 'utilization'],
      rows: [
        ['plant_1', '0.5'],
        ['plant_2', '0.9'],
        ['plant_1', '0.4'],
      ],
      totalDataRows: 3,
      truncated: false,
    });

    const stats = component.columnStats();
    const plantIdStats = stats.find((s) => s.name === 'plant_id')!;
    const utilizationStats = stats.find((s) => s.name === 'utilization')!;

    expect(plantIdStats.inferredType).toBe('categorical');
    expect(plantIdStats.distinctCount).toBe(2);

    expect(utilizationStats.inferredType).toBe('numeric');
    expect(utilizationStats.min).toBeCloseTo(0.4);
    expect(utilizationStats.max).toBeCloseTo(0.9);
    expect(utilizationStats.mean).toBeCloseTo(0.6);
  });

  it('toggles feature selection without duplicating entries', () => {
    const fixture = TestBed.createComponent(FeatureEngineeringComponent);
    const component = fixture.componentInstance;

    expect(component.isSelected('utilization')).toBeFalse();
    component.toggleFeature('utilization');
    expect(component.isSelected('utilization')).toBeTrue();
    expect(component.selectedFeatureList).toEqual(['utilization']);

    component.toggleFeature('utilization');
    expect(component.isSelected('utilization')).toBeFalse();
    expect(component.selectedFeatureList).toEqual([]);
  });
});
