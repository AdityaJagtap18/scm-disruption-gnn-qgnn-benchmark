import { CommonModule } from '@angular/common';
import { Component } from '@angular/core';

interface FrameworkStatus {
  name: string;
  status: 'in_use' | 'limited_use' | 'evaluated_rejected';
  statusLabel: string;
  description: string;
  evidence: string;
}

/**
 * Real implementation of "Framework & Backend Manager" (was hardcoded
 * connection/queue-status fixture cards, explicitly labeled "mock
 * values" in the prototype's own HTML comments).
 *
 * HONEST SCOPE: there is nothing to "connect" to -- no live backend
 * selection exists because no live execution exists (see Execution
 * Manager). This page states the real, current status of each
 * framework/backend actually evaluated or used in this project, sourced
 * from real evaluation documents already on disk, not a live
 * connection check.
 */
@Component({
  selector: 'app-framework-backend-manager',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './framework-backend-manager.component.html',
})
export class FrameworkBackendManagerComponent {
  readonly frameworks: FrameworkStatus[] = [
    {
      name: 'PennyLane (default.qubit)',
      status: 'in_use',
      statusLabel: 'In real use',
      description: 'Trains the real QGNN-v4 hybrid heads via PyTorch autograd (diff_method="backprop") and backs every circuit-metrics call on this workspace.',
      evidence: 'src/scm_dataset/modeling/quantum/, quantum_encoding/',
    },
    {
      name: 'Qiskit + Qiskit-Aer',
      status: 'limited_use',
      statusLabel: 'Real, costing/transpilation only',
      description: 'Used for real circuit transpilation and resource costing (this workspace\'s Circuit Optimization page) — never for training. qiskit-aer-gpu is not installed.',
      evidence: 'src/scm_dataset/modeling/quantum_encoding/transpilation.py',
    },
    {
      name: 'CUDA-Q',
      status: 'evaluated_rejected',
      statusLabel: 'Evaluated — not adopted',
      description: 'Not installed. Assessment concluded no GPU-accelerated advantage at this project\'s circuit scale (4–12 qubits). Recommendation: do not adopt.',
      evidence: 'docs/results/PHASE_14_CUDAQ_TECHNOLOGY_ASSESSMENT.md',
    },
    {
      name: 'qBraid',
      status: 'evaluated_rejected',
      statusLabel: 'Evaluated — not adopted',
      description: 'Not installed. Circuits DID run correctly on qBraid\'s free cloud simulator in a one-off validation (Phases A–F), but real network/queueing overhead (4–24s/circuit) overwhelms this project\'s tiny, training-loop-heavy workload. Recommendation: do not migrate.',
      evidence: 'docs/qbraid/FINAL_QBRAID_EVALUATION.md',
    },
  ];
}
