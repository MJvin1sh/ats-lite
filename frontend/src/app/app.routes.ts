import { Routes } from '@angular/router';

export const routes: Routes = [
  { path: '', redirectTo: 'dashboard', pathMatch: 'full' },
  {
    path: 'dashboard',
    loadComponent: () => import('./pages/dashboard/dashboard').then(m => m.Dashboard),
  },
  {
    path: 'jobs',
    loadComponent: () => import('./pages/job-postings/job-postings').then(m => m.JobPostings),
  },
  {
    path: 'applications',
    loadComponent: () => import('./pages/applications/applications').then(m => m.Applications),
  },
  {
    path: 'resume-builder',
    loadComponent: () => import('./pages/resume-builder/resume-builder').then(m => m.ResumeBuilder),
  },
];
