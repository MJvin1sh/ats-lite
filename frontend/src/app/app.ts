import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { Sidebar } from './layout/sidebar/sidebar';
import { Topbar } from './layout/topbar/topbar';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, Sidebar, Topbar],
  template: `
    <app-sidebar />
    <div style="flex:1;display:flex;flex-direction:column;overflow:hidden;">
      <app-topbar />
      <main style="flex:1;overflow-y:auto;padding:1.5rem;">
        <router-outlet />
      </main>
    </div>
  `,
  styles: [`
    :host { display: flex; width: 100%; height: 100vh; overflow: hidden; }
  `],
  styleUrl: './app.scss'
})
export class App {}
