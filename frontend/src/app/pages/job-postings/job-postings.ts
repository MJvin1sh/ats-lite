import { Component, inject, OnInit, signal, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';
import { ApiService, Job, Application } from '../../services/api';

const STATUSES = ['Interested', 'Applied', 'Interview', 'Offer', 'Rejected'];

const SOURCE_META: Record<string, { color: string; bg: string; logo: string }> = {
  LinkedIn: {
    color: '#0a66c2',
    bg: 'rgba(10,102,194,0.08)',
    logo: `<svg viewBox="0 0 448 512" fill="#0a66c2" xmlns="http://www.w3.org/2000/svg"><path d="M416 32L31.9 32C14.3 32 0 46.5 0 64.3L0 447.7C0 465.5 14.3 480 31.9 480L416 480c17.6 0 32-14.5 32-32.3l0-383.4C448 46.5 433.6 32 416 32zM135.4 416l-66.4 0 0-213.8 66.5 0 0 213.8-.1 0zM102.2 96a38.5 38.5 0 1 1 0 77 38.5 38.5 0 1 1 0-77zM384.3 416l-66.4 0 0-104c0-24.8-.5-56.7-34.5-56.7-34.6 0-39.9 27-39.9 54.9l0 105.8-66.4 0 0-213.8 63.7 0 0 29.2 .9 0c8.9-16.8 30.6-34.5 62.9-34.5 67.2 0 79.7 44.3 79.7 101.9l0 117.2z"/></svg>`,
  },
  Glassdoor: {
    color: '#00a162',
    bg: 'rgba(0,161,98,0.08)',
    logo: `<svg viewBox="0 0 24 24" fill="#00a162" xmlns="http://www.w3.org/2000/svg"><path d="M14.1093.0006c-.0749-.0074-.1348.0522-.1348.127v3.451c0 .0673.0537.1194.121.127 2.619.172 4.6092.9501 4.6092 3.6814H13.086a.1343.1343 0 0 0-.1348.1347v8.9644c0 .0748.06.1347.1348.1347h10.0034c.0748 0 .1347-.0599.1347-.1347V7.342c0-2.2374-.7996-4.0558-2.4159-5.3279C19.3191.8469 17.0874.1428 14.1093.0006ZM.9107 7.387a.1342.1342 0 0 0-.1347.1347v8.9566c0 .0748.06.1347.1347.1347h5.6189c0 2.7313-1.9902 3.5094-4.6091 3.6815-.0674.0075-.1192.0596-.1192.127v3.451c0 .0747.06.1343.1348.1269 2.9781-.1422 5.2078-.8463 6.6969-2.0136 1.6163-1.272 2.4159-3.0905 2.4159-5.3278V7.5217a.1343.1343 0 0 0-.1348-.1347z"/></svg>`,
  },
  Indeed: {
    color: '#003a9b',
    bg: 'rgba(0,58,155,0.08)',
    logo: `<svg viewBox="0 0 24 24" fill="#003a9b" xmlns="http://www.w3.org/2000/svg"><path d="M11.566 21.5633v-8.762c.2553.0231.5009.0346.758.0346 1.2225 0 2.3739-.3206 3.3506-.8928v9.6182c0 .8219-.1957 1.4287-.5757 1.8338-.378.4033-.8808.6049-1.491.6049-.6007 0-1.0766-.2016-1.468-.6183-.3781-.4032-.5739-1.01-.5739-1.8184zM11.589.5659c2.5447-.8929 5.4424-.8449 7.6186.987.405.3687.8673.8334 1.0515 1.3806.2207.6913-.7695-.073-.9057-.167-.71-.4532-1.4182-.8334-2.2127-1.0946C12.8614.3873 8.8122 2.709 6.2945 6.315c-1.0516 1.5939-1.7367 3.2721-2.299 5.1174-.0614.2017-.1094.4647-.2207.6413-.1113.2036-.048-.5453-.048-.5702.0845-.7623.2438-1.4997.4414-2.237C5.3292 5.3375 7.897 2.0655 11.5891.5658zm4.9281 7.0587c0 1.6686-1.353 3.0224-3.0205 3.0224-1.6677 0-3.0186-1.3538-3.0186-3.0224 0-1.6687 1.351-3.0224 3.0186-3.0224 1.6676 0 3.0205 1.3518 3.0205 3.0224Z"/></svg>`,
  },
  Greenhouse: {
    color: '#24a47f',
    bg: 'rgba(36,164,127,0.08)',
    logo: `<svg viewBox="0 0 24 24" fill="#24a47f" xmlns="http://www.w3.org/2000/svg"><path d="M16.279 7.13c0 1.16-.49 2.185-1.293 2.987-.891.891-2.184 1.114-2.184 1.872 0 1.025 1.65.713 3.231 2.295 1.048 1.047 1.694 2.43 1.694 4.034C17.727 21.482 15.187 24 12 24c-3.187 0-5.727-2.518-5.727-5.68 0-1.607.646-2.989 1.694-4.036 1.582-1.582 3.23-1.27 3.23-2.295 0-.758-1.292-.98-2.183-1.872-.802-.802-1.293-1.827-1.293-3.03 0-2.318 1.895-4.19 4.212-4.19.446 0 .847.067 1.181.067.602 0 .914-.268.914-.691 0-.245-.112-.557-.112-.891 0-.758.647-1.382 1.427-1.382s1.404.646 1.404 1.426c0 .825-.647 1.204-1.137 1.382-.401.134-.713.312-.713.713 0 .758 1.382 1.493 1.382 3.61zm-.446 11.19c0-2.206-1.627-3.99-3.833-3.99-2.206 0-3.833 1.784-3.833 3.99 0 2.184 1.627 3.989 3.833 3.989 2.206 0 3.833-1.808 3.833-3.99zM14.518 7.086c0-1.404-1.136-2.562-2.518-2.562S9.482 5.682 9.482 7.086 10.618 9.65 12 9.65s2.518-1.159 2.518-2.563z"/></svg>`,
  },
  HN: {
    color: '#f0652f',
    bg: 'rgba(240,101,47,0.08)',
    logo: `<svg viewBox="0 0 448 512" fill="#f0652f" xmlns="http://www.w3.org/2000/svg"><path d="M0 32l0 448 448 0 0-448-448 0zM21.2 229.2l-.2 0c.1-.1 .2-.3 .3-.4 0 .1 0 .3-.1 .4zm218 53.9l0 100.9-31.4 0 0-102.7-79.8-153.3 37.3 0c52.5 98.3 49.2 101.2 59.3 125.6 12.3-27 5.8-24.4 60.6-125.6l34.8 0-80.8 155.1z"/></svg>`,
  },
};

@Component({
  selector: 'app-job-postings',
  imports: [CommonModule, FormsModule],
  templateUrl: './job-postings.html',
  styleUrl: './job-postings.scss',
})
export class JobPostings implements OnInit {
  private api = inject(ApiService);
  private sanitizer = inject(DomSanitizer);

  jobs = signal<Job[]>([]);
  applications = signal<Application[]>([]);
  loading = signal(true);
  view = signal<'table' | 'kanban'>('kanban');
  statuses = STATUSES;

  trackedJobIds = computed(() => new Set(this.applications().map(a => a.job_id).filter(id => id != null)));

  search = signal('');
  locationFilter = signal('');
  sourceFilters = signal<Set<string>>(new Set());
  visaOnly = signal(false);

  selectedJob = signal<Job | null>(null);
  addingApp = signal(false);
  trackStatus = signal<string>('Interested');

  hideTracked = signal(true);

  filtered = computed(() => {
    const s = this.search().toLowerCase();
    const loc = this.locationFilter().toLowerCase();
    const srcs = this.sourceFilters();
    const visa = this.visaOnly();
    const tracked = this.trackedJobIds();
    return this.jobs().filter(j => {
      if (this.hideTracked() && tracked.has(j.id)) return false;
      if (s && !j.title.toLowerCase().includes(s) && !j.company.toLowerCase().includes(s)) return false;
      if (loc && !j.location?.toLowerCase().includes(loc)) return false;
      if (srcs.size > 0 && !srcs.has(j.source ?? '')) return false;
      if (visa && !j.visa_sponsor) return false;
      return true;
    });
  });

  allSourcesChecked = computed(() => this.sourceFilters().size === 0);

  toggleSource(src: string) {
    this.sourceFilters.update(set => {
      const next = new Set(set);
      next.has(src) ? next.delete(src) : next.add(src);
      return next;
    });
  }

  clearSources() { this.sourceFilters.set(new Set()); }

  collapsedSources = signal<Set<string>>(new Set());

  toggleCollapse(src: string) {
    this.collapsedSources.update(set => {
      const next = new Set(set);
      next.has(src) ? next.delete(src) : next.add(src);
      return next;
    });
  }

  private _metaCache = new Map<string, { color: string; bg: string; logo: SafeHtml }>();

  sourceMeta(src: string): { color: string; bg: string; logo: SafeHtml } {
    if (!this._metaCache.has(src)) {
      const m = SOURCE_META[src] ?? { color: '#94a3b8', bg: 'rgba(148,163,184,0.08)', logo: '' };
      this._metaCache.set(src, { ...m, logo: this.sanitizer.bypassSecurityTrustHtml(m.logo) });
    }
    return this._metaCache.get(src)!;
  }

  sources = computed(() => [...new Set(this.jobs().map(j => j.source).filter((s): s is string => !!s))]);

  tableSources = computed(() => [...new Set(this.jobs().map(j => j.source).filter((s): s is string => !!s))]);

  activeSourceTab = signal<string>('');

  activeTabResolved = computed(() => {
    const tabs = this.tableSources();
    const active = this.activeSourceTab();
    if (active === '') return '';
    return tabs.includes(active) ? active : '';
  });

  tableRows = computed(() => {
    const tab = this.activeTabResolved();
    return tab === '' ? this.filtered() : this.filtered().filter(j => j.source === tab);
  });

  tableGroups = computed<{ source: string; jobs: Job[] }[]>(() => {
    const rows = this.tableRows();
    const order: string[] = [];
    const map = new Map<string, Job[]>();
    for (const job of rows) {
      const src = job.source ?? 'Unknown';
      if (!map.has(src)) { map.set(src, []); order.push(src); }
      map.get(src)!.push(job);
    }
    return order.map(src => ({ source: src, jobs: map.get(src)! }));
  });

  showGroupHeaders = computed(() => this.activeTabResolved() === '' || this.sourceFilters().size > 1);

  filteredNoSource = computed(() => {
    const s = this.search().toLowerCase();
    const loc = this.locationFilter().toLowerCase();
    const visa = this.visaOnly();
    const tracked = this.trackedJobIds();
    return this.jobs().filter(j => {
      if (this.hideTracked() && tracked.has(j.id)) return false;
      if (s && !j.title.toLowerCase().includes(s) && !j.company.toLowerCase().includes(s)) return false;
      if (loc && !j.location?.toLowerCase().includes(loc)) return false;
      if (visa && !j.visa_sponsor) return false;
      return true;
    });
  });

  jobsBySourceTab(src: string): Job[] {
    return this.filteredNoSource().filter(j => j.source === src);
  }

  kanbanSources = computed(() => [...new Set(this.filtered().map(j => j.source).filter((s): s is string => !!s))]);

  jobsBySource(src: string): Job[] {
    return this.filtered().filter(j => j.source === src);
  }

  timeAgo(dateStr: string | null): string {
    if (!dateStr) return '—';
    const diff = Date.now() - new Date(dateStr).getTime();
    const d = Math.floor(diff / 86400000);
    if (d === 0) return 'today';
    if (d === 1) return '1d ago';
    return `${d}d ago`;
  }

  ngOnInit() {
    this.api.getJobs().subscribe({
      next: jobs => { this.jobs.set(jobs); this.loading.set(false); },
      error: () => this.loading.set(false),
    });
    this.api.getApplications().subscribe(apps => this.applications.set(apps));
  }

  trackedApp(job: Job): Application | undefined {
    return this.applications().find(a => a.job_id === job.id);
  }

  updateTrackedStatus(job: Job, status: string) {
    const app = this.trackedApp(job);
    if (!app) return;
    this.api.updateApplication(app.id, { status }).subscribe(updated => {
      this.applications.update(apps => apps.map(a => a.id === updated.id ? updated : a));
    });
  }

  openDetail(job: Job) {
    this.selectedJob.set(job);
    if (job.is_new) this.api.markSeen(job.id).subscribe();
  }

  closeDetail() { this.selectedJob.set(null); this.addingApp.set(false); this.trackStatus.set('Interested'); }

  addApplication(job: Job) {
    this.api.createApplication({
      job_id: job.id,
      company: job.company,
      title: job.title,
      location: job.location ?? undefined,
      url: job.url,
      status: this.trackStatus(),
    }).subscribe(created => {
      this.applications.update(apps => [...apps, created]);
      this.addingApp.set(false);
      this.closeDetail();
    });
  }

  trackAndAdd(job: Job, status: string) {
    this.trackStatus.set(status);
    this.addApplication(job);
  }
}
