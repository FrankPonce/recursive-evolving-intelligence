"""DEV-4: decompose-v2 inside REI, compute-matched (see PLAN.md). Development families only. The authors' code is used
ONLY by the evaluator (concept-acquisition check), never by REI. Run with `python -I` from a folder outside the repo:
    python -I run.py OUT.json FAMILY.json FAMILY-io.json [FAMILY.json FAMILY-io.json ...] [--workers 5]
Arms differ only in REI-best's decomposition peer (same plan shares, same 10 s per task):
  BESTD          decompose-v1 (REI's default)
  BESTD2         decompose-v2 as imported
  BESTD2+fix     decompose-v2 with the completeness fix of its conditional search (rei/decompose2_patch.py)
  BESTD2nd+fix   the same without COGITO v0 deliberation
Per (family, arm): one stream L0 -> L3, controls (library grows after L0, L1, L2). After L2's consolidation, each author
concept is checked against her library: `raw` = an entry equals it on 50 random inputs like the curriculum's (3-9
values in 0..99); `wide` = also on 50 inputs outside that range (0-12 values in -50..250).
"""
import json, random, sys, time
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
ARMS = ('BESTD', 'BESTD2', 'BESTD2+fix', 'BESTD2nd+fix')
LEVELS = (0, 1, 2, 3, 'control')


def _inputs(seed, n, lo, hi, lmin, lmax):
    rng = random.Random(seed); return [[rng.randint(lo, hi) for _ in range(rng.randint(lmin, lmax))] for _ in range(n)]


def stream(job):
    fam_path, io_path, arm = job
    from rei.solver import Rei, language, ab_ctx, ERR
    from exnihilo.cosmos import execute, dump
    fam = json.load(open(fam_path, encoding='utf-8-sig')); d = json.load(open(io_path)); env = {}
    for s in fam['concepts'].values(): exec(s, env)
    rei = Rei(reibest=arm); rows = []; acq = {}
    with language():
        for L in LEVELS:
            for t in [t for t in d['tasks'] if t['level'] == L]:
                t0 = time.perf_counter()
                try: r = rei.solve(t, 10.0)
                except Exception as e:  # noqa: BLE001  (record, keep the stream alive)
                    r = {'program': None, 'via': f'error:{type(e).__name__}', 'ok': lambda c: False}
                ok = bool(r['program'] is not None and r['ok'](t['hidden']))
                if r['program'] is not None: rei.learn(t, r['program'], r['via'], t['id'])
                rows.append({'task': t['id'], 'level': L, 'via': r['via'], 'fit': r['program'] is not None, 'hidden_ok': ok,
                             'wall': round(time.perf_counter() - t0, 2)})
            if L in (0, 1, 2): rei.consolidate()
            if L == 2:
                for c in sorted(fam['concepts']):
                    res = {}
                    for tag, ins in (('raw', _inputs(f'{c}:raw', 50, 0, 99, 3, 9)), ('wide', _inputs(f'{c}:wide', 50, -50, 250, 0, 12))):
                        try: want = [env[c](list(x)) for x in ins]
                        except Exception: res[tag] = None; continue      # concept undefined there (e.g. empty list)
                        hit = False
                        with ab_ctx(), rei._named():
                            for e in rei.library:
                                try:
                                    if all(dump(execute(e, x, {})) == dump(w) for x, w in zip(ins, want)): hit = True; break
                                except ERR: pass
                        res[tag] = hit
                    acq[c] = res
    return {'family': d['family'], 'arm': arm, 'rows': rows, 'acquired': acq, 'library': len(rei.library), 'soft errors': dict(rei.errors)}


if __name__ == '__main__':
    a = sys.argv[1:]; out = a[0]; workers = int(a[a.index('--workers') + 1]) if '--workers' in a else 5
    files = [x for x in a[1:] if x.endswith('.json')]; pairs = list(zip(files[0::2], files[1::2]))
    with Pool(workers, maxtasksperchild=1) as pool:
        res = list(pool.imap_unordered(stream, [(f, io, arm) for f, io in pairs for arm in ARMS]))
    summ = {}
    for arm in ARMS:
        R = [r for x in res if x['arm'] == arm for r in x['rows']]
        A = [v for x in res if x['arm'] == arm for v in x['acquired'].values()]
        summ[arm] = {**{f'L{L}' if L != 'control' else 'control': sum(r['hidden_ok'] for r in R if r['level'] == L) for L in LEVELS},
                     'acquired raw': sum(bool(v.get('raw')) for v in A), 'acquired wide': sum(bool(v.get('wide')) for v in A), 'concepts': len(A),
                     'wrong generalizations': sum(r['fit'] and not r['hidden_ok'] for r in R)}
    ok = {(x['family'], r['task'], x['arm']): r['hidden_ok'] for x in res for r in x['rows'] if r['level'] in (1, 2, 3)}
    def paired(a, b):
        keys = sorted({(f, t) for f, t, arm in ok if arm == a})
        dd = [int(ok[(f, t, a)]) - int(ok[(f, t, b)]) for f, t in keys]
        return {'diff': sum(dd), 'wins': dd.count(1), 'losses': dd.count(-1)}
    pr = {f'{a} - {b} (L1-L3)': paired(a, b) for a, b in (('BESTD2+fix', 'BESTD'), ('BESTD2', 'BESTD'), ('BESTD2+fix', 'BESTD2'), ('BESTD2+fix', 'BESTD2nd+fix'))}
    Path(out).write_text(json.dumps({'summary': summ, 'paired': pr, 'streams': res}, indent=1))
    print(json.dumps({'summary': summ, 'paired': pr}, indent=1))
