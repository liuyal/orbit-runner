import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, forkJoin } from 'rxjs';
import { environment } from '../../environments/environment';

export interface OnlineStats {
    name: string;
    total: number;
    online: number;
}

export interface BusyStats {
    name: string;
    total: number;
    busy: number;
}

export interface JobStats {
    name: string;
    total: number;
    idle: number;
    reso: number;
    test: number;
}

export interface UtilizationStats {
    designation: string;
    total: number;
    idle: number;
    reso: number;
    test: number;
}

@Injectable({
    providedIn: 'root'
})

export class RunnersStatsService {
    private http = inject(HttpClient);
    private apiUrl = environment.host + '/api/' + environment.apiVersion + '/runner';

    calculateStats(): Observable<void[]> {
        return forkJoin([
            this.http.post<void>(`${this.apiUrl}/online-stats/calculate`, null),
            this.http.post<void>(`${this.apiUrl}/busy-stats/calculate`, null),
            this.http.post<void>(`${this.apiUrl}/job-stats/calculate`, null),
            this.http.post<void>(`${this.apiUrl}/utilization-stats/calculate`, null)
        ]);
    }

    getOnlineStats(): Observable<OnlineStats[]> {
        return this.http.get<OnlineStats[]>(`${this.apiUrl}/online-stats`);
    }

    getBusyStats(): Observable<BusyStats[]> {
        return this.http.get<BusyStats[]>(`${this.apiUrl}/busy-stats`);
    }

    getJobStats(): Observable<JobStats[]> {
        return this.http.get<JobStats[]>(`${this.apiUrl}/job-stats`);
    }

    /** Job counters already totalled per designation */
    getUtilizationStats(): Observable<UtilizationStats[]> {
        return this.http.get<UtilizationStats[]>(`${this.apiUrl}/utilization-stats`);
    }
}
