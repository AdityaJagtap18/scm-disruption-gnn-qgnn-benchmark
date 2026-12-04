import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { EmbeddingProjectionDto, PublishedEmbeddingDto } from '../../core/models/models';

/**
 * Real implementation of "Embedding Studio" (was a seeded-random
 * PCA/autoencoder projection over a hardcoded 5-supplier list, a fake
 * "explained variance" bar chart, and a fake per-node raw-embedding +
 * rotation-angle inspector with a decorative mini circuit, in
 * UI design/quantum-supply-prototype/quantum-engineer/embedding-studio.html).
 *
 * This is the real consumer side of Model Registry's "Publish
 * embeddings to Quantum Engineer" action (Phase 2): lists real models
 * THIS user has published embeddings for, then calls a real
 * `sklearn.decomposition.PCA` fit on the real embeddings CSV to project
 * it to 2D for the scatter plot below -- genuine linear algebra on real
 * data, not a random walk.
 *
 * Visual layout now matches the mockup's artifact-card grid + tabbed
 * panel structure, but every fake knob is dropped rather than kept as
 * decoration: the real endpoint always does a fixed 2-component PCA
 * (there's no real "autoencoder"/"random projection" alternative, no
 * real target-dimension stepper, and no real encoding-method/rotation-
 * range choice behind this pipeline), so none of those controls are
 * shown. The mockup's "Per-Node Inspector" tab (fake 32-dim raw
 * embedding bars, fake projected-feature bars, a fake angle-mapping
 * table, a decorative mini circuit) has no real equivalent either --
 * `EmbeddingProjectionDto` only ever returns each point's real (x, y)
 * PCA coordinates, never per-dimension raw/projected feature values or
 * any encoding step (this page never touches the quantum circuit
 * pipeline at all). Replaced with what IS real: selecting one of the
 * real projected points highlights it on the real scatter plot and
 * shows its real (x, y, time, supplier_id).
 *
 * Scope note: discovery is scoped to the current user's own published
 * models (`createdBy`), since this platform's `Project` entity has no
 * cross-user/team sharing concept yet -- true cross-persona discovery
 * (a different Data Scientist's publications) would need that data
 * model change, out of scope here and stated plainly.
 */
@Component({
  selector: 'app-embedding-studio',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './embedding-studio.component.html',
})
export class EmbeddingStudioComponent implements OnInit {
  readonly embeddings = signal<PublishedEmbeddingDto[]>([]);
  readonly projection = signal<EmbeddingProjectionDto | null>(null);
  readonly loadingEmbeddings = signal(true);
  readonly loadingProjection = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly activeTab = signal<'projection' | 'inspector'>('projection');
  readonly selectedPointIndex = signal<number | null>(null);

  selectedModelId = '';

  constructor(private quantumService: QuantumService) {}

  ngOnInit(): void {
    this.quantumService
      .myPublishedEmbeddings()
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load published embeddings: ' + (err.message ?? 'unknown error'));
          return of([] as PublishedEmbeddingDto[]);
        }),
      )
      .subscribe((embeddings) => {
        this.embeddings.set(embeddings);
        this.loadingEmbeddings.set(false);
        if (embeddings.length && !this.selectedModelId) this.selectedModelId = embeddings[0].modelId;
      });
  }

  selectModel(modelId: string): void {
    this.selectedModelId = modelId;
  }

  project(): void {
    if (!this.selectedModelId) return;
    this.loadingProjection.set(true);
    this.errorMessage.set(null);
    this.selectedPointIndex.set(null);
    this.quantumService
      .projectEmbeddings(this.selectedModelId)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Projection failed: ' + (err.error?.message ?? err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((projection) => {
        this.projection.set(projection);
        this.loadingProjection.set(false);
      });
  }

  /** Real total variance retained by the (always 2-component) PCA --
   * a sum of real explained_variance_ratio entries, not a fixture. */
  get varianceRetainedPct(): number | null {
    const ratios = this.projection()?.explained_variance_ratio;
    return ratios?.length ? ratios.reduce((a, b) => a + b, 0) * 100 : null;
  }

  // Maps real projected (x, y) coordinates onto a fixed-size SVG
  // viewport for rendering -- a real linear scale, not fabricated data.
  scaledPoints(): { cx: number; cy: number; label: string }[] {
    const proj = this.projection();
    if (!proj || !proj.points.length) return [];
    const xs = proj.points.map((p) => p.x);
    const ys = proj.points.map((p) => p.y);
    const minX = Math.min(...xs), maxX = Math.max(...xs);
    const minY = Math.min(...ys), maxY = Math.max(...ys);
    const rangeX = maxX - minX || 1;
    const rangeY = maxY - minY || 1;
    const pad = 20;
    const size = 360;
    return proj.points.map((p) => ({
      cx: pad + ((p.x - minX) / rangeX) * (size - 2 * pad),
      cy: pad + ((p.y - minY) / rangeY) * (size - 2 * pad),
      label: `${p.supplier_id} (t=${p.time})`,
    }));
  }
}
