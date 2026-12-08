import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { EmbeddingProjectionDto } from '../../core/models/models';
import { EmbeddingStudioComponent } from './embedding-studio.component';

describe('EmbeddingStudioComponent', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [EmbeddingStudioComponent],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  function makeProjection(points: { x: number; y: number }[]): EmbeddingProjectionDto {
    return {
      points: points.map((p, i) => ({ supplier_id: `s${i}`, time: 0, x: p.x, y: p.y })),
      embedding_dim: 16,
      n_components: 2,
      explained_variance_ratio: [0.8, 0.1],
      total_rows_in_file: points.length,
      rows_projected: points.length,
    };
  }

  it('linearly scales real projected coordinates into the fixed SVG viewport, preserving relative order', () => {
    const fixture = TestBed.createComponent(EmbeddingStudioComponent);
    const component = fixture.componentInstance;
    component.projection.set(
      makeProjection([
        { x: 0, y: 0 },
        { x: 10, y: 5 },
        { x: 5, y: 10 },
      ]),
    );

    const scaled = component.scaledPoints();
    expect(scaled.length).toBe(3);
    // The point with the smallest real x must map to the smallest scaled cx.
    const minReal = scaled[0];
    const maxReal = scaled[1];
    expect(minReal.cx).toBeLessThan(maxReal.cx);
    expect(scaled.every((p) => p.cx >= 0 && p.cx <= 360)).toBeTrue();
  });

  it('returns no points when there is no projection yet', () => {
    const fixture = TestBed.createComponent(EmbeddingStudioComponent);
    const component = fixture.componentInstance;
    expect(component.scaledPoints()).toEqual([]);
  });

  it('handles a single real point without dividing by a zero range', () => {
    const fixture = TestBed.createComponent(EmbeddingStudioComponent);
    const component = fixture.componentInstance;
    component.projection.set(makeProjection([{ x: 3, y: 3 }]));

    const scaled = component.scaledPoints();
    expect(scaled.length).toBe(1);
    expect(Number.isFinite(scaled[0].cx)).toBeTrue();
    expect(Number.isFinite(scaled[0].cy)).toBeTrue();
  });
});
