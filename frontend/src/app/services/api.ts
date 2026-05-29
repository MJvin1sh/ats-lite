import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable, Subject } from 'rxjs';
import { map } from 'rxjs/operators';

export interface Job {
  id: number;
  title: string;
  company: string;
  location: string | null;
  url: string;
  source: string | null;
  salary: string | null;
  description: string | null;
  posted_date: string | null;
  visa_sponsor: boolean;
  fetched_at: string | null;
  is_new: boolean;
}

export interface Application {
  id: number;
  job_id: number | null;
  company: string;
  title: string;
  location: string | null;
  url: string | null;
  status: string;
  resume_version: string | null;
  notes: string | null;
  applied_date: string | null;
  last_updated: string | null;
}

export interface Stats {
  total_jobs: number;
  new_jobs: number;
  applications: Record<string, number>;
  total_applications: number;
}

@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);
  private base = 'http://localhost:8000';

  readonly applicationsChanged$ = new Subject<void>();

  getJobs(filters: { source?: string; location?: string; visa_only?: boolean; search?: string } = {}): Observable<Job[]> {
    let params = new HttpParams();
    if (filters.source) params = params.set('source', filters.source);
    if (filters.location) params = params.set('location', filters.location);
    if (filters.visa_only) params = params.set('visa_only', 'true');
    if (filters.search) params = params.set('search', filters.search);
    return this.http.get<Job[]>(`${this.base}/jobs/`, { params });
  }

  getJob(id: number): Observable<Job> {
    return this.http.get<Job>(`${this.base}/jobs/${id}`);
  }

  getNewJobCount(): Observable<number> {
    return this.http.get<{ count: number }>(`${this.base}/jobs/new-count`).pipe(
      map(r => r.count)
    );
  }

  syncJobs(): Observable<{ synced: number; new: number }> {
    return this.http.post<{ synced: number; new: number }>(`${this.base}/jobs/sync`, {});
  }

  getJobDescription(id: number): Observable<string> {
    return this.http.get<{ description: string }>(`${this.base}/jobs/${id}/description`).pipe(
      map(r => r.description)
    );
  }

  markSeen(id: number): Observable<void> {
    return this.http.patch<void>(`${this.base}/jobs/${id}/seen`, {});
  }

  getApplications(): Observable<Application[]> {
    return this.http.get<Application[]>(`${this.base}/applications/`);
  }

  createApplication(data: Partial<Application>): Observable<Application> {
    return this.http.post<Application>(`${this.base}/applications/`, data).pipe(
      map(r => { this.applicationsChanged$.next(); return r; })
    );
  }

  updateApplication(id: number, data: Partial<Application>): Observable<Application> {
    return this.http.patch<Application>(`${this.base}/applications/${id}`, data).pipe(
      map(r => { this.applicationsChanged$.next(); return r; })
    );
  }

  deleteApplication(id: number): Observable<void> {
    return this.http.delete<void>(`${this.base}/applications/${id}`).pipe(
      map(r => { this.applicationsChanged$.next(); return r as void; })
    );
  }

  getStats(): Observable<Stats> {
    return this.http.get<Stats>(`${this.base}/applications/stats/summary`);
  }
}
