"""CARRY-1 post-run analysis (written after the run; the frozen summary is in results/carry1.json['summary']).

Usage: python analyze.py results/carry1.json ../CTX-1-context/results/ctx1.json

Reports, per arm and replicate: L1-L3 solves per session (the runner's measure: learn + eval, levels 1-3),
recorded witness paths at each session's start/end, summed per-task wall time, a per-session speed index,
the replicate flip rate, the S1B cascade, and CTX-1's FRESH/LOCAL sequences against CARRY-1's A and E.
"""
import collections as C, json, statistics as S, sys

c2 = json.load(open(sys.argv[1])); c1 = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else None
NAMES = [s['name'] for s in c2['stream']]; ARMS = 'AWBDE'; JOBS = {(j['arm'], j['rep']): j for j in c2['jobs']}
RUNS = [(a, k) for a in ARMS for k in range(c2['reps'])]

def l13(rows, s):
    return sum(r['hidden_ok'] for r in rows if r['session'] == s and r['phase'] in ('learn', 'eval') and r['level'] in (1, 2, 3))

print('## L1-L3 per session', NAMES, '| sessions 2-7')
for a, k in RUNS:
    v = [l13(JOBS[a, k]['rows'], s) for s in NAMES]; print(a, k, v, '|', sum(v[1:]))

print('\n## recorded witness paths (start, end) per session')
for a, k in RUNS:
    p = {c['session']: (c['recorded solution paths at start'], c['recorded solution paths at end']) for c in JOBS[a, k]['checks']}
    print(a, k, [p[s] for s in NAMES])

print('\n## compute: summed per-task wall (s), tasks')
for a in ARMS:
    print(a, [round(sum(r['wall'] for r in JOBS[a, k]['rows'])) for k in range(c2['reps'])], len(JOBS[a, 0]['rows']))
print('machine wall (s):', c2['total s'])

# speed index: deduce solves (> 0.3 s in every run) that every run found; wall / fastest run; median per session
by = C.defaultdict(dict)
for (a, k), j in JOBS.items():
    for r in j['rows']:
        if r['via'] == 'deduce' and r['fit']: by[r['session'], r['phase'], r['task']][a, k] = r['wall']
common = {s: [t for t, v in by.items() if t[0] == s and len(v) == len(RUNS) and min(v.values()) > 0.3] for s in NAMES}
print('\n## speed index per session (1.0 = fastest run; tasks used:', [len(common[s]) for s in NAMES], ')')
fast = 0
for a, k in RUNS:
    v = [round(S.median(by[t][a, k] / min(by[t].values()) for t in common[s]), 2) for s in NAMES]
    fast += sum(x < 1.2 for x in v); print(a, k, v)
print('fast session-runs (index < 1.2):', fast, 'of', len(RUNS) * len(NAMES))

att = C.defaultdict(list)
for (a, k), j in JOBS.items():
    for r in j['rows']: att[a, r['session'], r['phase'], r['task']].append(r['hidden_ok'])
flips = {a: sum(len(set(v)) > 1 for t, v in att.items() if t[0] == a) for a in ARMS}
print('\n## attempts differing across replicates within an arm:', sum(flips.values()), 'of', len(att), flips)

print('\n## S1B: first learning tasks (via, wall) and the pivotal S1-B-L0-09')
for a, k in RUNS:
    L = [r for r in JOBS[a, k]['rows'] if r['session'] == 'S1B' and r['phase'] == 'learn']
    piv = next(r for r in L if r['task'] == 'S1-B-L0-09')
    print(a, k, 'L0-05', L[4]['wall'], 'L0-08', L[7]['wall'], '| L0-09', piv['via'], piv['wall'], '| S1B L1-L3', l13(JOBS[a, k]['rows'], 'S1B'))

if c1:
    def seq(rows, s): return ''.join('1' if r['fit'] else '0' for r in rows if r['session'] == s)
    J1 = {x['arm']: x for x in c1['jobs']}
    fresh = {x['rows'][0]['session']: x for a, x in J1.items() if a.startswith('FRESH')}
    print('\n## CTX-1 vs CARRY-1, L1-L3 sessions 2-7: CTX-1 FRESH',
          sum(l13(fresh[s]['rows'], s) for s in NAMES[1:]), 'LOCAL', sum(l13(J1['LOCAL']['rows'], s) for s in NAMES[1:]))
    for s in ('S0B', 'S3A'):
        print('--', s, '(task-by-task fits)')
        print('CTX-1 FRESH', seq(fresh[s]['rows'], s)); print('CTX-1 LOCAL', seq(J1['LOCAL']['rows'], s))
        for a in 'AE':
            for k in range(c2['reps']): print(f'CARRY {a}{k}  ', seq(JOBS[a, k]['rows'], s))
