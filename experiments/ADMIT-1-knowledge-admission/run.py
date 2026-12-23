"""ADMIT-1: can REI keep what she learns without it damaging future reasoning? (see PLAN.md). Development families only;
the authors' code is never used (only materialized I/O files: visible cases for REI, hidden cases for scoring).
    python -I run.py OUT_DIR --part pool|frozen|continual [--secs 10] [--workers 15] [--smoke]
        --pool-fams Q0-io.json,... --eval-fams R0-io.json,...

pool       one REI (retention 'all', REI's current default) learns L0 -> L2 of the pool families in order; every solved
           experience (visible cases, program, component, family, level) is written chronologically to pool.json
frozen     Part 1, frozen-pool diagnostic: each arm replays pool.json chronologically under its retention/activation
           (consolidating at the same level boundaries), then, with learning off, solves at SECS per task:
           the pool families' L3 + controls, and the eval families' L1-L3 + controls
             F-A all/all   F-B episodic   F-C procedural   F-D admit (signals only)   F-E admit+canon (signals only)
             F-F admit (signals only) + relevant activation   F-G as F-F with random size-matched activation
continual  Part 2, genuine continual learning over the eval families in order (learn L0-L2, consolidate after each
           level, evaluate L3 + controls with learning off, carry everything to the next family):
             C-A all/all   C-D admit+probation, relevant activation   C-G admit+probation, random size-matched
             C-H admit+probation, all concepts active   and FRESH (a new REI per family, retention 'all')
Realized compute is recorded per phase: reasoning (solve wall time, includes selection), consolidation/admission, replay.
"""
import json, sys, time
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

FROZEN = {'F-A': ('all', 'all', True), 'F-B': ('episodic', 'all', True), 'F-C': ('procedural', 'all', True),
          'F-D': ('admit', 'all', False), 'F-E': ('admit+canon', 'all', False), 'F-F': ('admit', 'relevant', False),
          'F-G': ('admit', 'random', False)}
CONTINUAL = {'C-A': ('all', 'all', True), 'C-D': ('admit', 'relevant', True), 'C-G': ('admit', 'random', True),
             'C-H': ('admit', 'all', True)}
LEVELS = (0, 1, 2, 3, 'control')


def load(p, smoke):
    d = json.load(open(p))
    if smoke:
        d['tasks'] = [t for L in LEVELS for t in [x for x in d['tasks'] if x['level'] == L][:2]]
    return d


def run_task(rei, t, secs):
    t0 = time.perf_counter()
    try: r = rei.solve(t, secs)
    except Exception as e:  # noqa: BLE001  (record, keep the stream alive)
        r = {'program': None, 'via': f'error:{type(e).__name__}', 'ok': lambda c: False}
    return r, time.perf_counter() - t0


def part_pool(cfg):
    from rei.solver import Rei, language
    rei = Rei(); comp = {'reasoning': 0.0, 'consolidation': 0.0}; rows = []
    with language():
        for p in cfg['pool_fams']:
            d = load(p, cfg['smoke'])
            for L in (0, 1, 2):
                for t in [t for t in d['tasks'] if t['level'] == L]:
                    r, w = run_task(rei, t, cfg['secs']); comp['reasoning'] += w
                    if r['program'] is not None:
                        rei.learn(t, r['program'], r['via'], f"{d['family']}:{t['id']}")
                        rei.pool[-1].update(family=d['family'], level=L)
                    rows.append({'family': d['family'], 'task': t['id'], 'level': L, 'fit': r['program'] is not None})
                t0 = time.perf_counter(); rei.consolidate(); comp['consolidation'] += time.perf_counter() - t0
                rei.pool.append({'boundary': True, 'family': d['family'], 'level': L})
    return {'pool': rei.pool, 'rows': rows, 'compute s': comp}


def job_frozen(a):
    arm, eval_path, cfg = a
    from rei.solver import Rei, language
    ret, act, _ = FROZEN[arm]
    rei = Rei(retention=ret, activation=act); rei.probation = False
    pool = json.load(open(cfg['pool']))['pool']; comp = {'replay': 0.0, 'consolidation': 0.0, 'reasoning': 0.0}
    with language():
        t0 = time.perf_counter()
        for it in pool:
            if it.get('boundary'):
                c0 = time.perf_counter(); rei.consolidate(); comp['consolidation'] += time.perf_counter() - c0
            else:
                rei.learn({'cases': it['cases']}, it['program'], it['via'], it['source'])
        comp['replay'] = time.perf_counter() - t0 - comp['consolidation']
        rei.learning = False
        d = load(eval_path, cfg['smoke']); in_pool = d['family'] in cfg['pool_names']
        levels = (3, 'control') if in_pool else (1, 2, 3, 'control')
        rows = []
        for t in [t for t in d['tasks'] if t['level'] in levels]:
            r, w = run_task(rei, t, cfg['secs']); comp['reasoning'] += w
            rows.append({'family': d['family'], 'task': t['id'], 'level': t['level'], 'via': r['via'], 'fit': r['program'] is not None,
                         'hidden_ok': bool(r['program'] is not None and r['ok'](t['hidden'])), 'wall': round(w, 2)})
    from rei import admission as A
    tiers = {k: len(A.names_in(rei, k)) for k in ('probation', 'concept', 'quarantine')} if ret.startswith('admit') else {'library': len(rei.library)}
    return {'arm': arm, 'eval family': d['family'], 'held-in': in_pool, 'rows': rows, 'tiers': tiers,
            'compute s': {k: round(v, 1) for k, v in comp.items()}, 'soft errors': dict(rei.errors)}


def job_continual(a):
    arm, cfg = a
    from rei.solver import Rei, language
    from rei import admission as A
    fams = [load(p, cfg['smoke']) for p in cfg['eval_fams']]
    if arm.startswith('FRESH'):
        fams = [fams[int(arm.split(':')[1])]]
    ret, act, prob = CONTINUAL.get(arm, ('all', 'all', True))
    rei = Rei(retention=ret, activation=act); rei.probation = prob
    rows, comp, tiers = [], {'reasoning': 0.0, 'consolidation': 0.0}, []
    with language():
        for d in fams:
            rei.learning = True
            for L in (0, 1, 2):
                for t in [t for t in d['tasks'] if t['level'] == L]:
                    r, w = run_task(rei, t, cfg['secs']); comp['reasoning'] += w
                    if r['program'] is not None: rei.learn(t, r['program'], r['via'], f"{d['family']}:{t['id']}")
                    rows.append({'family': d['family'], 'task': t['id'], 'level': L, 'fit': r['program'] is not None,
                                 'hidden_ok': bool(r['program'] is not None and r['ok'](t['hidden']))})
                c0 = time.perf_counter(); rei.consolidate(); comp['consolidation'] += time.perf_counter() - c0
            rei.learning = False
            for t in [t for t in d['tasks'] if t['level'] in (3, 'control')]:
                r, w = run_task(rei, t, cfg['secs']); comp['reasoning'] += w
                rows.append({'family': d['family'], 'task': t['id'], 'level': t['level'], 'fit': r['program'] is not None,
                             'hidden_ok': bool(r['program'] is not None and r['ok'](t['hidden']))})
            tiers.append({'family': d['family'], **({k: len(A.names_in(rei, k)) for k in ('probation', 'concept', 'quarantine')}
                                                    if ret.startswith('admit') else {'library': len(rei.library)}), 'promoted': len(rei.promoted)})
    return {'arm': arm, 'rows': rows, 'tiers': tiers, 'compute s': {k: round(v, 1) for k, v in comp.items()}, 'soft errors': dict(rei.errors)}


if __name__ == '__main__':
    a = sys.argv[1:]; out = Path(a[0]); out.mkdir(parents=True, exist_ok=True)
    opt = lambda k, d_: a[a.index(k) + 1] if k in a else d_
    cfg = {'secs': float(opt('--secs', 10)), 'smoke': '--smoke' in a,
           'pool_fams': [x for x in opt('--pool-fams', '').split(',') if x], 'eval_fams': [x for x in opt('--eval-fams', '').split(',') if x]}
    cfg['pool_names'] = [json.load(open(p))['family'] for p in cfg['pool_fams']]
    part = opt('--part', 'pool'); workers = int(opt('--workers', 15)); T0 = time.perf_counter()
    if part == 'pool':
        res = part_pool(cfg); (out / 'pool.json').write_text(json.dumps(res, indent=1))
        print(json.dumps({'pool items': sum(1 for x in res['pool'] if not x.get('boundary')), 'compute s': res['compute s']}))
    elif part == 'frozen':
        cfg['pool'] = str(out / 'pool.json')
        jobs = [(arm, p, cfg) for arm in FROZEN for p in cfg['pool_fams'] + cfg['eval_fams']]
        with Pool(workers, maxtasksperchild=1) as pool:
            res = list(pool.imap_unordered(job_frozen, jobs))
        summ = {arm: {'held-in L3': sum(r['hidden_ok'] for x in res if x['arm'] == arm and x['held-in'] for r in x['rows'] if r['level'] == 3),
                      'transfer L1-L3': sum(r['hidden_ok'] for x in res if x['arm'] == arm and not x['held-in'] for r in x['rows'] if r['level'] in (1, 2, 3)),
                      'controls': sum(r['hidden_ok'] for x in res if x['arm'] == arm for r in x['rows'] if r['level'] == 'control'),
                      'tiers': next((x['tiers'] for x in res if x['arm'] == arm), None),
                      'compute s': {k: round(sum(x['compute s'][k] for x in res if x['arm'] == arm), 1) for k in ('replay', 'consolidation', 'reasoning')}}
                for arm in FROZEN}
        (out / 'frozen.json').write_text(json.dumps({'summary': summ, 'jobs': res, 'total s': round(time.perf_counter() - T0, 1)}, indent=1))
        print(json.dumps(summ, indent=1))
    else:
        jobs = [(arm, cfg) for arm in CONTINUAL] + [(f'FRESH:{i}', cfg) for i in range(len(cfg['eval_fams']))]
        with Pool(workers, maxtasksperchild=1) as pool:
            res = list(pool.imap_unordered(job_continual, jobs))
        fresh = {r['family']: r for x in res if x['arm'].startswith('FRESH') for r in [{'family': x['rows'][0]['family'], 'rows': x['rows']}]}
        def l13(rows, fam): return sum(r['hidden_ok'] for r in rows if r['family'] == fam and r['level'] in (1, 2, 3))
        fams = [json.load(open(p))['family'] for p in cfg['eval_fams']]
        summ = {}
        for x in res:
            if x['arm'].startswith('FRESH'): continue
            per = {f: l13(x['rows'], f) - l13(fresh[f]['rows'], f) for f in fams if f in fresh}
            summ[x['arm']] = {'L1-L3 per family': {f: l13(x['rows'], f) for f in fams}, 'minus fresh': per,
                              'transfer (families after the first)': sum(v for f, v in per.items() if f != fams[0]),
                              'controls': sum(r['hidden_ok'] for r in x['rows'] if r['level'] == 'control'), 'tiers': x['tiers'], 'compute s': x['compute s']}
        summ['FRESH'] = {'L1-L3 per family': {f: l13(fresh[f]['rows'], f) for f in fams if f in fresh},
                         'controls': sum(r['hidden_ok'] for f in fresh for r in fresh[f]['rows'] if r['level'] == 'control')}
        (out / 'continual.json').write_text(json.dumps({'summary': summ, 'jobs': res, 'total s': round(time.perf_counter() - T0, 1)}, indent=1))
        print(json.dumps(summ, indent=1))
