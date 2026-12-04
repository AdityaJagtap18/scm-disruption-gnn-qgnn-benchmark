import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { ProjectDto, ProjectMemberDto } from '../models/models';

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

  listMembers(projectId: string): Observable<ProjectMemberDto[]> {
    return this.http.get<ProjectMemberDto[]>(`${environment.apiBaseUrl}/projects/${projectId}/members`);
  }

  addMember(projectId: string, email: string, role: string): Observable<ProjectMemberDto> {
    return this.http.post<ProjectMemberDto>(`${environment.apiBaseUrl}/projects/${projectId}/members`, { email, role });
  }

  removeMember(projectId: string, userId: string): Observable<void> {
    return this.http.delete<void>(`${environment.apiBaseUrl}/projects/${projectId}/members/${userId}`);
  }
}
