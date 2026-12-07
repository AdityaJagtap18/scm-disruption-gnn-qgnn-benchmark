import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { QuantumCapabilitiesDto } from '../../core/models/models';

interface FrameworkStatus {
  name: string;
  status: 'in_use' | 'limited_use' | 'evaluated_rejected';
  statusLabel: string;
  description: string;
  evidence: string;
  supports: string[];
  lacks: string[];
}

/**
 * Real implementation of "Framework & Backend Manager" (was a
 * clickable fw-card grid with fake "Connected"/"Degraded" badges, a
 * fake backend table with fake queue/cost columns and a fake "Select"
 * action, and an "Execution Settings" tab with fake connection
 * statuses explicitly labeled "mock values" in the prototype's own
 * HTML comments).
 *
 * HONEST SCOPE: there is nothing to "connect" to as an active backend
 * -- no live execution exists anywhere in this platform (see Execution
 * Manager). The mockup's "Execution Settings" tab (fake per-framework
 * "Online"/"Degraded" connection badges) is dropped entirely, not kept
 * as decoration -- there is no real live connection check behind it.
 * The "Target backend" picker below IS real but is explicitly labeled
 * a selector scaffold: its options come from a real importlib-checked
 * registry (execution_backend_targets, shared with
 * run_quantum_experiment_task's `backend` kwarg), but picking one does
 * not run anything, since no live execution engine exists yet.
 * Frameworks are
 * real status sourced from real evaluation documents already on disk
 * (unchanged from before, now shown as a feature-checklist card
 * matching the mockup's visual style). Backends is NEW: a real,
 * directly-checked device-capability table (same `capabilities()` call
 * Overview/Circuit Designer already use) instead of a fixture with
 * fake queue/cost columns -- no queue or cost column is shown, because
 * nothing here is ever queued or billed.
 */
@Component({
  selector: 'app-framework-backend-manager',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './framework-backend-manager.component.html',
})
export class FrameworkBackendManagerComponent implements OnInit {
  readonly activeTab = signal<'frameworks' | 'backends'>('frameworks');
  readonly capabilities = signal<QuantumCapabilitiesDto | null>(null);
  /** Selector scaffold only — see execution_backend_targets' own note and
   * run_quantum_experiment_task's `backend` kwarg. Picking a value here
   * does not execute anything; it only demonstrates which backend key
   * a caller would pass once a live execution engine exists. */
  readonly selectedBackendKey = signal<string>('pennylane_default');

  readonly frameworks: FrameworkStatus[] = [
    {
      name: 'PennyLane (default.qubit)',
      status: 'in_use',
      statusLabel: 'In real use',
      description: 'Trains the real QGNN-v4 hybrid heads via PyTorch autograd (diff_method="backprop") and backs every circuit-metrics call on this workspace.',
      evidence: 'src/scm_dataset/modeling/quantum/, quantum_encoding/',
      supports: ['Autograd training (diff_method="backprop")', 'Device-level circuit introspection (qml.specs)', 'Backs every real circuit call in this workspace'],
      lacks: ['Qiskit-level transpilation / hardware gate routing'],
    },
    {
      name: 'Qiskit + Qiskit-Aer',
      status: 'limited_use',
      statusLabel: 'Real, costing/transpilation only',
      description: 'Used for real circuit transpilation and resource costing (this workspace\'s Circuit Optimization page) — never for training. qiskit-aer-gpu is not installed.',
      evidence: 'src/scm_dataset/modeling/quantum_encoding/transpilation.py',
      supports: ['Real transpilation at optimization levels 0–3', 'Real gate-count / depth / two-qubit-gate costing'],
      lacks: ['Training (never used for the QGNN heads)', 'GPU acceleration (qiskit-aer-gpu not installed)'],
    },
    {
      name: 'CUDA-Q',
      status: 'evaluated_rejected',
      statusLabel: 'Evaluated — not adopted',
      description: 'Not installed. Assessment concluded no GPU-accelerated advantage at this project\'s circuit scale (4–12 qubits). Recommendation: do not adopt.',
      evidence: 'docs/results/PHASE_14_CUDAQ_TECHNOLOGY_ASSESSMENT.md',
      supports: [],
      lacks: ['Not installed', 'No GPU advantage found at this project\'s circuit scale'],
    },
    {
      name: 'qBraid',
      status: 'evaluated_rejected',
      statusLabel: 'Evaluated — not adopted',
      description: 'Not installed. Circuits DID run correctly on qBraid\'s free cloud simulator in a one-off validation (Phases A–F), but real network/queueing overhead (4–24s/circuit) overwhelms this project\'s tiny, training-loop-heavy workload. Recommendation: do not migrate.',
      evidence: 'docs/qbraid/FINAL_QBRAID_EVALUATION.md',
      supports: ['Circuits ran correctly on its free cloud simulator (one-off validation)'],
      lacks: ['Not installed', 'Real network/queue overhead (4–24s/circuit) too high for this workload'],
    },
  ];

  constructor(private quantumService: QuantumService) {}

  ngOnInit(): void {
    this.quantumService
      .capabilities()
      .pipe(catchError(() => of(null)))
      .subscribe((caps) => this.capabilities.set(caps));
  }

  /** Real qubit-count range actually used by this project's encodings
   * (from the same live capabilities schema Overview reads), not a
   * fixed hardware limit -- there is no real max-qubits ceiling to
   * report since every backend here is a local simulator. */
  get qubitRangeUsed(): string {
    const encodings = this.capabilities()?.encodings ?? [];
    if (!encodings.length) return '—';
    const counts = encodings.map((e) => e.n_qubits);
    const min = Math.min(...counts), max = Math.max(...counts);
    return min === max ? `${min}` : `${min}–${max}`;
  }

  get selectedBackendTarget() {
    return this.capabilities()?.execution_backend_targets?.find((t) => t.key === this.selectedBackendKey()) ?? null;
  }
}
