import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable, map } from 'rxjs';
import { environment } from '../../../environments/environment';
import {
  InventorySummaryDto,
  NetworkSummaryDto,
  PlantsLogisticsSummaryDto,
  ProcurementSummaryDto,
  RegionalRiskRow,
  SupplierSummaryDto,
} from '../models/models';

@Injectable({ providedIn: 'root' })
export class SmeService {
  constructor(private http: HttpClient) {}

  regionalRisk(): Observable<RegionalRiskRow[]> {
    return this.http
      .get<{ regions: RegionalRiskRow[] }>(`${environment.apiBaseUrl}/sme/regional-risk`)
      .pipe(map((res) => res.regions));
  }

  private datasetBase(projectId: string, datasetId: string): string {
    return `${environment.apiBaseUrl}/projects/${projectId}/datasets/${datasetId}/sme`;
  }

  supplierSummary(projectId: string, datasetId: string): Observable<SupplierSummaryDto> {
    return this.http.get<SupplierSummaryDto>(`${this.datasetBase(projectId, datasetId)}/supplier-summary`);
  }

  networkSummary(projectId: string, datasetId: string): Observable<NetworkSummaryDto> {
    return this.http.get<NetworkSummaryDto>(`${this.datasetBase(projectId, datasetId)}/network-summary`);
  }

  inventorySummary(projectId: string, datasetId: string): Observable<InventorySummaryDto> {
    return this.http.get<InventorySummaryDto>(`${this.datasetBase(projectId, datasetId)}/inventory-summary`);
  }

  plantsLogisticsSummary(projectId: string, datasetId: string): Observable<PlantsLogisticsSummaryDto> {
    return this.http.get<PlantsLogisticsSummaryDto>(`${this.datasetBase(projectId, datasetId)}/plants-logistics-summary`);
  }

  procurementSummary(projectId: string, datasetId: string): Observable<ProcurementSummaryDto> {
    return this.http.get<ProcurementSummaryDto>(`${this.datasetBase(projectId, datasetId)}/procurement-summary`);
  }
}
