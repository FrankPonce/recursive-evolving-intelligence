"""WHY-MISSED part 2 (PLAN.md): the kill test of step replay as a predictor. CUSTODIAN RUN: reads reference concepts.

    python3 -I experiments/WHY-MISSED/predict.py BASE_RUN OUT --io-dir D --io-glob G --families F [--n 100] [--seconds 10]
        [--backend native3] [--workers W] [--limit N]

BASE_RUN: a bench_mode run of the default arm (its failures are the material). Writes OUT/pred-all.jsonl, OUT/pred.jsonl
(ids, counts and flags) and OUT/verdict.json (counts only: the committable file).
"""
import argparse
import contextlib
import hashlib
import json
import random
import sys
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT, HERE, HERE.parent / 'ORACLE-2', HERE.parent / 'EXT-3'):
    sys.path.insert(0, str(p))
ARM = 'NEW+ALL+M2r+W2'
OPEN_MIN, COVER_MAX, LEAD_MIN = 0.80, 0.75, 0.20
_S = {}


def rank(tag, tid):
    return hashlib.sha256(f'{tag}\x1f{tid}'.encode()).hexdigest()


def draw(opened, n):
    """n ids from {id: concepts missing}, proportional to the number missing (largest remainders), in fixed hash order"""
    if len(opened) <= n: return sorted(opened)
    by = {}
    for t, k in opened.items(): by.setdefault(k, []).append(t)
    q = {k: n * len(v) / len(opened) for k, v in by.items()}; take = {k: int(v) for k, v in q.items()}
    for k in sorted(q, key=lambda k: (take[k] - q[k], k))[:n - sum(take.values())]: take[k] += 1
    return sorted(t for k, v in by.items() for t in sorted(v, key=lambda t: rank('why-missed-draw-v1', t))[:take[k]])


def verdict(rows):
    n = len(rows); s = lambda f: sum(f(r) for r in rows)  # noqa: E731
    cl, rn = s(lambda r: r['claim_opens']), s(lambda r: r['random_opens'])
    total, claimed = s(lambda r: r['concepts']), s(lambda r: r['claimed'])
    part = [r for r in rows if 0 < r['claimed'] < r['concepts']]
    ok = {'opens': cl >= OPEN_MIN * n, 'cover': claimed <= COVER_MAX * total, 'lead': cl - rn >= LEAD_MIN * n} if n else {}
    return {'n': n, 'claim_opens': cl, 'random_opens': rn, 'concepts': total, 'claimed': claimed, 'conditions': ok,
            'verdict': 'NO DATA' if not n else 'SURVIVES' if all(ok.values()) else 'DEAD',
            'claim_empty': s(lambda r: r['claimed'] == 0), 'claim_complete': s(lambda r: r['claimed'] == r['concepts']),
            'partial': {'n': len(part), 'claim_opens': sum(r['claim_opens'] for r in part), 'random_opens': sum(r['random_opens'] for r in part)},
            'self_solved': s(lambda r: r['self_solved']), 'self_solved_right': s(lambda r: r['self_solved_right']),
            'self_solved_not_storable': s(lambda r: r['not_storable'])}


def _init(cfg):
    import bench_mode as B
    B.configure(cfg['backend'])
    from rei import solver
    import steps
    solver.warm_process(1.0)
    rei = solver.Rei(); rei.mode = B.ARMS[ARM][1]; rei.ss_extras = B.ARMS[ARM][2] if len(B.ARMS[ARM]) > 2 else ()
    _S.update(rei=rei, fams=steps.families(cfg['families']), seconds=cfg['seconds'])


def _solve(cases, hidden=None):
    """(result, solved: right on hidden when given, else a visible fit)"""
    from rei import work as W
    with _S['rei'].exam(), W.work_mode(W.Meter()):
        r = _S['rei'].solve({'cases': cases}, _S['seconds'])
    return r, r['program'] is not None and bool(r['ok'](cases)) and (hidden is None or bool(r['ok'](hidden)))


@contextlib.contextmanager
def _own(programs):
    rei = _S['rei']; old = rei.library
    from exnihilo.cosmos import dump
    have = {dump(b) for b in old}; rei.library = list(old) + [p for p in programs if dump(p) not in have]
    try: yield
    finally: rei.library = old


def _supplied(fk, labels, programs, task):
    import oracle2 as O
    fam = _S['fams'][fk]
    with _own(programs), O.injected(_S['rei'], [(fk, c, fam['env'], fam['concepts'][c]) for c in labels]):
        return _solve(task['cases'], task['hidden'])[1]


def _all(task):
    """arm ALL: does the task open with every concept its solution calls?"""
    import steps as S
    from rei.solver import language
    import oracle2 as O
    try: st = S.for_task(_S['fams'], task)
    except S.NoSteps as e: return {'id': task['id'], 'opens': False, 'skip': str(e)}
    labels = sorted(S.concepts(st)); fk = O.resolve(_S['fams'], task['id'])[0]
    if not labels: return {'id': task['id'], 'opens': False, 'skip': 'no concept calls'}
    with language(): return {'id': task['id'], 'concepts': len(labels), 'opens': bool(_supplied(fk, labels, [], task))}


def _storable(p):
    """the program as a library entry (STORE-1's exact translation, list -> list, within limits), or None"""
    from rei import translate as T
    from rei.solver import ab_ctx, within_limits, ERR
    from exnihilo.cosmos import IDENT, infer
    q = T.translate(p); q = p if q is None else q
    if q == IDENT or not within_limits(q): return None
    try:
        with ab_ctx(), _S['rei']._named(): return q if infer(q, 'list', {}) == 'list' else None
    except ERR: return None


def _claim(task):
    import steps as S
    import oracle2 as O
    from rei.solver import language
    fams = _S['fams']; fk = O.resolve(fams, task['id'])[0]
    try: con = S.concepts(S.for_task(fams, task))
    except S.NoSteps as e: raise RuntimeError(str(e)) from None
    own, right, bad = {}, 0, 0
    with language():
        for c, pairs in sorted(con.items()):
            r, ok = _solve([{'input': a, 'output': b} for a, b in pairs])
            if not ok: continue
            p = _storable(r['program'])
            if p is None: bad += 1; continue                        # solved, but it cannot become an entry: claimed
            own[c] = p; env = fams[fk]['env']; good = True          # descriptive only: is her piece right elsewhere?
            for x in O.probes('why-missed-probe', 40):
                try: y = env[c](list(x))
                except Exception: continue  # noqa: BLE001
                good = good and bool(r['ok']([{'input': x, 'output': y}]))
            right += good
        claimed = sorted(set(con) - set(own)); rnd = random.Random(rank('why-missed-random-v1', task['id']))
        pick = sorted(rnd.sample(sorted(con), len(claimed)))
        opens = bool(_supplied(fk, claimed, list(own.values()), task))
        other = opens if pick == claimed else bool(_supplied(fk, pick, [p for c, p in own.items() if c not in pick], task))
    return {'id': task['id'], 'concepts': len(con), 'claimed': len(claimed), 'claim_opens': opens, 'random_opens': other,
            'random_same_as_claim': pick == claimed, 'self_solved': len(own), 'self_solved_right': right, 'not_storable': bad}


def _safe(job):
    fn, task = job
    try: return (_all if fn == 'all' else _claim)(task)
    except Exception as e:  # noqa: BLE001  (the type only: a message could carry content)
        return {'id': task['id'], 'error': type(e).__name__}


def main(argv):
    ap = argparse.ArgumentParser(); ap.add_argument('base'); ap.add_argument('out'); ap.add_argument('--io-dir'); ap.add_argument('--io-glob')
    ap.add_argument('--tasks'); ap.add_argument('--families', required=True); ap.add_argument('--n', type=int, default=100)
    ap.add_argument('--seconds', type=float, default=10.0); ap.add_argument('--backend', default='native3'); ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--limit', type=int); a = ap.parse_args(argv)
    import bench_mode as B
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'pred.jsonl').exists(): sys.exit('refused: this folder already holds a run')
    tasks = {t['id']: t for t in B.load_tasks(argparse.Namespace(tasks=a.tasks, io_dir=a.io_dir, io_glob=a.io_glob, sessions=''))}
    rows = [json.loads(l) for f in sorted(Path(a.base).glob('rows-w*.jsonl')) for l in f.read_text(encoding='utf-8').splitlines() if l.strip()]
    failed = sorted(r['id'] for r in rows if r['arm'] == ARM and not (r.get('found') and r.get('hidden_kernel')))[:a.limit]
    cfg = {'backend': a.backend, 'families': a.families, 'seconds': a.seconds}
    with get_context('spawn').Pool(a.workers, initializer=_init, initargs=(cfg,)) as pool:
        def run(fn, ids, name):
            with open(out / name, 'w', encoding='utf-8') as f:
                res = []
                for r in pool.imap_unordered(_safe, [(fn, tasks[i]) for i in ids]): res.append(r); f.write(json.dumps(r) + '\n'); f.flush()
            return sorted(res, key=lambda r: r['id'])
        al = run('all', failed, 'pred-all.jsonl')
        opened = {r['id']: r['concepts'] for r in al if r.get('opens')}
        ids = draw(opened, a.n); res = run('claim', ids, 'pred.jsonl')
    good = [r for r in res if 'error' not in r]
    v = verdict(good)
    v.update(failures=len(failed), eligible=len(opened), drawn=len(ids), errors=len(res) - len(good) + sum('error' in r for r in al),
             skipped=sum('skip' in r for r in al), drawn_by_missing={str(k): sum(opened[i] == k for i in ids) for k in sorted(set(opened.values()))})
    if v['errors'] > 0.02 * max(1, len(failed)): v['verdict'] = 'INVALID (errors)'
    (out / 'verdict.json').write_text(json.dumps(v, indent=1) + '\n', encoding='utf-8'); print(json.dumps(v, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
