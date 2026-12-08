import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { RegionSummaryRow } from '../../core/models/models';
import { ControlTowerComponent } from './control-tower.component';

describe('ControlTowerComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ControlTowerComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  function makeRegion(overrides: Partial<RegionSummaryRow>): RegionSummaryRow {
    return {
      regionId: 'region_0',
      countryOrRegion: 'stable_0',
      geopoliticalRisk: 0.5,
      tradeRisk: 0.5,
      naturalDisasterRisk: 0.5,
      infrastructureRisk: 0.5,
      cyberRisk: 0.5,
      transportReliability: 0.5,
      ...overrides,
    };
  }

  it('sorts real regions by real average risk, highest first', () => {
    const fixture = TestBed.createComponent(ControlTowerComponent);
    const component = fixture.componentInstance;
    component.regions.set([
      makeRegion({ regionId: 'region_low', countryOrRegion: 'stable_1', geopoliticalRisk: 0.1, tradeRisk: 0.1, naturalDisasterRisk: 0.1, infrastructureRisk: 0.1 }),
      makeRegion({ regionId: 'region_high', countryOrRegion: 'volatile_2', geopoliticalRisk: 0.9, tradeRisk: 0.9, naturalDisasterRisk: 0.9, infrastructureRisk: 0.9 }),
    ]);

    expect(component.topRiskRegions[0].regionId).toBe('region_high');
    expect(component.topRiskRegions[1].regionId).toBe('region_low');
  });

  it('computes the real average of all 4 risk dimensions', () => {
    const fixture = TestBed.createComponent(ControlTowerComponent);
    const component = fixture.componentInstance;
    const region = makeRegion({ geopoliticalRisk: 0.2, tradeRisk: 0.4, naturalDisasterRisk: 0.6, infrastructureRisk: 0.8 });

    expect(component.avgRisk(region)).toBeCloseTo(0.5);
  });
});
