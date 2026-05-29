import { Injectable, signal, effect } from '@angular/core';

export type Accent = 'default' | 'pink' | 'yellow' | 'orange' | 'green';

export const ACCENTS: { id: Accent; label: string; color: string }[] = [
  { id: 'default', label: 'Midnight',  color: '#6366f1' },
  { id: 'pink',    label: 'Blossom',   color: '#ec4899' },
  { id: 'yellow',  label: 'Sunrise',   color: '#eab308' },
  { id: 'orange',  label: 'Ember',     color: '#f97316' },
  { id: 'green',   label: 'Forest',    color: '#22c55e' },
];

// Per-accent: [brand hex, rgb components for tints]
const ACCENT_VARS: Record<Accent, { brand: string }> = {
  default: { brand: '#6366f1' },
  pink:    { brand: '#ec4899' },
  yellow:  { brand: '#ca8a04' },
  orange:  { brand: '#f97316' },
  green:   { brand: '#16a34a' },
};

@Injectable({ providedIn: 'root' })
export class ThemeService {
  isDark  = signal<boolean>(localStorage.getItem('theme') !== 'light');
  accent  = signal<Accent>((['default','pink','yellow','orange','green'].includes(localStorage.getItem('accent') ?? '') ? localStorage.getItem('accent') as Accent : 'default'));

  constructor() {
    // Apply immediately on load before first render
    const dark = this.isDark();
    document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light');
    this.applyAccent(this.accent(), dark);

    effect(() => {
      const dark = this.isDark();
      document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light');
      localStorage.setItem('theme', dark ? 'dark' : 'light');
      this.applyAccent(this.accent(), dark);
    });

    effect(() => {
      const acc = this.accent();
      localStorage.setItem('accent', acc);
      this.applyAccent(acc, this.isDark());
    });
  }

  toggle() { this.isDark.update(v => !v); }

  setAccent(a: Accent) { this.accent.set(a); }

  private applyAccent(acc: Accent, dark: boolean) {
    const el = document.documentElement;
    if (dark) {
      el.style.removeProperty('--brand');
      return;
    }
    el.style.setProperty('--brand', ACCENT_VARS[acc].brand);
  }
}
