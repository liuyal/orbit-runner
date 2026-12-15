import { Component, inject, OnInit, AfterViewInit, OnDestroy, ChangeDetectorRef, ChangeDetectionStrategy } from '@angular/core';
import { MatTableDataSource, MatTableModule } from '@angular/material/table';
import { RunnersStatusService, RunnerStatus } from '../../services/runners.status.service';
import { AutoRefreshService } from '../../services/auto-refresh.service';
import { Subscription } from 'rxjs/internal/Subscription';
import { interval } from 'rxjs/internal/observable/interval';
import { LoaderComponent } from '../loader/loader.component';
import { ErrorStateComponent } from '../error-state/error.state.component';
import { EmptyStateComponent } from '../empty-state/empty.state.component';
import { UrlLinkComponent } from '../url-link/url.link';
import { StatusBadgeComponent } from '../status-badge/status.badge.component';

@Component({
  selector: 'app-runners-status-table',
  standalone: true,
  imports: [
    MatTableModule,
    LoaderComponent,
    ErrorStateComponent,
    EmptyStateComponent,
    UrlLinkComponent,
    StatusBadgeComponent
  ],
  styleUrls: ['./runners.status.table.component.css'],
  changeDetection: ChangeDetectionStrategy.Eager,
  templateUrl: './runners.status.table.component.html'
})

export class RunnersStatusTableComponent implements OnInit, AfterViewInit, OnDestroy {
  cdr = inject(ChangeDetectorRef);
  private static readonly AUTO_REFRESH_INTERVAL_MS = 60 * 1000;
  private refreshSubscription?: Subscription;
  runnersDataSource: MatTableDataSource<RunnerStatus>;
  displayedColumns = ['NAME', 'DESIGNATION', 'STATUS', 'BUSY', 'USER', 'JOB LINK'];
  runners: any[] = [];
  autoRefresh = false;
  isLoading = false;
  error = '';

  constructor(
    private runnerStatusServices: RunnersStatusService,
    private autoRefreshService: AutoRefreshService,
  ) {
    this.runnersDataSource = new MatTableDataSource<RunnerStatus>([]);
  }

  loadRunners(): void {
    this.isLoading = true;
    this.runnerStatusServices.getRunners().subscribe({
      next: (response) => {
        const data = Array.isArray(response) ? response : [];
        this.runnersDataSource.data = data.slice().sort((a, b) =>
          a.name.localeCompare(b.name, undefined, { numeric: true, sensitivity: 'base' })
        );
        console.log('Runners data received:', this.runnersDataSource.data);
        this.isLoading = false;
        this.cdr.markForCheck();
      },
      error: (error) => {
        console.error('Error fetching runners data:', error);
        this.error = `Failed to load runners: ${error.error || 'API error'}`;
        this.isLoading = false;
        this.cdr.markForCheck();
      }
    });
  }

  private startAutoRefresh(): void {
    if (!this.refreshSubscription) {
      this.refreshSubscription = interval(RunnersStatusTableComponent.AUTO_REFRESH_INTERVAL_MS).subscribe(() => {
        this.loadRunners();
        this.cdr.markForCheck();
      });
    }
  }

  private stopAutoRefresh(): void {
    if (this.refreshSubscription) {
      this.refreshSubscription.unsubscribe();
      this.refreshSubscription = undefined;
    }
  }

  ngOnInit(): void {
    this.autoRefresh = this.autoRefreshService.getAutoRefreshState('runnersStatus');
    if (this.autoRefresh) {
      this.startAutoRefresh();
    }
    this.loadRunners();
  }

  ngAfterViewInit(): void {
    this.startAutoRefresh();
  }

  ngOnDestroy(): void {
    this.stopAutoRefresh();
    
  }
}

