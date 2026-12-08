import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { ArtifactFileDto, CsvPreviewDto, DatasetVersionDto, GenerateDatasetRequest } from '../models/models';

@Injectable({ providedIn: 'root' })
export class DatasetService {
  constructor(private http: HttpClient) {}

  list(projectId: string): Observable<DatasetVersionDto[]> {
    return this.http.get<DatasetVersionDto[]>(`${environment.apiBaseUrl}/projects/${projectId}/datasets`);
  }

  generate(projectId: string, request: GenerateDatasetRequest): Observable<DatasetVersionDto> {
    return this.http.post<DatasetVersionDto>(`${environment.apiBaseUrl}/projects/${projectId}/datasets/generate`, request);
  }

  listFiles(projectId: string, datasetId: string): Observable<ArtifactFileDto[]> {
    return this.http.get<ArtifactFileDto[]>(
      `${environment.apiBaseUrl}/projects/${projectId}/datasets/${datasetId}/files`,
    );
  }

  previewFile(projectId: string, datasetId: string, path: string, limit = 50): Observable<CsvPreviewDto> {
    return this.http.get<CsvPreviewDto>(
      `${environment.apiBaseUrl}/projects/${projectId}/datasets/${datasetId}/files/preview`,
      { params: { path, limit } },
    );
  }

  promoteToBenchmark(projectId: string, datasetId: string): Observable<DatasetVersionDto> {
    return this.http.post<DatasetVersionDto>(
      `${environment.apiBaseUrl}/projects/${projectId}/datasets/${datasetId}/promote-to-benchmark`,
      {},
    );
  }
}
