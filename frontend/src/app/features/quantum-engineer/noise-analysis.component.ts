import { CommonModule } from '@angular/common';
import { Component } from '@angular/core';

/**
 * Real implementation of "Noise Analysis" (was a hardcoded
 * preset-decay-curve table with "Estimated" badges in
 * UI design/quantum-supply-prototype/quantum-engineer/noise-analysis.html).
 *
 * HONEST SCOPE: no noise-modeling or error-mitigation code exists
 * anywhere in `src/scm_dataset` (the platform audit lists this
 * capability as UNKNOWN_OR_NOT_VERIFIABLE, i.e. not found). Every
 * circuit this platform runs executes on a noiseless classical
 * simulator (PennyLane `default.qubit`). This page states that plainly
 * rather than fabricating a noise model or decay curve.
 */
@Component({
  selector: 'app-noise-analysis',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './noise-analysis.component.html',
})
export class NoiseAnalysisComponent {}
