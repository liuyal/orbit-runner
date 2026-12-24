import { TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { RunnersStatsService } from '../../services/stats.service';
import { RunnersStatusService } from '../../services/status.service';
import { Dashboard } from './dashboard';

describe('Dashboard', () => {
  const getRunners = vi.fn();
  const getOnlineStats = vi.fn();
  const getDesignations = vi.fn();

  function create(): Dashboard {
    TestBed.configureTestingModule({
      providers: [
        { provide: RunnersStatusService, useValue: { getRunners } },
        {
          provide: RunnersStatsService,
          useValue: {
            getDesignations,
            getOnlineStats,
            getBusyStats: () => of([]),
            getJobStats: () => of([])
          }
        }
      ]
    });
    return TestBed.runInInjectionContext(() => new Dashboard());
  }

  beforeEach(() => {
    getRunners.mockReset().mockReturnValue(of([]));
    getOnlineStats.mockReset().mockReturnValue(of([]));
    getDesignations.mockReset().mockReturnValue(of({ a: 'lab' }));
  });

  it('loads once, then only on refresh', () => {
    vi.useFakeTimers();
    const dashboard = create();
    vi.advanceTimersByTime(10 * 60_000);
    expect(getRunners).toHaveBeenCalledTimes(1);

    dashboard.refresh();
    expect(getRunners).toHaveBeenCalledTimes(2);
    expect(getDesignations).toHaveBeenCalledTimes(2);
    expect(dashboard.refreshing()).toBe(false);
    vi.useRealTimers();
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

  it('keeps earlier designations when a refresh fails', () => {
    vi.spyOn(console, 'error').mockImplementation(() => {});
    const dashboard = create();

    getRunners.mockReturnValue(throwError(() => new Error('down')));
    getDesignations.mockReturnValue(throwError(() => new Error('down')));
    dashboard.refresh();

    expect(dashboard.designations()).toEqual({ a: 'lab' });
    expect(dashboard.failed()).toBe(true);
    expect(dashboard.refreshing()).toBe(false);
  });
});
