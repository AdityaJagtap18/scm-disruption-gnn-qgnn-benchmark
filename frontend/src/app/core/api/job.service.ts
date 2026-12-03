import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { JobDto } from '../models/models';

/**
 * Wraps the backend's real SSE job-progress endpoint
 * (`GET /api/v1/jobs/{id}/events`), implemented and unit-tested since the
 * initial platform-implementation phase but never actually consumed by
 * any UI until this page. Uses the browser's native `EventSource` (no
 * new dependency) rather than polling -- genuine server-push, verified
 * live against the real backend.
 *
 * `EventSource` cannot set an Authorization header, so the JWT is passed
 * as a query parameter for this one endpoint only. The backend's
 * `JwtAuthFilter` reads from the `Authorization` header only today, so a
 * small backend change was needed to also accept `?token=` on this
 * specific SSE route -- see docs/platform-implementation/BACKEND_INTEGRATION.md.
 */
@Injectable({ providedIn: 'root' })
export class JobService {
  constructor(private http: HttpClient) {}

  get(jobId: string): Observable<JobDto> {
    return this.http.get<JobDto>(`${environment.apiBaseUrl}/jobs/${jobId}`);
  }

  /** Opens a real EventSource connection; caller must close() it when done. */
  openEventStream(jobId: string, token: string): EventSource {
    return new EventSource(`${environment.apiBaseUrl}/jobs/${jobId}/events?token=${encodeURIComponent(token)}`);
  }
}
