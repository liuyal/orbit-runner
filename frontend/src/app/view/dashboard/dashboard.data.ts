import { BusyStats, JobStats, OnlineStats, UtilizationStats } from '../../services/stats.service';

// The backend records one sample per runner per query cycle (API_QUERY_INTERVAL)
export const SAMPLE_SECONDS = 60;

export type SortMode = 'name' | 'lowest' | 'highest';

export interface JobCounts {
    total: number;
    reso: number;
    test: number;
    idle: number;
}

export interface RunnerUsage {
    name: string;
    online: { count: number; total: number };
    busy: { count: number; total: number };
    job: JobCounts;
}

export function percent(count: number, total: number): number {
    return total > 0 ? (count / total) * 100 : 0;
}

export function toHours(samples: number): number {
    return (samples * SAMPLE_SECONDS) / 3600;
}

export function mergeStats(
    online: OnlineStats[],
    busy: BusyStats[],
    job: JobStats[]
): RunnerUsage[] {
    const onlineByName = new Map(online.map((s) => [s.name, s]));
    const busyByName = new Map(busy.map((s) => [s.name, s]));
    const jobByName = new Map(job.map((s) => [s.name, s]));
    const names = new Set([...onlineByName.keys(), ...busyByName.keys(), ...jobByName.keys()]);

    return [...names].map((name) => {
        const o = onlineByName.get(name);
        const b = busyByName.get(name);
        const j = jobByName.get(name);
        return {
            name,
            online: { count: o?.online ?? 0, total: o?.total ?? 0 },
            busy: { count: b?.busy ?? 0, total: b?.total ?? 0 },
            job: { total: j?.total ?? 0, reso: j?.reso ?? 0, test: j?.test ?? 0, idle: j?.idle ?? 0 }
        };
    });
}

export function sumJobs(runners: RunnerUsage[]): JobCounts {
    return runners.reduce(
        (sum, { job }) => ({
            total: sum.total + job.total,
            reso: sum.reso + job.reso,
            test: sum.test + job.test,
            idle: sum.idle + job.idle
        }),
        { total: 0, reso: 0, test: 0, idle: 0 }
    );
}

export function designationRows(stats: UtilizationStats[]): { name: string; job: JobCounts }[] {
    return stats
        .map(({ designation, total, reso, test, idle }) => ({
            name: designation === '-' ? 'Unassigned' : designation,
            job: { total, reso, test, idle }
        }))
        .sort((a, b) => a.name.localeCompare(b.name));
}

export function sortRows<T extends { name: string }>(
    rows: T[],
    mode: SortMode,
    metric: (row: T) => number
): T[] {
    const byName = (a: T, b: T) =>
        a.name.localeCompare(b.name, undefined, { numeric: true, sensitivity: 'base' });
    const direction = mode === 'highest' ? -1 : 1;

    return [...rows].sort((a, b) =>
        mode === 'name' ? byName(a, b) : direction * (metric(a) - metric(b)) || byName(a, b)
    );
}
