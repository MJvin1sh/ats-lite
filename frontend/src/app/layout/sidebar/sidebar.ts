import { Component, inject, signal } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';
import { ApiService } from '../../services/api';

@Component({
  selector: 'app-sidebar',
  imports: [RouterLink, RouterLinkActive],
  templateUrl: './sidebar.html',
  styleUrl: './sidebar.scss',
})
export class Sidebar {
  private api = inject(ApiService);
  syncing = signal(false);
  syncMsg = signal('');

  nav: { path: string; icon: string; label: string; badge?: number | null; locked?: boolean }[] = [
    { path: '/dashboard',      icon: 'pi-home',      label: 'Dashboard' },
    { path: '/jobs',           icon: 'pi-briefcase', label: 'Job Postings', badge: null },
    { path: '/applications',   icon: 'pi-list',      label: 'Applications' },
    { path: '/resume-builder', icon: 'pi-lock',      label: 'Resume Builder', locked: true },
  ];

  sync() {
    if (this.syncing()) return;
    this.syncing.set(true);
    this.syncMsg.set('');
    this.api.syncJobs().subscribe({
      next: (res) => {
        this.syncing.set(false);
        this.syncMsg.set(`+${res.new} new jobs`);
        setTimeout(() => this.syncMsg.set(''), 4000);
      },
      error: () => {
        this.syncing.set(false);
        this.syncMsg.set('Sync failed');
      }
    });
  }
}
