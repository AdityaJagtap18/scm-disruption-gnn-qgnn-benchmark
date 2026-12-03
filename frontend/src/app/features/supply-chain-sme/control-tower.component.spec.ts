import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { RegionalRiskRow } from '../../core/models/models';
import { ControlTowerComponent } from './control-tower.component';

describe('ControlTowerComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ControlTowerComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  function makeRegion(overrides: Partial<RegionalRiskRow>): RegionalRiskRow {
    return { country: 'X', iso3: 'XXX', geopolitical_risk: 0.5, trade_risk: 0.5, natural_disaster_risk: 0.5, infrastructure_risk: 0.5, ...overrides };
  }

  it('sorts real regions by real average risk, highest first', () => {
    const fixture = TestBed.createComponent(ControlTowerComponent);
    const component = fixture.componentInstance;
    component.regions.set([
      makeRegion({ country: 'Low', geopolitical_risk: 0.1, trade_risk: 0.1, natural_disaster_risk: 0.1, infrastructure_risk: 0.1 }),
      makeRegion({ country: 'High', geopolitical_risk: 0.9, trade_risk: 0.9, natural_disaster_risk: 0.9, infrastructure_risk: 0.9 }),
    ]);

    expect(component.topRiskRegions[0].country).toBe('High');
    expect(component.topRiskRegions[1].country).toBe('Low');
  });

  it('computes the real average of all 4 risk dimensions', () => {
    const fixture = TestBed.createComponent(ControlTowerComponent);
    const component = fixture.componentInstance;
    const region = makeRegion({ geopolitical_risk: 0.2, trade_risk: 0.4, natural_disaster_risk: 0.6, infrastructure_risk: 0.8 });

    expect(component.avgRisk(region)).toBeCloseTo(0.5);
  });
});
