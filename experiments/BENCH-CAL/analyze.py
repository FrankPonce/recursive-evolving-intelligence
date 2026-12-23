"""BENCH-CAL analysis across machines (written before the full results arrived).

    python analyze.py NAME=results/cal-m1.json NAME=results/cal-m2.json ...

Per machine: topology; calibration curves (median per-worker enumeration throughput relative to the single-worker
baseline, CV, CPU/wall, top-vs-bottom quartile gap) for each affinity mode; the frozen decision; the exec probe;
stability at the chosen configuration (solves per replicate, attempts differing across replicates, probe speed per
session and its spread, CPU/wall). Across machines: single-worker throughput (instance differences).
"""
import collections as C, json, statistics as S, sys


def load(arg):
    name, path = arg.split('=', 1)
    return name, json.load(open(path))


def curves(d):
    by = C.defaultdict(list)
    for s in d['stats']:
        by[(s['mode'], s['workers'])].append(s)
    return by


def exec_thr(d, mode, n):
    xs = [p['throughput'] for c in d['calibration'] if c['mode'] == mode and c['workers'] == n
          for r in c['results'] for p in r['probes'] if p['kind'] == 'exec']
    return S.median(xs) if xs else None


def main():
    machines = [load(a) for a in sys.argv[1:]]
    single = {}
    for name, d in machines:
        t = d['record']['topology']
        print(f'\n## {name}: {t["cpu_model"]}; {t["logical_cpus"]} logical CPUs, {t["physical_cores"]} physical cores; '
              f'hypervisor {t["hypervisor"]}; total {round(d["total s"])} s')
        by = curves(d)
        base = S.median([s['median_throughput'] for s in by.get(('physical', 1), []) + by.get(('none', 1), [])])
        single[name] = base
        print(f'single-worker enumeration throughput {base:.0f} candidates/s; exec probe {exec_thr(d, "none", 1):.0f} executions/s')
        print('mode      workers  ratio(min of rounds)  cv(max)  cpu/wall(min)  gap(max)  steal')
        for (mode, n) in sorted(by, key=lambda k: (k[0], k[1])):
            xs = by[(mode, n)]
            st = [x['steal_median'] for x in xs if x['steal_median'] is not None]
            print(f'{mode:<9} {n:>6}  {min(x["median_throughput"] for x in xs) / base:>8.3f}             '
                  f'{max(x["cv"] for x in xs):.3f}    {min(x["cpu_per_wall"] for x in xs):.3f}        '
                  f'{max(x["quartile_gap"] for x in xs):.3f}   {max(st) if st else None}')
        dec = d['decision']
        print('decision:', {k: v for k, v in dec.items() if k not in ('table', 'criteria')})
        st = d.get('stability')
        if st:
            jobs = st['jobs']
            print(f'stability: {st["workers"]} concurrent REIs, mode {st["mode"]}, chosen by rule {st["chosen_by_rule"]}')
            att = C.defaultdict(list)
            for j in jobs:
                for r in j['rows']:
                    att[(r['session'], r['phase'], r['task'])].append(r['hidden_ok'])
            flips = sum(len(set(v)) > 1 for v in att.values())
            print(f'  attempts differing across replicates: {flips} of {len(att)} ({100 * flips / max(1, len(att)):.1f} %)')
            for s in [x['session'] for x in jobs[0]['sessions']]:
                solved = [sum(r['hidden_ok'] for r in j['rows'] if r['session'] == s and r['level'] in (1, 2, 3)
                              and r['phase'] in ('learn', 'eval')) for j in jobs]
                probes = [p for j in jobs for x in j['sessions'] if x['session'] == s for p in (x['probe_before'], x['probe_after'])]
                thr = [p['throughput'] for p in probes]
                cpw = [x['clock']['cpu_per_wall'] for j in jobs for x in j['sessions'] if x['session'] == s]
                print(f'  {s}: L1-L3 solves per replicate {solved}; probe {min(thr):.0f}-{max(thr):.0f} '
                      f'(spread {100 * (max(thr) - min(thr)) / S.median(thr):.1f} %); session CPU/wall {min(cpw):.3f}-{max(cpw):.3f}')
            exams = sum(len(x['checks'].get('changed during exam') or {}) for j in jobs for x in j['sessions'])
            print(f'  exam state changes: {exams}')
    if len(single) > 1:
        v = list(single.values())
        print('\n## instances: single-worker throughput', {k: round(x) for k, x in single.items()},
              f'max/min {max(v) / min(v):.3f}')


if __name__ == '__main__':
    main()
