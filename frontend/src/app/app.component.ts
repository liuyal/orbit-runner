import { Component, signal, ChangeDetectionStrategy } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { FooterComponent } from './component/footer/footer';
import { NavbarComponent } from './component/navbar/navbar';
import { SidebarComponent } from './component/sidebar/sidebar';

@Component({
  selector: 'app-root',
  imports: [
    RouterOutlet,
    NavbarComponent,
    SidebarComponent,
    FooterComponent
  ],
  templateUrl: './app.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrl: './app.component.css'
})
export class App {
  private static readonly SIDEBAR_KEY = 'sidebar-collapsed';

  protected readonly title = signal('orbit');
  protected readonly sidebarCollapsed = signal(localStorage.getItem(App.SIDEBAR_KEY) !== 'false');

  protected toggleSidebar(): void {
    const collapsed = !this.sidebarCollapsed();
    this.sidebarCollapsed.set(collapsed);
    localStorage.setItem(App.SIDEBAR_KEY, String(collapsed));
  }
}
