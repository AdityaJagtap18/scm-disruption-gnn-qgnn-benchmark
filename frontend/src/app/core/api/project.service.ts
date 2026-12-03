import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { ProjectDto } from '../models/models';

@Injectable({ providedIn: 'root' })
export class ProjectService {
  constructor(private http: HttpClient) {}

  list(): Observable<ProjectDto[]> {
    return this.http.get<ProjectDto[]>(`${environment.apiBaseUrl}/projects`);
  }

  create(name: string, description?: string): Observable<ProjectDto> {
    return this.http.post<ProjectDto>(`${environment.apiBaseUrl}/projects`, { name, description });
  }

  get(id: string): Observable<ProjectDto> {
    return this.http.get<ProjectDto>(`${environment.apiBaseUrl}/projects/${id}`);
  }
}
