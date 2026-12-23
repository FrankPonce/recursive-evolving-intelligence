"""STUDY-1: can REI invest computation in learning once and benefit repeatedly? (see PLAN.md). Development families only;
the authors' code is used by the evaluator only (concept-acquisition check). Run with `python -I`:
    python -I run.py OUT.json FAMILY.json FAMILY-io.json [...] [--strategies a,b] [--best a] [--tstudy 2400] [--item 120]
        [--workers 15]

Learning phase: the family's L0 -> L2 (44 tasks) in order. Evaluation phase: its L3 and controls at 10 s, learning off.
  A  10 s per task; consolidate after each level
  B  compute-matched inline reasoning: (10 s x 44 + T_study) / 44 per task; consolidate as A
  C  10 s; after each level, study that level's unresolved items with the single best strategy (budget per item
     ITEM, total per family <= T_study); learn the first fit (no epistemic judgement)
  D  10 s; after each level, study unresolved items with the strategy set (ITEM split across strategies, total <=
     T_study); judge hypotheses on REI's own probes; learn SUPPORTED only; consolidate + behavioural dedup
  E  as D, same studying compute, nothing from studying retained
"""
import json, random, sys, time
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
ARMS = ('A', 'B', 'C', 'D', 'E')


def _ins(seed, n, lo, hi, lmin, lmax):
    rng = random.Random(seed); return [[rng.randint(lo, hi) for _ in range(rng.randint(lmin, lmax))] for _ in range(n)]


def make_strategies():
    from rei.solver import ab_ctx, _fits
    from rei import deduce as D
    from rei.decompose2_patch import patched
    from exnihilo import reasoning
    from exnihilo.cosmos import execute

    def own(name, fn):
        def strat(rei, task, secs):
            with ab_ctx(), rei._named():
                try: p = fn(rei, task, secs)
                except Exception: p = None                                   # noqa: BLE001
                p = p if p is not None and _fits(p, task['cases']) else None

            def run(q, x):
                with ab_ctx(), rei._named(): return execute(q, x, {})
            return p, run
        strat.__name__ = name; return strat

    def peer(name, pname, fix):
        def strat(rei, task, secs):
            with rei._named():
                try:
                    if fix:
                        with patched(): a = reasoning.run(pname, rei.g, task, secs)
                    else: a = reasoning.run(pname, rei.g, task, secs)
                    p = a['program']
                except Exception: p = None                                   # noqa: BLE001

            def run(q, x):
                with rei._named(): return reasoning.executor(pname, rei.g, q)(x)
            return p, run
        strat.__name__ = name; return strat
    return {'deduce': own('deduce', lambda r, t, s: D.deduce(t, [[n, ['input']] for n in r.names()], s)),
            'bidir': own('bidir', lambda r, t, s: r._bidir(t, [], s)),
            'dec1': peer('dec1', 'decompose-v1', False), 'dec2fix': peer('dec2fix', 'decompose-v2', True),
            'dec2ndfix': peer('dec2ndfix', 'decompose-v2-nd', True)}


def dedupe(rei):
    """Consolidation for D: library entries with identical behaviour on REI's own probes are merged (smallest kept)."""
    from rei.solver import ab_ctx, lib_name
    from rei.study import probe_inputs
    from exnihilo.cosmos import execute, dump, size
    probes = probe_inputs([{'input': x, 'output': None} for x in _ins('dedupe', 12, 0, 99, 3, 9)], n=40)
    seen, keep = {}, []
    with ab_ctx(), rei._named():
        for e in sorted(rei.library, key=lambda q: (size(q), dump(q))):
            sig = []
            for x in probes:
                try: sig.append(dump(execute(e, x, {})))
                except Exception: sig.append('err')                          # noqa: BLE001
            if tuple(sig) in seen: continue
            seen[tuple(sig)] = 1; keep.append(e)
    keepset = rei.closure({lib_name(e) for e in keep})          # entries called by kept entries' bodies stay too
    before = len(rei.library)
    rei.library = [e for e in rei.library if lib_name(e) in keepset]
    return before - len(rei.library)


def stream(job):
    fam_path, io_path, arm, cfg = job
    from rei.solver import Rei, language, ab_ctx, ERR
    from rei import study as S
    from exnihilo.cosmos import execute, dump
    fam = json.load(open(fam_path, encoding='utf-8-sig')); d = json.load(open(io_path)); env = {}
    for s in fam['concepts'].values(): exec(s, env)
    strats = make_strategies()
    rei = Rei(); rows = []; comp = {'reasoning': 0.0, 'studying': 0.0, 'consolidation': 0.0}; study_log = []
    learn_tasks = [t for t in d['tasks'] if t['level'] in (0, 1, 2)]
    base = cfg['secs']
    per_task = base if arm != 'B' else (base * len(learn_tasks) + cfg['tstudy']) / len(learn_tasks)
    left = cfg['tstudy']
    with language():
        for L in (0, 1, 2):
            pend = []
            for t in [t for t in d['tasks'] if t['level'] == L]:
                t0 = time.perf_counter(); r = rei.solve(t, per_task); w = time.perf_counter() - t0; comp['reasoning'] += w
                if r['program'] is not None: rei.learn(t, r['program'], r['via'], t['id'])
                else: pend.append(t)
                rei.observe(t['id'], r['program'] is not None, r['via'], round(w, 2), task=t if arm in ('C', 'D', 'E') else None)
                rows.append({'phase': 'learn', 'task': t['id'], 'level': L, 'fit': r['program'] is not None,
                             'hidden_ok': bool(r['program'] is not None and r['ok'](t['hidden']))})
            if arm in ('C', 'D', 'E') and left > 0:
                share = left / (3 - L)                                 # spread what remains over the remaining levels
                n_items = max(1, int(share // cfg['item']))
                use = [strats[cfg['best']]] if arm == 'C' else [strats[s] for s in cfg['strategies']]
                per = cfg['item'] / len(use)
                t0 = time.perf_counter()
                if arm == 'C':
                    rep = _study_first_fit(rei, S, per, use, n_items)
                else:
                    rep = S.study(rei, per, use, max_items=n_items, learn=(arm == 'D'))
                spent = time.perf_counter() - t0; comp['studying'] += spent; left -= spent; study_log.append(dict(rep, level=L))
            t0 = time.perf_counter(); rei.consolidate()
            if arm == 'D': study_log.append({'level': L, 'dedupe removed': dedupe(rei)})
            comp['consolidation'] += time.perf_counter() - t0
        acq = {}
        for c in sorted(fam['concepts']):
            res = {}
            for tag, ins in (('raw', _ins(f'{c}:raw', 50, 0, 99, 3, 9)), ('wide', _ins(f'{c}:wide', 50, -50, 250, 0, 12))):
                try: want = [env[c](list(x)) for x in ins]
                except Exception: res[tag] = None; continue                 # noqa: BLE001
                hit = False
                with ab_ctx(), rei._named():
                    for e in rei.library:
                        try:
                            if all(dump(execute(e, x, {})) == dump(w) for x, w in zip(ins, want)): hit = True; break
                        except ERR: pass
                res[tag] = hit
            acq[c] = res
        for t in [t for t in d['tasks'] if t['level'] in (3, 'control')]:
            r = rei.solve(t, base)
            rows.append({'phase': 'eval', 'task': t['id'], 'level': t['level'], 'fit': r['program'] is not None, 'via': r['via'],
                         'hidden_ok': bool(r['program'] is not None and r['ok'](t['hidden']))})
    items = (rei.g.state['rei'].get('study') or {}).get('items', {})
    return {'family': d['family'], 'arm': arm, 'rows': rows, 'acquired': acq, 'library': len(rei.library),
            'compute s': {k: round(v, 1) for k, v in comp.items()}, 'study log': study_log,
            'queue': {s: sum(1 for v in items.values() if v['status'] == s) for s in S.STATUSES}, 'soft errors': dict(rei.errors)}


def _study_first_fit(rei, S, per, use, n_items):
    """Arm C: no epistemic judgement; the first fitting program is learned."""
    items = S._state(rei); todo = [k for k, v in items.items() if v['status'] == 'unresolved'][:n_items]; got = 0
    for iid in todo:
        it = items[iid]; task = {'cases': it['cases']}
        p, _ = use[0](rei, task, per)
        it['attempts'].append({'mode': 'studying', 'strategy': use[0].__name__, 'fit': p is not None})
        if p is not None:
            it['status'] = 'supported'; rei.learn(task, p, 'studying', f"study {it['source']}"); got += 1
    return {'studied': len(todo), 'learned': got}


if __name__ == '__main__':
    a = sys.argv[1:]; out = a[0]
    opt = lambda k, d_: a[a.index(k) + 1] if k in a else d_
    cfg = {'strategies': opt('--strategies', 'deduce,bidir,dec2fix').split(','), 'best': opt('--best', 'bidir'),
           'tstudy': float(opt('--tstudy', 2400)), 'item': float(opt('--item', 120)), 'secs': float(opt('--secs', 10))}
    files = [x for i, x in enumerate(a[1:], 1) if x.endswith('.json') and not a[i - 1].startswith('--')]
    pairs = list(zip(files[0::2], files[1::2])); workers = int(opt('--workers', 15))
    with Pool(workers, maxtasksperchild=1) as pool:
        res = list(pool.imap_unordered(stream, [(f, io, arm, cfg) for f, io in pairs for arm in ARMS]))
    summ = {}
    for arm in ARMS:
        X = [x for x in res if x['arm'] == arm]; R = [r for x in X for r in x['rows'] if r['phase'] == 'eval']
        A = [v for x in X for v in x['acquired'].values()]
        summ[arm] = {'L3': sum(r['hidden_ok'] for r in R if r['level'] == 3), 'control': sum(r['hidden_ok'] for r in R if r['level'] == 'control'),
                     'learn-phase solved': sum(r['hidden_ok'] for x in X for r in x['rows'] if r['phase'] == 'learn'),
                     'acquired raw': sum(bool(v.get('raw')) for v in A), 'acquired wide': sum(bool(v.get('wide')) for v in A),
                     'library': sum(x['library'] for x in X), 'compute s': {k: round(sum(x['compute s'][k] for x in X), 1) for k in ('reasoning', 'studying', 'consolidation')}}
    ok = {(x['family'], r['task'], x['arm']): r['hidden_ok'] for x in res for r in x['rows'] if r['phase'] == 'eval' and r['level'] == 3}
    def paired(p, q):
        keys = sorted({(f, t) for f, t, arm in ok if arm == p}); dd = [int(ok[(f, t, p)]) - int(ok[(f, t, q)]) for f, t in keys]
        return {'diff': sum(dd), 'wins': dd.count(1), 'losses': dd.count(-1)}
    pr = {f'{p} - {q} (L3)': paired(p, q) for p, q in (('D', 'A'), ('D', 'B'), ('D', 'E'), ('C', 'A'), ('D', 'C'), ('B', 'A'))}
    Path(out).write_text(json.dumps({'config': cfg, 'summary': summ, 'paired': pr, 'streams': res}, indent=1))
    print(json.dumps({'summary': summ, 'paired': pr}, indent=1))
