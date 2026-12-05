import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { SeedComparisonGroupDto, SeedComparisonReportDto } from '../../core/models/models';
import { ChartCardComponent } from '../../shared/viz/chart-card.component';
import { boxplotOption, computeBoxplotStats, rankedBarOption } from '../../shared/viz/chart-builders';

const ARM_LABELS: Record<string, string> = {
  classical_full: 'Classical (full model)',
  matched_classical: 'Classical (parameter-matched)',
  amplitude_quantum: 'Quantum-hybrid (amplitude encoding)',
  angle_quantum: 'Quantum-hybrid (angle encoding)',
};

const ENCODER_LABELS: Record<string, string> = {
  hetero_graphsage: 'GraphSAGE',
  gat: 'GAT',
  gcn: 'GCN',
};

interface EncoderGroup {
  encoder: string;
  label: string;
  arms: SeedComparisonGroupDto[];
}

/**
 * Real implementation of "Seed Study" -- the n=30-seed (seeds 42-71)
 * classical-vs-quantum-hybrid comparison, the same real research
 * methodology used for this project's own results
 * (`scripts/run_stage2_statistical_analysis.py` /
 * `docs/results/qgnn_research_validation/CLASSICAL_VS_QUANTUM_REPORT.csv`).
 *
 * This is read-only: there is no live circuit-training engine anywhere
 * in this platform (confirmed in Execution Manager), so "running the
 * test" here means inspecting the real, already-completed 30-seed
 * results -- per-seed test PR-AUC for every (encoder, arm) pairing,
 * read straight from `experiments/qgnn_research_validation/
 * stage1_statistical_validation/per_seed_metrics.csv` via
 * `quantum_research_adapter.get_seed_level_comparison()`. Nothing here
 * is recomputed, estimated or simulated; the box plot's quartiles are
 * real quantiles of the real 30 values per arm, and "mean PR-AUC" is a
 * plain average of those same values.
 */
@Component({
  selector: 'app-seed-study',
  standalone: true,
  imports: [CommonModule, ChartCardComponent],
  templateUrl: './seed-study.component.html',
})
export class SeedStudyComponent implements OnInit {
  readonly loading = signal(true);
  readonly errorMessage = signal<string | null>(null);
  readonly groups = signal<SeedComparisonGroupDto[]>([]);
  readonly sourcePath = signal<string | null>(null);

  constructor(private quantumService: QuantumService) {}

  ngOnInit(): void {
    this.quantumService
      .seedComparison()
      .pipe(
        catchError((err) => {
          this.errorMessage.set('Could not load seed-level comparison: ' + (err.message ?? 'unknown error'));
          return of({ groups: [] } as SeedComparisonReportDto);
        }),
      )
      .subscribe((report) => {
        this.groups.set(report.groups ?? []);
        this.sourcePath.set(report.source_path ?? null);
        this.loading.set(false);
      });
  }

  armLabel(arm: string): string {
    return ARM_LABELS[arm] ?? arm;
  }

  get encoderGroups(): EncoderGroup[] {
    const byEncoder = new Map<string, SeedComparisonGroupDto[]>();
    for (const g of this.groups()) {
      const list = byEncoder.get(g.encoder) ?? [];
      list.push(g);
      byEncoder.set(g.encoder, list);
    }
    return [...byEncoder.entries()].map(([encoder, arms]) => ({
      encoder,
      label: ENCODER_LABELS[encoder] ?? encoder,
      arms,
    }));
  }

  boxplotOptionFor(arms: SeedComparisonGroupDto[]) {
    const categories = arms.map((a) => this.armLabel(a.arm));
    const boxData = arms.map((a) => computeBoxplotStats(a.pr_auc_values));
    return boxplotOption(categories, boxData);
  }

  meanBarOptionFor(arms: SeedComparisonGroupDto[]) {
    return rankedBarOption(
      arms.map((a) => ({ label: this.armLabel(a.arm), value: a.mean_pr_auc ?? 0 })),
      { highlightTop: true },
    );
  }
}
