import { TestBed } from '@angular/core/testing';
import { Subject, of, throwError } from 'rxjs';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { RunnersStatsService } from '../../services/stats.service';
import { RunnersStatusService } from '../../services/status.service';
import { Dashboard } from './dashboard';

describe('Dashboard', () => {
  const getRunners = vi.fn();
  const calculateStats = vi.fn();
  const getOnlineStats = vi.fn();
  const getUtilizationStats = vi.fn();

  function create(): Dashboard {
    TestBed.configureTestingModule({
      providers: [
        { provide: RunnersStatusService, useValue: { getRunners } },
        {
          provide: RunnersStatsService,
          useValue: {
            calculateStats,
            getOnlineStats,
            getBusyStats: () => of([]),
            getJobStats: () => of([]),
            getUtilizationStats
          }
        }
      ]
    });
    return TestBed.runInInjectionContext(() => new Dashboard());
  }

  beforeEach(() => {
    getRunners.mockReset().mockReturnValue(of([]));
    calculateStats.mockReset().mockReturnValue(of([]));
    getOnlineStats.mockReset().mockReturnValue(of([]));
    getUtilizationStats.mockReset().mockReturnValue(of([]));
  });

  it('loads once, then only on refresh', () => {
    vi.useFakeTimers();
    const dashboard = create();
    vi.advanceTimersByTime(10 * 60_000);
    expect(getRunners).toHaveBeenCalledTimes(1);
    expect(calculateStats).toHaveBeenCalledTimes(1);

    dashboard.refresh();
    expect(getRunners).toHaveBeenCalledTimes(2);
    expect(calculateStats).toHaveBeenCalledTimes(2);
    expect(getUtilizationStats).toHaveBeenCalledTimes(2);
    expect(dashboard.refreshing()).toBe(false);
    vi.useRealTimers();
  });

  it('fetches dashboard data only after calculation requests are accepted', () => {
    const calculation = new Subject<void[]>();
    calculateStats.mockReturnValue(calculation);
    const dashboard = create();

    expect(getRunners).not.toHaveBeenCalled();
    calculation.next([]);
    calculation.complete();
    expect(getRunners).toHaveBeenCalledTimes(1);
    expect(dashboard.failed()).toBe(false);
  });

  it('reports calculation request failures without discarding earlier data', () => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    const dashboard = create();
    const loaded = dashboard.data();
    calculateStats.mockReturnValue(throwError(() => new Error('down')));

    dashboard.refresh();

    expect(getRunners).toHaveBeenCalledTimes(1);
    expect(dashboard.data()).toBe(loaded);
    expect(dashboard.failed()).toBe(true);
    expect(dashboard.refreshing()).toBe(false);
  });

  it('switches the online chart between percent and hours', () => {
    getOnlineStats.mockReturnValue(of([{ name: 'r1', total: 240, online: 180 }]));
    const dashboard = create();
    const values = () =>
      (dashboard.onlineOption()['series'] as { data: number[] }[]).map((s) => s.data);

    expect(values()).toEqual([[75], [25]]);
    dashboard.showOnlineHours.set(true);
    expect(values()).toEqual([[3], [1]]);
  });

  it('keeps earlier data when a refresh fails', () => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    const dashboard = create();
    const loaded = dashboard.data();

    getUtilizationStats.mockReturnValue(throwError(() => new Error('down')));
    dashboard.refresh();

    expect(dashboard.data()).toBe(loaded);
    expect(dashboard.failed()).toBe(true);
    expect(dashboard.refreshing()).toBe(false);
  });
});
