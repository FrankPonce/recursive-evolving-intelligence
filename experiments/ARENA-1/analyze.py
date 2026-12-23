"""ARENA-1 verdicts (the rule is in PLAN.md section 5). Reads run files, prints counts only (no task content, no programs).

    python3 -I analyze.py smoke DIR        pass or fail of the smoke run
    python3 -I analyze.py repro DIR        reproduction gate: CrossBeam under its published settings
    python3 -I analyze.py full DIR         the frozen comparison
Run files: rei-<limit>-r<k>.jsonl, cbgpu-60-r<k>.jsonl, cbcpu-60-r0.jsonl, repro-<set>-s<seed>.jsonl.
"""
import json
import math
import statistics
import sys
from pathlib import Path

CURVE, PRIMARY, ALPHA = (1, 3, 10, 30, 60), 30, 0.05
REPRO = (92.4, 98.4)             # published five-seed mean 95.4 of 127, plus or minus 3
MAX_LOST = 3                     # tasks lost to adapter failures in one primary run before the verdict is withheld


def load(path):
    rows = [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]
    if not rows or not rows[-1].get('footer'): raise SystemExit(f'{path}: incomplete run')
    body = {r['id']: r for r in rows if 'id' in r}
    if len(body) != rows[0]['n_tasks']: raise SystemExit(f'{path}: {len(body)} rows, {rows[0]["n_tasks"]} tasks')
    return rows[0], body


def solved(r, limit):
    return bool(r.get('found') and r.get('fit') and r['wall_s'] <= limit + min(1.0, 0.05 * limit))


def majority(runs, test):
    """per task: did more than half of the runs pass (the median of the three outcomes)"""
    return {i: sum(test(r[i]) for r in runs) * 2 > len(runs) for i in runs[0]}


def mcnemar(b, c):
    """two-sided exact p for b wins and c losses"""
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def verdict(rei_runs, other_runs, limit=PRIMARY):
    a, b = majority(rei_runs, lambda r: solved(r, limit)), majority(other_runs, lambda r: solved(r, limit))
    if a.keys() != b.keys(): raise SystemExit('the systems ran different tasks')
    wins, losses = sum(a[i] and not b[i] for i in a), sum(b[i] and not a[i] for i in a)
    ta, tb = [sum(solved(r, limit) for r in x.values()) for x in rei_runs], [sum(solved(r, limit) for r in x.values()) for x in other_runs]
    ma, mb, p = statistics.median(ta), statistics.median(tb), mcnemar(wins, losses)
    lost = max(sum('error' in r for r in x.values()) for x in rei_runs + other_runs)
    if lost > MAX_LOST: v = 'WITHHELD (adapter failures)'
    elif p < ALPHA and wins > losses and ma > mb: v = 'REI AHEAD'
    elif p < ALPHA and losses > wins and mb > ma: v = 'REI BEHIND'
    else: v = 'NO CLEAR DIFFERENCE'
    return {'verdict': v, 'tasks': len(a), 'rei_runs': ta, 'other_runs': tb, 'rei_median': ma, 'other_median': mb,
            'only_rei': wins, 'only_other': losses, 'both': sum(a[i] and b[i] for i in a), 'p': p, 'most_lost_in_a_run': lost}


def where(rei_runs, other_runs, limit=PRIMARY):
    """both / only REI / only the other / neither, by task set and by number of inputs (majority of runs; counts only)"""
    a, b = majority(rei_runs, lambda r: solved(r, limit)), majority(other_runs, lambda r: solved(r, limit)); out = {}
    for i, r in rei_runs[0].items():
        cell = {(1, 1): 'both', (1, 0): 'only_rei', (0, 1): 'only_other', (0, 0): 'neither'}[(int(a[i]), int(b[i]))]
        for key in (f"set {r['set']}", f"{r['n_inputs']} input(s)"):
            d = out.setdefault(key, dict(both=0, only_rei=0, only_other=0, neither=0)); d[cell] += 1
    return out


def describe(rows, limit):
    ok = [r for r in rows.values() if solved(r, limit)]; new = [r for r in ok if r['n_new_hidden']]
    s = sorted(r['wall_s'] for r in ok)
    return {'solved': len(ok), 'by_set': {k: sum(r['set'] == k for r in ok) for k in sorted({r['set'] for r in rows.values()})},
            'with_new_hidden': len(new), 'hidden_pass': sum(bool(r['hidden']) for r in new), 'wrong_fits': sum(not r['hidden'] for r in new),
            'no_program': sum(not r.get('found') for r in rows.values()), 'late': sum(bool(r.get('found')) and not solved(r, limit) and bool(r.get('fit')) for r in rows.values()),
            'program_misfits_visible': sum(bool(r.get('found')) and not r.get('fit') for r in rows.values()),
            'strict_solved': sum(r['wall_s'] <= limit for r in ok), 'median_solve_s': s[len(s) // 2] if s else None,
            'wall_h': round(sum(r.get('wall_s') or 0 for r in rows.values()) / 3600, 3), 'cpu_h': round(sum(r.get('cpu_s') or 0 for r in rows.values()) / 3600, 3),
            'rss_peak_mb': max((r.get('rss_peak_mb') or 0 for r in rows.values()), default=None), 'gpu_peak_mb': max((r.get('gpu_peak_mb') or 0 for r in rows.values()), default=None),
            'unrepresentable': sum('unrepresentable' in r for r in rows.values()), 'lost': sum('error' in r for r in rows.values()),
            'checks_disagree': sum(k + '_own' in r and r[k + '_own'] != r.get(k) for r in rows.values() for k in ('fit', 'hidden'))}


def smoke(d):
    bad = []
    for f in sorted(d.glob('*.jsonl')):
        h, rows = load(f); lim = h['limit']; s = describe(rows, lim); print(f.name, json.dumps(s))
        if s['lost']: bad.append(f'{f.name}: {s["lost"]} tasks lost')
        if not s['solved']: bad.append(f'{f.name}: nothing solved')
        if s['program_misfits_visible'] or s['checks_disagree']: bad.append(f'{f.name}: a returned program does not reproduce its examples, or two checks disagree')
        if any((r.get('wall_s') or 0) > lim + 2 for r in rows.values()): bad.append(f'{f.name}: time limit not kept')
        if 'gpu' in f.name and not s['gpu_peak_mb']: bad.append(f'{f.name}: GPU not used')
    need = {'rei-strings', 'rei-lists', 'cbgpu-strings', 'cbcpu-strings', 'cbgpu-capped'}
    miss = need - {f.stem for f in d.glob('*.jsonl')}
    if miss: bad.append(f'missing runs {sorted(miss)}')
    print('SMOKE', 'FAIL: ' + '; '.join(bad) if bad else 'PASS'); return 1 if bad else 0


def repro(d):
    tot = []
    for seed in range(1, 6):
        n = 0
        for s in ('sygus', 'new'):
            h, rows = load(d / f'repro-{s}-s{seed}.jsonl'); n += sum(bool(r.get('found') and r.get('fit')) for r in rows.values())
        tot.append(n)
    m = statistics.mean(tot); ok = REPRO[0] <= m <= REPRO[1]
    print('REPRODUCTION', json.dumps({'totals': tot, 'mean': m, 'published': 95.4, 'accept': REPRO}), 'PASS' if ok else 'FAIL'); return 0 if ok else 1


def full(d):
    if repro(d): print('VERDICT WITHHELD: the published result was not reproduced'); return 1
    rei = [load(d / f'rei-30-r{k}.jsonl')[1] for k in range(3)]; gpu = [load(d / f'cbgpu-60-r{k}.jsonl')[1] for k in range(3)]
    print('PRIMARY 127 tasks, 30 s, visible examples', json.dumps(verdict(rei, gpu)))
    for k, v in sorted(where(rei, gpu).items()): print('  WHERE', k, json.dumps(v))
    for name, runs in (('REI', rei), ('CrossBeam GPU', gpu)):
        for k, r in enumerate(runs): print(name, 'run', k, 'at 30 s', json.dumps(describe(r, 30)))
        hp = majority(runs, lambda r: solved(r, 30) and r['n_new_hidden'] > 0 and bool(r['hidden']))
        print(name, 'new set, passes hidden cases (majority of runs)', sum(v for i, v in hp.items() if runs[0][i]['set'] == 'new'), 'of 38')
    cpu = load(d / 'cbcpu-60-r0.jsonl')[1]
    print('CURVE solved within', CURVE)
    print('  REI (one run per limit; median of 3 at 30)', [statistics.median(sum(solved(x, 30) for x in r.values()) for r in rei) if L == 30
                                                          else sum(solved(x, L) for x in load(d / f'rei-{L}-r0.jsonl')[1].values()) for L in CURVE])
    print('  CrossBeam GPU (median of 3 runs)', [statistics.median(sum(solved(x, L) for x in r.values()) for r in gpu) for L in CURVE])
    print('  CrossBeam CPU, one core (one run)', [sum(solved(x, L) for x in cpu.values()) for L in CURVE])
    return 0


if __name__ == '__main__':
    sys.exit({'smoke': smoke, 'repro': repro, 'full': full}[sys.argv[1]](Path(sys.argv[2])))
