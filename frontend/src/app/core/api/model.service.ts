import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { ModelDto, PredictSupplierRiskDto, SupplierExplanationDto, TrainModelRequest } from '../models/models';

@Injectable({ providedIn: 'root' })
export class ModelService {
  constructor(private http: HttpClient) {}

  list(projectId: string): Observable<ModelDto[]> {
    return this.http.get<ModelDto[]>(`${environment.apiBaseUrl}/projects/${projectId}/models`);
  }

  train(projectId: string, request: TrainModelRequest): Observable<ModelDto> {
    return this.http.post<ModelDto>(`${environment.apiBaseUrl}/projects/${projectId}/models/train`, request);
  }

  promote(projectId: string, modelId: string): Observable<ModelDto> {
    return this.http.post<ModelDto>(`${environment.apiBaseUrl}/projects/${projectId}/models/${modelId}/promote`, {});
  }

  rollback(projectId: string, modelId: string): Observable<ModelDto> {
    return this.http.post<ModelDto>(`${environment.apiBaseUrl}/projects/${projectId}/models/${modelId}/rollback`, {});
  }

  archive(projectId: string, modelId: string): Observable<ModelDto> {
    return this.http.post<ModelDto>(`${environment.apiBaseUrl}/projects/${projectId}/models/${modelId}/archive`, {});
  }

  publishEmbeddings(projectId: string, modelId: string): Observable<ModelDto> {
    return this.http.post<ModelDto>(`${environment.apiBaseUrl}/projects/${projectId}/models/${modelId}/publish-embeddings`, {});
  }

  explain(projectId: string, modelId: string, supplierId: string): Observable<SupplierExplanationDto> {
    return this.http.get<SupplierExplanationDto>(
      `${environment.apiBaseUrl}/projects/${projectId}/models/${modelId}/explain`,
      { params: { supplierId } },
    );
  }

  predictRisk(projectId: string, modelId: string): Observable<PredictSupplierRiskDto> {
    return this.http.get<PredictSupplierRiskDto>(
      `${environment.apiBaseUrl}/projects/${projectId}/models/${modelId}/predict-risk`,
    );
  }
}
