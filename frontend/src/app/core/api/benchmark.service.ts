import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable, map } from 'rxjs';
import { environment } from '../../../environments/environment';

@Injectable({ providedIn: 'root' })
export class BenchmarkService {
  constructor(private http: HttpClient) {}

  list(): Observable<string[]> {
    return this.http
      .get<{ benchmarkIds: string[] }>(`${environment.apiBaseUrl}/benchmarks`)
      .pipe(map((res) => res.benchmarkIds));
  }
}
