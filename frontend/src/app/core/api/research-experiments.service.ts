import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import {
  ResearchCoverageMatrixDto,
  ResearchExperimentMetadataDto,
  ResearchMultiSeedSummaryDto,
  ResearchPerSeedValuesDto,
  ResearchSignificanceTableDto,
} from '../models/models';

/**
 * Thin client for the Data Scientist "Multi-Seed Experiment Analysis"
 * backend surface — a real pass-through to already-completed GNN/QGNN
 * research artifacts on disk (see ResearchExperimentsController /
 * research_experiments_adapter.py). No new experiments are run here.
 */
@Injectable({ providedIn: 'root' })
export class ResearchExperimentsService {
  constructor(private http: HttpClient) {}

  coverage(): Observable<ResearchCoverageMatrixDto> {
    return this.http.get<ResearchCoverageMatrixDto>(`${environment.apiBaseUrl}/data-scientist/research/coverage`);
  }

  summary(architecture: string, configuration: string, metric = 'pr_auc'): Observable<ResearchMultiSeedSummaryDto> {
    return this.http.get<ResearchMultiSeedSummaryDto>(`${environment.apiBaseUrl}/data-scientist/research/summary`, {
      params: { architecture, configuration, metric },
    });
  }

  seeds(architecture: string, configuration: string, metric = 'pr_auc'): Observable<ResearchPerSeedValuesDto> {
    return this.http.get<ResearchPerSeedValuesDto>(`${environment.apiBaseUrl}/data-scientist/research/seeds`, {
      params: { architecture, configuration, metric },
    });
  }

  metadata(architecture: string, configuration: string, seed: number): Observable<ResearchExperimentMetadataDto> {
    return this.http.get<ResearchExperimentMetadataDto>(`${environment.apiBaseUrl}/data-scientist/research/metadata`, {
      params: { architecture, configuration, seed },
    });
  }

  significance(): Observable<ResearchSignificanceTableDto> {
    return this.http.get<ResearchSignificanceTableDto>(`${environment.apiBaseUrl}/data-scientist/research/significance`);
  }
}
