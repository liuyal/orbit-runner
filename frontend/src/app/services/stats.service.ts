import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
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

@Injectable({
    providedIn: 'root'
})

export class RunnersStatsService {
    private http = inject(HttpClient);
    private apiUrl = environment.host + '/api/' + environment.apiVersion + '/runner';

    /** Last recorded designation of every runner, keyed by runner name */
    getDesignations(): Observable<Record<string, string>> {
        return this.http.get<Record<string, string>>(`${this.apiUrl}/designations`);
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
}
