import { Component, ChangeDetectionStrategy, inject, signal, computed, DestroyRef, input, output } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { timer, switchMap, catchError, of } from 'rxjs';
import { RunnersStatusService, RunnerStatus } from '../../services/runners.status.service';

@Component({
  selector: 'app-sidebar',
  standalone: true,
  templateUrl: './sidebar.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./sidebar.css']
})
export class SidebarComponent {
  collapsed = input(false);
  toggle = output<void>();

  private static readonly REFRESH_INTERVAL_MS = 60 * 1000;

  private runnersService = inject(RunnersStatusService);

  runners = signal<RunnerStatus[]>([]);
  loaded = signal(false);
  failed = signal(false);

  totals = computed(() => {
    const runners = this.runners();
    const online = runners.filter((r) => r.status === 'online');
    return {
      total: runners.length,
      online: online.length,
      busy: online.filter((r) => r.busy).length,
      idle: online.filter((r) => !r.busy).length
    };
  });

  constructor() {
    timer(0, SidebarComponent.REFRESH_INTERVAL_MS)
      .pipe(
        switchMap(() =>
          this.runnersService.getRunners().pipe(
            catchError(() => {
              this.failed.set(true);
              return of(null);
            })
          )
        ),
        takeUntilDestroyed(inject(DestroyRef))
      )
      .subscribe((response) => {
        if (response) {
          this.failed.set(false);
          const data: RunnerStatus[] = Array.isArray(response) ? response : [];
          this.runners.set(data);
        }
        this.loaded.set(true);
      });
  }
}
