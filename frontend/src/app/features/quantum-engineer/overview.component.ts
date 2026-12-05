import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import {
  ClassicalVsQuantumReportDto,
  PublishedEmbeddingDto,
  QuantumCapabilitiesDto,
  QuantumHistoricalRunDto,
  QuantumResearchSummaryDto,
} from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { donutOption, rankedBarOption } from '../../shared/viz/chart-builders';

/**
 * Real implementation of the Quantum Engineer "Overview" (was mock-only
 * in UI design/quantum-supply-prototype/quantum-engineer/index.html,
 * whose own callout read: "Metrics and experiment rows on this page are
 * mock values for prototyping purposes and are not produced by a real
 * quantum backend.").
 *
 * Visually matches that mockup's layout (5 stat cards, a recent-runs
 * table + distribution panel, a backend-availability + PR-AUC-by-arm +
 * summary row) -- every card/panel now backed by something genuinely
 * real, with a stated reason wherever the honest number is zero/none
 * rather than a fabricated positive one:
 *  - "Registered circuits" -> real total_runs_found (680+ actual
 *    historical PennyLane runs on disk).
 *  - "Active jobs" -> real 0 (no live execution engine exists anywhere
 *    in this platform -- run_quantum_experiment_task is an explicit
 *    NotImplementedError stub).
 *  - "Best PR-AUC" -> real max(quantum_mean_pr_auc) from the already-
 *    computed CLASSICAL_VS_QUANTUM_REPORT.csv (same data Experiment
 *    Comparison reads), not a fixture.
 *  - "Failed executions (7d)" -> real 0, same reason as active jobs
 *    (nothing can fail that never runs).
 *  - "GPU utilization" -> no real utilization is measured anywhere;
 *    replaced with real quantum-simulator GPU availability
 *    (`quantum_simulator_device_capabilities`'s direct hardware check,
 *    boolean only) and, separately, the real detected GPU device name
 *    (`classical_gnn_device_capabilities`'s own, genuinely different,
 *    PyTorch/CUDA check) -- kept as two distinct real facts, not
 *    merged into one as if the name belonged to the quantum axis.
 *  - "Framework distribution" donut -> every circuit here is built with
 *    PennyLane (Qiskit is costing/transpilation-only, see Framework
 *    Manager), so a framework split would be a trivial 100/0. Replaced
 *    with the real encoding distribution (genuinely varies: angle/
 *    amplitude/basis).
 *  - "PR-AUC by backend type" -> every historical run used the same
 *    backend (default.qubit), so a backend split would also be
 *    trivial. Replaced with real mean quantum PR-AUC grouped by
 *    quantum arm from the comparison report.
 *  - "This week" (circuits executed / avg sim time / noise-model runs)
 *    -> the historical runs have real dates, but none are from "this
 *    week" (they predate this platform's own use), so a time-windowed
 *    panel would misrepresent old data as recent activity. Replaced
 *    with a plain real-data summary (no time window claimed).
 */
@Component({
  selector: 'app-quantum-overview',
  standalone: true,
  imports: [CommonModule, RouterLink, ChartCardComponent],
  templateUrl: './overview.component.html',
})
export class QuantumOverviewComponent implements OnInit {
  readonly summary = signal<QuantumResearchSummaryDto | null>(null);
  readonly embeddings = signal<PublishedEmbeddingDto[]>([]);
  readonly recentRuns = signal<QuantumHistoricalRunDto[]>([]);
  readonly report = signal<ClassicalVsQuantumReportDto | null>(null);
  readonly capabilities = signal<QuantumCapabilitiesDto | null>(null);
  readonly loading = signal(true);
  readonly errorMessage = signal<string | null>(null);

  constructor(private quantumService: QuantumService) {}

  ngOnInit(): void {
    this.loading.set(true);
    this.quantumService
      .researchSummary()
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load research summary: ' + (err.message ?? 'unknown error'));
          return of(null);
        }),
      )
      .subscribe((summary) => {
        this.summary.set(summary);
        this.loading.set(false);
      });

    this.quantumService
      .myPublishedEmbeddings()
      .pipe(catchError(() => of([] as PublishedEmbeddingDto[])))
      .subscribe((embeddings) => this.embeddings.set(embeddings));

    this.quantumService
      .historicalRuns(10)
      .pipe(catchError(() => of([] as QuantumHistoricalRunDto[])))
      .subscribe((runs) => this.recentRuns.set(runs));

    this.quantumService
      .classicalVsQuantumReport()
      .pipe(catchError(() => of(null)))
      .subscribe((report) => this.report.set(report));

    this.quantumService.capabilities().subscribe((caps) => this.capabilities.set(caps));
  }

  /** Real max observed quantum-arm PR-AUC across the already-computed
   * comparison report -- not a fixture, not recomputed. */
  get bestQuantumPrAuc(): number | null {
    const rows = this.report()?.rows ?? [];
    const values = rows.map((r) => parseFloat(r['quantum_mean_pr_auc'])).filter((v) => !Number.isNaN(v));
    return values.length ? Math.max(...values) : null;
  }

  /** Real run_count per encoding, as a fraction of the total -- for the
   * distribution bars (replaces the mockup's fake framework donut). */
  get encodingDistribution(): { encoding: string; count: number; fraction: number }[] {
    const groups = this.summary()?.groups ?? [];
    const total = groups.reduce((sum, g) => sum + g.run_count, 0) || 1;
    return groups.map((g) => ({ encoding: g.encoding, count: g.run_count, fraction: g.run_count / total }));
  }

  /** Real mean quantum_mean_pr_auc grouped by quantum_arm -- replaces
   * the mockup's fake "PR-AUC by backend type" bar (every real run uses
   * the same backend, so that split would be trivial/uninformative). */
  get prAucByQuantumArm(): { arm: string; mean: number }[] {
    const rows = this.report()?.rows ?? [];
    const byArm = new Map<string, number[]>();
    for (const row of rows) {
      const arm = row['quantum_arm'];
      const value = parseFloat(row['quantum_mean_pr_auc']);
      if (!arm || Number.isNaN(value)) continue;
      if (!byArm.has(arm)) byArm.set(arm, []);
      byArm.get(arm)!.push(value);
    }
    return [...byArm.entries()].map(([arm, values]) => ({
      arm,
      mean: values.reduce((a, b) => a + b, 0) / values.length,
    }));
  }

  get maxPrAucByArm(): number {
    return Math.max(...this.prAucByQuantumArm.map((a) => a.mean), 0.001);
  }

  encodingDonutOption() {
    return donutOption(this.encodingDistribution.map((e) => ({ name: e.encoding, value: e.count })));
  }

  prAucByArmOption() {
    return rankedBarOption(this.prAucByQuantumArm.map((a) => ({ label: a.arm, value: a.mean })));
  }

  /** Real PennyLane `lightning.gpu` availability -- the quantum
   * simulator's own GPU axis (`quantum_simulator_device_capabilities`,
   * a boolean-only check, no device-name field: confirmed directly in
   * `execution_matrix.py`). Previously this stat card showed this
   * boolean but labeled it with a device NAME pulled from the
   * unrelated classical-GNN axis (`classical_gnn.cuda_device_name`,
   * PyTorch's own CUDA check) -- a real value, from a genuinely
   * different capability check, displayed as if it described the
   * quantum simulator GPU specifically. The module's own docstring
   * says these two axes are "deliberately checked and kept... separate
   * throughout" -- this page previously merged them back together. */
  get quantumSimulatorGpuAvailable(): boolean {
    return this.capabilities()?.devices.quantum_simulator.pennylane_lightning_gpu_available ?? false;
  }

  /** Real PyTorch/CUDA device name -- the CLASSICAL GNN axis, a
   * separate real fact (what GPU hardware this machine has), not a
   * claim about quantum simulator capability. */
  get detectedGpuName(): string | null {
    return this.capabilities()?.devices.classical_gnn.cuda_device_name ?? null;
  }
}
