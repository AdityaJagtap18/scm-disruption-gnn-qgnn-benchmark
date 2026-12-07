import { Component } from '@angular/core';
import { MultiSeedExperimentAnalysisComponent } from '../../shared/research/multi-seed-experiment-analysis.component';

/**
 * Hosts the same real "Multi-Seed Experiment Analysis" dashboard shown on
 * the Data Scientist's Model Comparison page -- same real data
 * (experiments/classical_gnn, experiments/qgnn_v4,
 * experiments/quantum_encoding/results), same APIs, no new methodology.
 *
 * Kept as a distinct page/route from "Seed Study" -- that page reads a
 * DIFFERENT, earlier research protocol
 * (experiments/qgnn_research_validation/stage1_statistical_validation,
 * different arm names, PR-AUC only) and the two must not be conflated.
 */
@Component({
  selector: 'app-multi-seed-comparison',
  standalone: true,
  imports: [MultiSeedExperimentAnalysisComponent],
  template: `
    <div class="page-header">
      <div><h1 class="page-title">Multi-Seed Comparison</h1>
        <p class="page-subtitle">The same 3-architecture × 4-configuration × 30-seed GNN vs. QGNN comparison shown on the Data Scientist's Model Comparison page. A separate, later research protocol from "Seed Study" below in this nav — see that page's own dataset note.</p></div>
    </div>
    <app-multi-seed-experiment-analysis></app-multi-seed-experiment-analysis>
  `,
})
export class MultiSeedComparisonComponent {}
