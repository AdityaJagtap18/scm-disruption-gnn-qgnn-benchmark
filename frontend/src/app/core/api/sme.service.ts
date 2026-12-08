import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import {
  InventorySummaryDto,
  NetworkSummaryDto,
  PlantsLogisticsSummaryDto,
  ProcurementSummaryDto,
  RegionSummaryDto,
  SupplierSummaryDto,
} from '../models/models';

@Injectable({ providedIn: 'root' })
export class SmeService {
  constructor(private http: HttpClient) {}

  private datasetBase(projectId: string, datasetId: string): string {
    return `${environment.apiBaseUrl}/projects/${projectId}/datasets/${datasetId}/sme`;
  }

  regionSummary(projectId: string, datasetId: string): Observable<RegionSummaryDto> {
    return this.http.get<RegionSummaryDto>(`${this.datasetBase(projectId, datasetId)}/region-summary`);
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
