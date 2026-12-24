import { designationRows, mergeStats, percent, sortRows } from './dashboard.data';

describe('dashboard data', () => {
    const runners = mergeStats(
        [{ name: 'runner-2', total: 10, online: 5 }],
        [{ name: 'runner-10', total: 4, busy: 1 }],
        [
            { name: 'runner-2', total: 10, reso: 2, test: 3, idle: 5 },
            { name: 'runner-10', total: 10, reso: 0, test: 1, idle: 9 },
            { name: 'retired', total: 2, reso: 0, test: 0, idle: 2 }
        ]
    );

    it('keeps runners that are missing from some sources', () => {
        const retired = runners.find((r) => r.name === 'retired')!;

        expect(percent(retired.online.count, retired.online.total)).toBe(0);
    });

    it('labels and sorts designation rows', () => {
        const rows = designationRows([
            { designation: '-', total: 2, reso: 0, test: 0, idle: 2 },
            { designation: 'A', total: 20, reso: 2, test: 4, idle: 14 }
        ]);

        expect(rows).toEqual([
            { name: 'A', job: { total: 20, reso: 2, test: 4, idle: 14 } },
            { name: 'Unassigned', job: { total: 2, reso: 0, test: 0, idle: 2 } }
        ]);
    });

    it('sorts by numeric name or by metric', () => {
        const names = (mode: 'name' | 'highest') =>
            sortRows(runners, mode, (r) => r.job.test).map((r) => r.name);

        expect(names('name')).toEqual(['retired', 'runner-2', 'runner-10']);
        expect(names('highest')).toEqual(['runner-2', 'runner-10', 'retired']);
    });
});
