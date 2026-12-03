import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import {
  CircuitMetricsDto,
  ClassicalVsQuantumReportDto,
  EmbeddingProjectionDto,
  PublishedEmbeddingDto,
  QuantumHistoricalRunDto,
  QuantumResearchSummaryDto,
  TranspileComparisonDto,
} from '../models/models';

@Injectable({ providedIn: 'root' })
export class QuantumService {
  constructor(private http: HttpClient) {}

  circuitMetrics(encodingType: string, nLayers: number, ansatz: string): Observable<CircuitMetricsDto> {
    return this.http.post<CircuitMetricsDto>(`${environment.apiBaseUrl}/quantum/circuit-metrics`, {
      encodingType,
      nLayers,
      ansatz,
    });
  }

  transpile(encodingType: string, optimizationLevel: number): Observable<TranspileComparisonDto> {
    return this.http.post<TranspileComparisonDto>(`${environment.apiBaseUrl}/quantum/transpile`, {
      encodingType,
      optimizationLevel,
    });
  }

  researchSummary(): Observable<QuantumResearchSummaryDto> {
    return this.http.get<QuantumResearchSummaryDto>(`${environment.apiBaseUrl}/quantum/research-summary`);
  }

  historicalRuns(limit = 200): Observable<QuantumHistoricalRunDto[]> {
    return this.http.get<QuantumHistoricalRunDto[]>(`${environment.apiBaseUrl}/quantum/historical-runs`, {
      params: { limit },
    });
  }

  classicalVsQuantumReport(): Observable<ClassicalVsQuantumReportDto> {
    return this.http.get<ClassicalVsQuantumReportDto>(`${environment.apiBaseUrl}/quantum/classical-vs-quantum-report`);
  }

  myPublishedEmbeddings(): Observable<PublishedEmbeddingDto[]> {
    return this.http.get<PublishedEmbeddingDto[]>(`${environment.apiBaseUrl}/quantum/embeddings`);
  }

  projectEmbeddings(modelId: string): Observable<EmbeddingProjectionDto> {
    return this.http.post<EmbeddingProjectionDto>(`${environment.apiBaseUrl}/quantum/embeddings/${modelId}/project`, {});
  }
}
