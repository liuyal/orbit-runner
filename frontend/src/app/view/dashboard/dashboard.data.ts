import { RunnerStatus } from '../../services/status.service';
import { BusyStats, JobStats, OnlineStats } from '../../services/stats.service';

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
    designation: string;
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
    status: RunnerStatus[],
    online: OnlineStats[],
    busy: BusyStats[],
    job: JobStats[],
    recorded: Record<string, string> = {}
): RunnerUsage[] {
    // Current status wins; recorded history covers runners GitHub no longer reports
    const designations = new Map([
        ...Object.entries(recorded),
        ...status.map((r) => [r.name, r.designation] as const)
    ]);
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
            designation: designations.get(name) ?? '-',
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

export function groupByDesignation(runners: RunnerUsage[]): { name: string; job: JobCounts }[] {
    const groups = new Map<string, RunnerUsage[]>();
    for (const runner of runners) {
        const key = runner.designation === '-' ? 'Unassigned' : runner.designation;
        groups.set(key, [...(groups.get(key) ?? []), runner]);
    }
    return [...groups]
        .sort(([a], [b]) => a.localeCompare(b))
        .map(([name, members]) => ({ name, job: sumJobs(members) }));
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
