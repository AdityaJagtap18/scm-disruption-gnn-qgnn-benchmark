import { CommonModule } from '@angular/common';
import { Component, OnInit, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { catchError, of } from 'rxjs';
import { QuantumService } from '../../core/api/quantum.service';
import { PublishedEmbeddingDto, QuantumResearchSummaryDto } from '../../core/models/models';

/**
 * Real implementation of the Quantum Engineer "Overview" (was mock-only
 * in UI design/quantum-supply-prototype/quantum-engineer/index.html).
 * Real aggregate stats from `quantum_research_adapter.py`'s read of 680
 * actual historical PennyLane circuit training runs on disk, plus the
 * real count of embeddings this user has actually published from the
 * Data Scientist workspace. No live quantum execution happens anywhere
 * in this platform (CUDA-Q and qBraid were both evaluated and rejected
 * -- see QUANTUM_ENGINEER_STATUS.md) -- stated here, not hidden.
 */
@Component({
  selector: 'app-quantum-overview',
  standalone: true,
  imports: [CommonModule, RouterLink],
  templateUrl: './overview.component.html',
})
export class QuantumOverviewComponent implements OnInit {
  readonly summary = signal<QuantumResearchSummaryDto | null>(null);
  readonly embeddings = signal<PublishedEmbeddingDto[]>([]);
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
  }
}
