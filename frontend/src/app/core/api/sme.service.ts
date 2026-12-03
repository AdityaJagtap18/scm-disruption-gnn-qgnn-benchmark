import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable, map } from 'rxjs';
import { environment } from '../../../environments/environment';
import { RegionalRiskRow } from '../models/models';

@Injectable({ providedIn: 'root' })
export class SmeService {
  constructor(private http: HttpClient) {}

  regionalRisk(): Observable<RegionalRiskRow[]> {
    return this.http
      .get<{ regions: RegionalRiskRow[] }>(`${environment.apiBaseUrl}/sme/regional-risk`)
      .pipe(map((res) => res.regions));
  }
}
