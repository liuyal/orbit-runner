import { Component, ChangeDetectionStrategy, DestroyRef, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { catchError, forkJoin, of, switchMap, timer } from 'rxjs';
import { RunnersStatusService, RunnerStatus } from '../../services/status.service';
import { BusyStats, JobStats, OnlineStats, RunnersStatsService } from '../../services/stats.service';
import { ChartComponent } from '../../component/chart/chart.component';
import { LoaderComponent } from '../../component/loader/loader.component';
import { ErrorStateComponent } from '../../component/error-state/error.state.component';
import { EmptyStateComponent } from '../../component/empty-state/empty.state.component';
import { donutOption, stackedBarOption, themeColor } from './dashboard.charts';
import {
  JobCounts, RunnerUsage, SortMode, groupByDesignation, mergeStats, percent, sortRows, sumJobs, toHours
} from './dashboard.data';

interface DashboardData {
  status: RunnerStatus[];
  online: OnlineStats[];
  busy: BusyStats[];
  job: JobStats[];
}

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [ChartComponent, LoaderComponent, ErrorStateComponent, EmptyStateComponent],
  templateUrl: './dashboard.html',
  styleUrls: ['./dashboard.css'],
  changeDetection: ChangeDetectionStrategy.Eager
})
export class Dashboard {
  private static readonly REFRESH_INTERVAL_MS = 60 * 1000;

  private statusService = inject(RunnersStatusService);
  private statsService = inject(RunnersStatsService);

  data = signal<DashboardData | null>(null);
  /** Null while loading */
  designations = signal<Record<string, string> | null>(null);
  failed = signal(false);
  sort = signal<SortMode>('name');
  showHours = signal(false);

  runners = computed(() => {
    const { status, online, busy, job } = this.data()!;
    return mergeStats(status, online, busy, job, this.designations() ?? {});
  });

  summary = computed(() => {
    const { status } = this.data()!;
    const runners = this.runners();
    const jobs = sumJobs(runners);
    const online = runners.reduce((sum, r) => sum + r.online.count, 0);
    const samples = runners.reduce((sum, r) => sum + r.online.total, 0);

    return {
      availability: percent(online, samples),
      utilization: percent(jobs.reso + jobs.test, jobs.total),
      hours: toHours(jobs.reso + jobs.test),
      onlineNow: status.filter((r) => r.status === 'online').length,
      total: status.length
    };
  });

  /** Chart height that gives every runner a readable row */
  rowsHeight = computed(() => Math.max(200, this.runners().length * 24 + 70));

  onlineOption = computed(() => {
    const rows = this.sorted((r) => percent(r.online.count, r.online.total));
    const online = rows.map((r) => percent(r.online.count, r.online.total));

    return stackedBarOption(
      rows.map((r) => r.name),
      [
        { name: 'Online', color: themeColor('--good'), values: online },
        {
          name: 'Offline',
          color: themeColor('--bad'),
          values: rows.map((r, i) => (r.online.total ? 100 - online[i] : 0))
        }
      ],
      '%'
    );
  });

  busyOption = computed(() => {
    const rows = this.sorted((r) => percent(r.busy.count, r.busy.total));
    const busy = rows.map((r) => percent(r.busy.count, r.busy.total));

    return stackedBarOption(
      rows.map((r) => r.name),
      [
        { name: 'Busy', color: themeColor('--warn'), values: busy },
        {
          name: 'Idle',
          color: themeColor('--btn-border-hover'),
          values: rows.map((r, i) => (r.busy.total ? 100 - busy[i] : 0))
        }
      ],
      '%'
    );
  });

  jobOption = computed(() => {
    const hours = this.showHours();
    const rows = this.sorted(({ job }) =>
      hours ? job.reso + job.test : percent(job.reso + job.test, job.total)
    );
    return this.jobBars(rows, hours);
  });

  designationOption = computed(() => this.jobBars(groupByDesignation(this.runners()), false));

  designationHeight = computed(() =>
    Math.max(260, groupByDesignation(this.runners()).length * 36 + 70)
  );

  fleetOption = computed(() => {
    const jobs = sumJobs(this.runners());

    return donutOption([
      { name: 'Reservations', value: jobs.reso, color: themeColor('--warn') },
      { name: 'Testing', value: jobs.test, color: themeColor('--accent') },
      { name: 'Idle', value: jobs.idle, color: themeColor('--btn-border-hover') }
    ]);
  });

  constructor() {
    const destroyRef = inject(DestroyRef);

    // Designations rarely change and scan the history, so load them once rather than polling
    this.statsService
      .getDesignations()
      .pipe(
        catchError((error) => {
          console.error('Error fetching runner designations:', error);
          return of({});
        }),
        takeUntilDestroyed(destroyRef)
      )
      .subscribe((designations) => this.designations.set(designations));

    timer(0, Dashboard.REFRESH_INTERVAL_MS)
      .pipe(
        switchMap(() =>
          forkJoin({
            status: this.statusService.getRunners(),
            online: this.statsService.getOnlineStats(),
            busy: this.statsService.getBusyStats(),
            job: this.statsService.getJobStats()
          }).pipe(
            catchError((error) => {
              console.error('Error fetching dashboard data:', error);
              return of(null);
            })
          )
        ),
        takeUntilDestroyed(destroyRef)
      )
      .subscribe((response) => {
        this.failed.set(!response);
        if (response) {
          const status: RunnerStatus[] = Array.isArray(response.status) ? response.status : [];
          this.data.set({ ...response, status });
        }
      });
  }

  setSort(value: string): void {
    this.sort.set(value as SortMode);
  }

  private sorted(metric: (runner: RunnerUsage) => number): RunnerUsage[] {
    return sortRows(this.runners(), this.sort(), metric);
  }

  private jobBars(rows: { name: string; job: JobCounts }[], hours: boolean) {
    const values = (key: 'reso' | 'test' | 'idle') =>
      rows.map(({ job }) => (hours ? toHours(job[key]) : percent(job[key], job.total)));

    const series = [
      { name: 'Reservations', color: themeColor('--warn'), values: values('reso') },
      { name: 'Testing', color: themeColor('--accent'), values: values('test') }
    ];
    if (!hours) {
      series.push({ name: 'Idle', color: themeColor('--btn-border-hover'), values: values('idle') });
    }

    return stackedBarOption(rows.map((r) => r.name), series, hours ? 'h' : '%');
  }
}
