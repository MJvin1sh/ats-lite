import { Component, inject, OnInit, OnDestroy, signal, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Subscription } from 'rxjs';
import { ApiService, Stats, Application } from '../../services/api';

@Component({
  selector: 'app-dashboard',
  imports: [CommonModule],
  templateUrl: './dashboard.html',
  styleUrl: './dashboard.scss',
})
export class Dashboard implements OnInit, OnDestroy {
  private api = inject(ApiService);

  stats = signal<Stats | null>(null);
  applications = signal<Application[]>([]);
  newJobCount = signal<number>(0);
  lastSynced = signal<string>('');
  syncing = signal(false);
  syncMsg = signal('');
  private sub = new Subscription();

  pipeline = [
    { status: 'New',       label: 'NEW',       color: '#94a3b8'  },
    { status: 'Interested',label: 'INTERESTED', color: 'brand'   },
    { status: 'Applied',   label: 'APPLIED',   color: '#22c55e'  },
    { status: 'Interview', label: 'INTERVIEW',  color: '#f59e0b' },
    { status: 'Offer',     label: 'OFFER',      color: '#a855f7' },
    { status: 'Rejected',  label: 'REJECTED',   color: '#ef4444' },
  ];

  brand() { return getComputedStyle(document.documentElement).getPropertyValue('--brand').trim() || '#6366f1'; }

  resolveColor(c: string) { return c === 'brand' ? this.brand() : c; }

  responseRate = computed(() => {
    const s = this.stats();
    if (!s || !s.total_applications) return 0;
    const interviews = (s.applications['Interview'] ?? 0) + (s.applications['Offer'] ?? 0);
    return Math.round((interviews / s.total_applications) * 100);
  });

  ngOnInit() {
    this.loadData();
    this.sub.add(
      this.api.applicationsChanged$.subscribe(() => this.loadData())
    );
  }

  ngOnDestroy() { this.sub.unsubscribe(); }

  private loadData() {
    this.api.getStats().subscribe(s => this.stats.set(s));
    this.api.getApplications().subscribe(apps => this.applications.set(apps));
    this.api.getNewJobCount().subscribe(n => this.newJobCount.set(n));
    const t = new Date();
    this.lastSynced.set(t.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }));
  }

  appsByStatus(status: string): Application[] {
    return this.applications().filter(a => a.status === status);
  }

  statusClass(status: string): string {
    const map: Record<string, string> = {
      Interested: 'badge-interested',
      Applied:    'badge-applied',
      Interview:  'badge-interview',
      Offer:      'badge-offer',
      Rejected:   'badge-rejected',
      New:        'badge-new',
    };
    return map[status] ?? 'badge-interested';
  }

  pipelineColor(status: string): string {
    return this.pipeline.find(p => p.status === status)?.color ?? '#94a3b8';
  }

  timeAgo(dateStr: string | null): string {
    if (!dateStr) return '';
    const diff = Date.now() - new Date(dateStr).getTime();
    const h = Math.floor(diff / 3600000);
    const d = Math.floor(diff / 86400000);
    if (h < 1) return 'just now';
    if (h < 24) return `${h}h ago`;
    return `${d}d ago`;
  }

  recentActivity = computed(() =>
    this.applications()
      .filter(a => a.last_updated)
      .sort((a, b) => new Date(b.last_updated!).getTime() - new Date(a.last_updated!).getTime())
      .slice(0, 5)
  );

  sync() {
    if (this.syncing()) return;
    this.syncing.set(true);
    this.syncMsg.set('');
    this.api.syncJobs().subscribe({
      next: (res) => {
        this.syncing.set(false);
        const t = new Date();
        this.lastSynced.set(t.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }));
        this.syncMsg.set(`+${res.new} new jobs`);
        this.api.getNewJobCount().subscribe(n => this.newJobCount.set(n));
        this.api.getStats().subscribe(s => this.stats.set(s));
        setTimeout(() => this.syncMsg.set(''), 4000);
      },
      error: () => { this.syncing.set(false); this.syncMsg.set('Sync failed'); },
    });
  }

  activityDot(status: string): string {
    const map: Record<string, string> = {
      Offer: '#a855f7', Interview: '#f59e0b', Applied: 'brand',
      Rejected: '#ef4444', Interested: 'brand',
    };
    return this.resolveColor(map[status] ?? 'brand');
  }
}
