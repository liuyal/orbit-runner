import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { describe, expect, it } from 'vitest';
import { environment } from '../../environments/environment';
import { RunnersStatsService } from './stats.service';

describe('RunnersStatsService', () => {
  it('requests all four statistics calculations', () => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()]
    });
    const service = TestBed.inject(RunnersStatsService);
    const http = TestBed.inject(HttpTestingController);
    const base = `${environment.host}/api/${environment.apiVersion}/runner`;
    let completed = false;

    service.calculateStats().subscribe({ complete: () => { completed = true; } });

    for (const type of ['online', 'busy', 'job', 'utilization']) {
      const request = http.expectOne(`${base}/${type}-stats/calculate`);
      expect(request.request.method).toBe('POST');
      expect(request.request.body).toBeNull();
      request.flush(null, { status: 202, statusText: 'Accepted' });
    }
    expect(completed).toBe(true);
    http.verify();
  });
});
