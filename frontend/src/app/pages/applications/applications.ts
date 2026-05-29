import { Component, inject, OnInit, OnDestroy, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Subscription } from 'rxjs';
import { ApiService, Application } from '../../services/api';

const STATUSES = ['Interested', 'Applied', 'Interview', 'Offer', 'Rejected'];

@Component({
  selector: 'app-applications',
  imports: [CommonModule, FormsModule],
  templateUrl: './applications.html',
  styleUrl: './applications.scss',
})
export class Applications implements OnInit, OnDestroy {
  private api = inject(ApiService);

  apps = signal<Application[]>([]);
  statuses = STATUSES;
  editingId = signal<number | null>(null);
  editNotes = signal('');
  private sub = new Subscription();

  ngOnInit() {
    this.load();
    this.sub.add(
      this.api.applicationsChanged$.subscribe(() => this.load())
    );
  }

  ngOnDestroy() { this.sub.unsubscribe(); }

  load() {
    this.api.getApplications().subscribe(a => this.apps.set(a));
  }

  updateStatus(app: Application, status: string) {
    this.api.updateApplication(app.id, { status }).subscribe(() => this.load());
  }

  startEdit(app: Application) {
    this.editingId.set(app.id);
    this.editNotes.set(app.notes ?? '');
  }

  saveNotes(app: Application) {
    this.api.updateApplication(app.id, { notes: this.editNotes() }).subscribe(() => {
      this.editingId.set(null);
      this.load();
    });
  }

  delete(id: number) {
    this.api.deleteApplication(id).subscribe(() => this.load());
  }

  statusClass(status: string): string {
    const map: Record<string, string> = {
      Interested: 'badge-interested',
      Applied:    'badge-applied',
      Interview:  'badge-interview',
      Offer:      'badge-offer',
      Rejected:   'badge-rejected',
    };
    return map[status] ?? 'badge-interested';
  }
}
