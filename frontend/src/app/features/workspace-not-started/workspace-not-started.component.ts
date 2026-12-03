import { Component } from '@angular/core';

/**
 * Honest placeholder for a persona workspace with no wired pages yet
 * (Quantum Engineer, Supply Chain SME) -- rather than a blank
 * router-outlet or fabricated data, per the "no fake functionality,
 * never silently show nothing" rule.
 */
@Component({
  selector: 'app-quantum-engineer-not-started',
  standalone: true,
  template: `
    <div class="callout">
      <i data-lucide="construction"></i>
      <div>
        <div class="callout-title">Quantum Engineer workspace not implemented yet</div>
        No quantum-execution or embedding backend capability exists yet
        for this persona (see
        <code>docs/platform-implementation/QUANTUM_ENGINEER_STATUS.md</code>).
        You are logged in as a real Quantum Engineer user; no pages are
        wired to real data for this role in this phase.
      </div>
    </div>
  `,
})
export class QuantumEngineerNotStartedComponent {}

@Component({
  selector: 'app-sme-not-started',
  standalone: true,
  template: `
    <div class="callout">
      <i data-lucide="construction"></i>
      <div>
        <div class="callout-title">Supply Chain SME workspace not implemented yet</div>
        No inference (<code>predict_snapshot()</code>-equivalent) backend
        capability exists anywhere yet (see
        <code>docs/platform-implementation/SME_STATUS.md</code>). You are
        logged in as a real Supply Chain SME user; no pages are wired to
        real data for this role in this phase.
      </div>
    </div>
  `,
})
export class SmeNotStartedComponent {}
