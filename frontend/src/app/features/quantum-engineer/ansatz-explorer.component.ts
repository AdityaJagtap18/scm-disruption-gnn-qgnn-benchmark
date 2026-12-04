import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { CircuitGate, QuantumAnsatzCapability, QuantumCapabilitiesDto } from '../../core/models/models';

/**
 * Ansatz and Gate Explorer: real per-ansatz metadata from the dynamic
 * capability schema (`GET /quantum/capabilities`), plus -- for the two
 * ansatze actually reachable through this workspace's own circuit
 * construction (`strongly_entangling`, `basic_entangler`) -- a real,
 * decomposed gate-by-gate list for a chosen qubit/layer configuration
 * (`circuit-gates`, the same PennyLane introspection Circuit Designer
 * uses). The other two ansatze (`hardware_efficient_ring`,
 * `reduced_entanglement`) exist only in the QGNN-v4 research pipeline's
 * own training scripts, not behind any web endpoint -- shown here with
 * their real description, but no "inspect gates" action, since there is
 * genuinely nothing to call.
 */
@Component({
  selector: 'app-ansatz-explorer',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './ansatz-explorer.component.html',
})
export class AnsatzExplorerComponent implements OnInit {
  readonly capabilities = signal<QuantumCapabilitiesDto | null>(null);
  readonly gates = signal<CircuitGate[]>([]);
  readonly loading = signal(false);
  readonly errorMessage = signal<string | null>(null);

  selectedAnsatz = 'strongly_entangling';
  encodingType: 'angle' | 'amplitude' | 'basis' = 'angle';
  nLayers = 2;

  constructor(private quantumService: QuantumService) {}

  ngOnInit(): void {
    this.quantumService.capabilities().subscribe((caps) => this.capabilities.set(caps));
  }

  get ansatze(): QuantumAnsatzCapability[] {
    return this.capabilities()?.ansatze ?? [];
  }

  get selectedAnsatzInfo(): QuantumAnsatzCapability | undefined {
    return this.ansatze.find((a) => a.name === this.selectedAnsatz);
  }

  get isReachable(): boolean {
    return this.selectedAnsatzInfo?.reachable_via.some((r) => r.includes('this workspace')) ?? false;
  }

  inspectGates(): void {
    if (!this.isReachable) return;
    this.loading.set(true);
    this.errorMessage.set(null);
    this.quantumService
      .circuitGates(this.encodingType, this.nLayers, this.selectedAnsatz)
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not inspect gates: ' + (err.error?.detail ?? err.message ?? 'unknown error'));
          return of({ gates: [] });
        }),
      )
      .subscribe((response) => {
        this.gates.set(response.gates);
        this.loading.set(false);
      });
  }

  trainableParamCount(): number {
    // Each gate's own n_params, summed -- the real trainable-parameter
    // count for this configuration, not a formula estimate.
    return this.gates().reduce((sum, g) => sum + g.n_params, 0);
  }
}
