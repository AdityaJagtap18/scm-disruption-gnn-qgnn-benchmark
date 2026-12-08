import { CommonModule } from '@angular/common';
import { Component } from '@angular/core';

interface ArchitectureInfo {
  id: string;
  label: string;
  pythonName: string;
  supportedHyperparameters: { name: string; default: string; description: string }[];
}

/**
 * Real implementation of "Architecture Visualization" (was mock-only in
 * UI design/quantum-supply-prototype/data-scientist/architecture-visualization.html).
 * Shows the 3 real, supported architectures this platform can train
 * (`ModelTrainingService.ALLOWED_ARCHITECTURES` on the backend) and the
 * real hyperparameters each one's constructor actually accepts
 * (`src/scm_dataset/modeling/{graphsage,gat,gcn}.py`), as a static,
 * read-only reference -- no architecture code is touched or runtime-
 * introspected here, and no values are invented.
 *
 * Per-layer shapes/param counts are NOT shown: no `describe()`/`summary()`
 * introspection function exists anywhere in `src/scm_dataset/modeling`
 * (confirmed by inspection), so that level of detail would have to be
 * fabricated. Stated here rather than hidden.
 *
 * Visually enriched (mockup had 2 Chart.js canvases + 1 SVG network
 * diagram over fixture data): a real layer-box diagram per
 * architecture, built from its own real default `num_layers` value
 * (the same number already in the table above it) -- the generic
 * default shape every model of that architecture actually starts from,
 * not a fabricated network graphic.
 */
@Component({
  selector: 'app-architecture-visualization',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './architecture-visualization.component.html',
})
export class ArchitectureVisualizationComponent {
  defaultNumLayers(arch: ArchitectureInfo): number {
    const hp = arch.supportedHyperparameters.find((h) => h.name === 'num_layers');
    const n = hp ? parseInt(hp.default, 10) : NaN;
    return Number.isNaN(n) ? 2 : n;
  }

  layerIndices(arch: ArchitectureInfo): number[] {
    return Array.from({ length: this.defaultNumLayers(arch) }, (_, i) => i);
  }

  readonly architectures: ArchitectureInfo[] = [
    {
      id: 'graphsage',
      label: 'GraphSAGE',
      pythonName: 'hetero_graphsage',
      supportedHyperparameters: [
        { name: 'hidden_dim', default: '128', description: 'Hidden representation dimension per layer' },
        { name: 'num_layers', default: '2', description: 'Number of message-passing layers' },
        { name: 'dropout', default: '(module default)', description: 'Dropout applied between layers' },
        { name: 'aggregation', default: '(module default)', description: 'Neighbor aggregation function (GraphSAGE-specific)' },
      ],
    },
    {
      id: 'gat',
      label: 'GAT (Graph Attention Network)',
      pythonName: 'gat',
      supportedHyperparameters: [
        { name: 'hidden_dim', default: '128', description: 'Hidden representation dimension per layer' },
        { name: 'num_layers', default: '2', description: 'Number of message-passing layers' },
        { name: 'dropout', default: '(module default)', description: 'Dropout applied between layers' },
        { name: 'num_heads', default: '(module default)', description: 'Number of attention heads (GAT-specific)' },
      ],
    },
    {
      id: 'gcn',
      label: 'GCN (Graph Convolutional Network)',
      pythonName: 'gcn',
      supportedHyperparameters: [
        { name: 'hidden_dim', default: '128', description: 'Hidden representation dimension per layer' },
        { name: 'num_layers', default: '2', description: 'Number of message-passing layers' },
        { name: 'dropout', default: '(module default)', description: 'Dropout applied between layers' },
      ],
    },
  ];
}
