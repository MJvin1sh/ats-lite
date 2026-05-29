import { Component, inject, signal } from '@angular/core';
import { Router, NavigationEnd, RouterModule } from '@angular/router';
import { CommonModule } from '@angular/common';
import { Title } from '@angular/platform-browser';
import { filter, map, tap } from 'rxjs/operators';
import { toSignal } from '@angular/core/rxjs-interop';
import { ThemeService, ACCENTS } from '../../services/theme';

const TITLES: Record<string, string> = {
  '/dashboard':     'Dashboard',
  '/jobs':          'Job Postings',
  '/applications':  'Applications',
  '/resume-builder':'Resume Builder',
};

@Component({
  selector: 'app-topbar',
  imports: [CommonModule, RouterModule],
  template: `
    <header style="background:var(--surface-topbar); border-bottom:1px solid var(--surface-border);"
      class="flex items-center justify-between px-6 h-14 shrink-0">
      <h1 class="text-base font-semibold" style="color:var(--text-primary);">{{ pageTitle() }}</h1>

      <div class="flex items-center gap-3">
        <!-- Accent color picker — light mode only -->
        @if (!theme.isDark()) {
          <div class="relative">
            <button
              (click)="accentOpen.set(!accentOpen())"
              class="flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm transition-colors"
              style="background:var(--surface-item); border:1px solid var(--surface-border); color:var(--text-secondary); cursor:pointer;">
              <span class="w-3 h-3 rounded-full shrink-0" [style.background]="accents[accents.findIndex(a => a.id === theme.accent())].color"></span>
              <span>{{ accents[accents.findIndex(a => a.id === theme.accent())].label }}</span>
              <i class="pi pi-chevron-down text-xs"></i>
            </button>

            @if (accentOpen()) {
              <div
                class="absolute right-0 top-full mt-1 z-50 rounded-lg py-1 min-w-[140px]"
                style="background:var(--surface-card); border:1px solid var(--surface-border); box-shadow:0 8px 24px rgba(0,0,0,0.12);"
                (mouseleave)="accentOpen.set(false)">
                @for (a of accents; track a.id) {
                  <button
                    (click)="theme.setAccent(a.id); accentOpen.set(false)"
                    class="w-full flex items-center gap-2.5 px-3 py-2 text-sm text-left transition-colors"
                    style="background:transparent; border:none; cursor:pointer; color:var(--text-primary);"
                    [style.background]="theme.accent() === a.id ? 'var(--surface-item)' : 'transparent'">
                    <span class="w-3 h-3 rounded-full shrink-0" [style.background]="a.color"></span>
                    {{ a.label }}
                    @if (theme.accent() === a.id) {
                      <i class="pi pi-check text-xs ml-auto" [style.color]="a.color"></i>
                    }
                  </button>
                }
              </div>
            }
          </div>
          <div style="width:1px; height:20px; background:var(--surface-border);"></div>
        }

        <!-- Theme toggle -->
        <button
          (click)="theme.toggle()"
          title="Toggle light/dark mode"
          class="w-8 h-8 rounded-lg flex items-center justify-center transition-colors"
          style="background:var(--surface-item); border:1px solid var(--surface-border); color:var(--text-secondary); cursor:pointer;">
          @if (theme.isDark()) {
            <i class="pi pi-sun text-sm"></i>
          } @else {
            <i class="pi pi-moon text-sm"></i>
          }
        </button>

        <!-- Profile pic -->
        <div
          (click)="fileInput.click()"
          class="w-8 h-8 rounded-full overflow-hidden flex items-center justify-center text-xs font-bold text-white shrink-0"
          style="background:linear-gradient(135deg,#6366f1,#a855f7); cursor:pointer;"
          title="Change profile picture">
          @if (profilePic()) {
            <img [src]="profilePic()!" class="w-full h-full object-cover" />
          } @else {
            JM
          }
        </div>
        <input #fileInput type="file" accept="image/*" class="hidden" (change)="onFileChange($event)" />
      </div>
    </header>
  `,
})
export class Topbar {
  private router = inject(Router);
  private title = inject(Title);
  theme = inject(ThemeService);
  accents = ACCENTS;
  accentOpen = signal(false);

  profilePic = signal<string | null>(localStorage.getItem('profile_pic'));

  pageTitle = toSignal(
    this.router.events.pipe(
      filter(e => e instanceof NavigationEnd),
      map((e: NavigationEnd) => {
        const key = Object.keys(TITLES).find(k => e.urlAfterRedirects.startsWith(k));
        return key ? TITLES[key] : 'ATS';
      }),
      tap(t => this.title.setTitle(t))
    ),
    { initialValue: (() => {
        const key = Object.keys(TITLES).find(k => this.router.url.startsWith(k));
        const t = key ? TITLES[key] : 'ATS';
        this.title.setTitle(t);
        return t;
      })()
    }
  );

  onFileChange(event: Event) {
    const file = (event.target as HTMLInputElement).files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const data = reader.result as string;
      localStorage.setItem('profile_pic', data);
      this.profilePic.set(data);
    };
    reader.readAsDataURL(file);
  }
}
