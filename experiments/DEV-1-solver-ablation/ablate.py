"""DEV-1: which solver should REI's learning loop use? Development ablation on fresh development families (see PLAN.md).

One stream per (family, arm), one process each (maxtasksperchild=1), tasks in curriculum order 0 -> 1 -> 2 -> 3 ->
controls, the same wall budget per task. Libraries are fixed within a level and grow after levels 0, 1 and 2 (AB-1/AB-2
rule, K = 12); semantic memory (REI arms) grows after every task. A task counts as solved if the first program that
fits its 8 visible cases also fits its 8 hidden cases. Development material only; never run on a sealed family.

  ab2:none        AB-2 'full' solver (experiments/AB-2-search-reach/solvers.py), no library
  ab2:recursive   the same with AB-2's recursive library (AB-2's winning configuration)
  reibest         REI-best alone through rei.solver (checkpoint 14, BESTD, language v2, in-stream memory)
  rei:none        rei.solver.Rei: deduce -> bidir -> REI-best, memory, no library
  rei:recursive   rei.solver.Rei with the recursive library (REI's default configuration)
DEV-2 arms (experiments/DEV-2-adaptive-shares/PLAN.md), Rei with the recursive library and a time-allocation policy:
  rei:libshare    hand-set shares: deduce 25 %, bidir 50 %, REI-best the rest
  rei:adaptive    shares learned in-stream from which component solved REI's earlier tasks (Rei.shares)
DEV-3 arm (experiments/DEV-3-named-abstractions/PLAN.md):
  rei:named       Rei with the recursive library as NAMED operators (abstraction='named') instead of inlined bodies
LIFE-2 arm (experiments/LIFE-2-relevance/PLAN.md):
  rei:relevant    rei:named + relevance (top-k entries offered per task) and forgetting (unused entries archived)

    python ablate.py IO.json [IO.json ...] --out OUT.json [--secs 10] [--workers 5] [--arms a,b,...]
"""
import json, random, sys, time
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent; REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))
ARMS = ('ab2:none', 'ab2:recursive', 'reibest', 'rei:none', 'rei:recursive')
ALL_ARMS = ARMS + ('rei:libshare', 'rei:adaptive', 'rei:named', 'rei:relevant')
LEVELS = (0, 1, 2, 3, 'control')


def _ab2_stream(fam, arm, tasks, secs):
    sys.path.insert(0, str(REPO / 'experiments' / 'AB-2-search-reach'))
    import loop as LP, solvers as SV
    SV.setup('full'); lib, sols, rows, growth = [], [], [], []
    for L in LEVELS:
        for t in [t for t in tasks if t['level'] == L]:
            t0 = time.perf_counter()
            with LP.installed(LP.A4), LP.higher_installed(LP.HIGHER_OPS):
                try: p = SV.solve('full', t, lib if arm.endswith('recursive') else [], secs)
                except SV.D.ERR: p = None
                ok = p is not None and LP.fits(p, t['hidden'])
            if p is not None: sols.append(p)
            rows.append({'family': fam, 'arm': arm, 'task': t['id'], 'level': L, 'via': 'ab2' if p is not None else None,
                         'fit': p is not None, 'hidden_ok': ok, 'wall': round(time.perf_counter() - t0, 2)})
        if arm.endswith('recursive') and L in (0, 1, 2):
            before = list(lib); lib = LP.add_new(before, sols, LP.K)
            growth.append({'added': len(lib) - len(before), 'built on earlier': sum(LP.built_on(e, before) for e in lib[len(before):])})
    return rows, growth, len(lib)


def _rei_stream(fam, arm, tasks, secs):
    from rei.solver import Rei, language
    policy = {'rei:libshare': 'libshare', 'rei:adaptive': 'adaptive'}.get(arm, 'fixed')
    rei = Rei(library=arm in ('rei:recursive', 'rei:libshare', 'rei:adaptive', 'rei:named', 'rei:relevant'), policy=policy,
              abstraction='named' if arm in ('rei:named', 'rei:relevant') else 'inline',  # explicit: DEV-1/2 arms stay inline
              relevance=arm == 'rei:relevant',
              components=('reibest',) if arm == 'reibest' else ('deduce', 'bidir', 'reibest'))
    rows = []
    with language():
        for L in LEVELS:
            for t in [t for t in tasks if t['level'] == L]:
                t0 = time.perf_counter()
                try: r = rei.solve(t, secs)
                except Exception as e:  # noqa: BLE001  (development stream: record, do not crash)
                    r = {'program': None, 'via': f'error:{type(e).__name__}', 'ok': lambda c: False}
                ok = r['program'] is not None and r['ok'](t['hidden'])
                if r['program'] is not None: rei.learn(t, r['program'], r['via'], t['id'])
                rows.append({'family': fam, 'arm': arm, 'task': t['id'], 'level': L, 'via': r['via'],
                             'fit': r['program'] is not None, 'hidden_ok': ok, 'wall': round(time.perf_counter() - t0, 2)})
            if L in (0, 1, 2): rei.consolidate()
    rounds = rei.rounds + ([{'final shares': {k: round(v, 3) for k, v in rei.shares().items()}}] if policy == 'adaptive' else [])
    rounds = rounds + ([{'soft errors': rei.errors}] if rei.errors else [])
    return rows, rounds, len(rei.library)


def stream(a):
    fam, arm, tasks, secs = a
    rows, growth, nlib = (_ab2_stream if arm.startswith('ab2') else _rei_stream)(fam, arm, tasks, secs)
    return {'family': fam, 'arm': arm, 'rows': rows, 'growth': growth, 'library': nlib}


def paired(rows, a, b, levels):
    ok = {(r['family'], r['task'], r['arm']): r['hidden_ok'] for r in rows if r['level'] in levels}
    keys = sorted({(f, t) for f, t, arm in ok if arm == a and (f, t, b) in ok})
    d = [int(ok[(f, t, a)]) - int(ok[(f, t, b)]) for f, t in keys]
    rng = random.Random(0); boots = sorted(sum(rng.choice(d) for _ in d) for _ in range(4000)) if d else [0]
    fams = sorted({f for f, _ in keys})
    return {'diff': sum(d), 'n': len(d), 'wins': d.count(1), 'losses': d.count(-1),
            'boot95': [boots[100], boots[3899]] if len(boots) > 3899 else None,
            'per family': {f: sum(int(ok[(f, t, a)]) - int(ok[(f, t, b)]) for f2, t in keys if f2 == f) for f in fams}}


if __name__ == '__main__':
    argv = sys.argv[1:]; opt = lambda k, d: type(d)(argv[argv.index(k) + 1]) if k in argv else d
    files = [x for i, x in enumerate(argv) if x.endswith('.json') and (i == 0 or not argv[i - 1].startswith('--'))]
    out, secs, workers = opt('--out', 'dev1-out.json'), opt('--secs', 10.0), opt('--workers', 5)
    arms = opt('--arms', ','.join(ARMS)).split(',')
    bad = [a for a in arms if a not in ALL_ARMS]
    if bad: sys.exit(f'unknown arms {bad}')
    fams = {}
    for f in files:
        d = json.load(open(f)); fams[d['family']] = d
    jobs = [(fm, a, d['tasks'], secs) for fm, d in fams.items() for a in arms]
    T0 = time.perf_counter()
    with Pool(workers, maxtasksperchild=1) as pool:
        res = list(pool.imap_unordered(stream, jobs))
    rows = [r for s in res for r in s['rows']]
    solved = {fm: {a: {str(L): sum(r['hidden_ok'] for r in rows if r['family'] == fm and r['arm'] == a and r['level'] == L) for L in LEVELS}
                   for a in arms} for fm in fams}
    total = {a: {str(L): sum(solved[fm][a][str(L)] for fm in fams) for L in LEVELS} for a in arms}
    comps = [('rei:recursive', 'ab2:recursive', (1, 2, 3)), ('rei:recursive', 'rei:none', (2, 3)), ('ab2:recursive', 'ab2:none', (2, 3)),
             ('rei:none', 'reibest', (1, 2, 3)), ('rei:none', 'ab2:none', (1, 2, 3)), ('rei:recursive', 'ab2:recursive', ('control',)),
             ('rei:adaptive', 'rei:recursive', (1, 2, 3)), ('rei:libshare', 'rei:recursive', (1, 2, 3)), ('rei:adaptive', 'rei:none', (2, 3)),
             ('rei:libshare', 'rei:none', (2, 3)), ('rei:adaptive', 'rei:libshare', (1, 2, 3)),
             ('rei:named', 'rei:recursive', (3,)), ('rei:named', 'rei:recursive', (1, 2, 3)), ('rei:named', 'rei:none', (2, 3)),
             ('rei:named', 'rei:recursive', ('control',)), ('rei:relevant', 'rei:named', (1, 2, 3)), ('rei:relevant', 'rei:named', ('control',))]
    pr = {f"{a} - {b} (levels {','.join(map(str, L))})": paired(rows, a, b, L) for a, b, L in comps if a in arms and b in arms}
    via = {a: {} for a in arms}
    for r in rows:
        if r['hidden_ok']: via[r['arm']][r['via']] = via[r['arm']].get(r['via'], 0) + 1
    result = {'secs': secs, 'workers': workers, 'families': {fm: {'source sha256': d['source sha256'], 'solved': solved[fm]} for fm, d in fams.items()},
              'total': total, 'paired': pr, 'solved via': via,
              'library': {f"{s['family']}/{s['arm']}": {'size': s['library'], 'growth': s['growth']} for s in res if s['growth']},
              'total s': round(time.perf_counter() - T0, 1)}
    Path(out).write_text(json.dumps(dict(result, rows=rows), indent=1))
    print(json.dumps(result, indent=1))
