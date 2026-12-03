import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { GenerationRuleDto } from '../models/models';

@Injectable({ providedIn: 'root' })
export class ExplainabilityService {
  constructor(private http: HttpClient) {}

  listRules(): Observable<GenerationRuleDto[]> {
    return this.http.get<GenerationRuleDto[]>(`${environment.apiBaseUrl}/explainability/rules`);
  }

  listRulesForDataset(projectId: string, datasetId: string): Observable<GenerationRuleDto[]> {
    return this.http.get<GenerationRuleDto[]>(
      `${environment.apiBaseUrl}/projects/${projectId}/datasets/${datasetId}/explainability/rules`,
    );
  }
}
