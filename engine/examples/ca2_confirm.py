"""CA2 confirmation runner (PREREG_CA2.md). Reads a SEALED program family; prints aggregates only (never programs).

  python examples/ca2_confirm.py research/sealed/ca2-sealed-v1.json OUT.json [--workers 12] [--seconds 10]
"""
import hashlib
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import execute, dump  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import A3  # noqa: E402
import libenum  # noqa: E402
from seed_eval import ERR  # noqa: E402
from ca2_diag import compress, fits  # noqa: E402

CATS = ['shared', 'novel', 'partial', 'misleading', 'unrelated']


def make(tid, prog, rng):
    """8 visible + 8 hidden distinct inputs; None if the program fails anywhere or is constant on the visible cases."""
    xs, seen = [], set()
    while len(xs) < 16:
        x = [rng.randrange(100) for _ in range(rng.randint(3, 9))]
        if dump(x) not in seen: seen.add(dump(x)); xs.append(x)
    try: ys = [execute(prog, x, {}) for x in xs]
    except ERR: return None
    if len({dump(y) for y in ys[:8]}) < 2: return None
    return {'id': tid, 'cases': [{'input': x, 'output': y} for x, y in zip(xs[:8], ys[:8])],
            'hidden': [{'input': x, 'output': y} for x, y in zip(xs[8:], ys[8:])]}


def solve(task, macros, seconds):
    xs = [c['input'] for c in task['cases']]
    e = libenum.Enumerator({'t': {'train': xs, 'probe': xs}}, macros); e.run(0.0); e.run(seconds)
    for t in e.trials:
        if fits(t['program'], task['cases']): return t['program']
    return None


def train_job(a):
    task, seconds = a
    with installed(A3): return solve(task, [], seconds)


def eval_job(a):
    arm, task, lib, seconds = a; t0 = time.perf_counter()
    with installed(A3):
        macros = [('list', b) for b in lib]
        if arm == 'empty': p = solve(task, [], seconds)
        elif arm == 'learned': p = solve(task, macros, seconds)
        else:
            p = solve(task, [], 0.65 * seconds)
            if p is None: p = solve(task, macros, max(0.0, seconds - (time.perf_counter() - t0)))
        ok = p is not None and fits(p, task['hidden'])
    return {'arm': arm, 'task': task['id'], 'hidden_ok': ok, 'seconds': round(time.perf_counter() - t0, 3)}


def boot(d, seed=0, n=4000):
    rng = random.Random(seed); m = len(d)
    bs = sorted(sum(d[rng.randrange(m)] for _ in range(m)) for _ in range(n)); return bs[int(0.025 * n)], bs[int(0.975 * n) - 1]


def main(argv):
    fam_path, out = Path(argv[0]), Path(argv[1]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    W = int(opt('--workers', 12)); seconds = float(opt('--seconds', 10))
    # Procedural safeguards (Astra's audit): refuse a second run and refuse a family whose hash differs from the one
    # committed in research/sealed_hashes.json before evaluation.
    if out.exists(): raise SystemExit(f'{out} exists: the confirmation is one-shot')
    raw = fam_path.read_bytes(); sha = hashlib.sha256(raw).hexdigest()
    expected = json.loads((ROOT / 'research' / 'sealed_hashes.json').read_text(encoding='utf-8')).get(fam_path.stem, {}).get('sha256')
    if '--allow-unregistered' not in argv and sha != expected: raise SystemExit(f'family hash {sha[:16]} != committed {str(expected)[:16]}')
    fam = json.loads(raw); rng = random.Random(20261201)
    with installed(A3):
        train = [t for t in (make(f'tr{i}', p, rng) for i, p in enumerate(fam['train'])) if t]
        ev = {c: [t for t in (make(f'{c}{i}', p, rng) for i, p in enumerate(fam['eval'][c])) if t] for c in CATS}
    validity = {'train': [len(train), len(fam['train'])], **{c: [len(ev[c]), len(fam['eval'][c])] for c in CATS}}
    print('validity (usable/authored):', validity, flush=True)
    t0 = time.perf_counter()
    with Pool(W) as p: sols = [s for s in p.map(train_job, [(t, seconds) for t in train], chunksize=1) if s is not None]
    lib = compress(sols, 8); acq = time.perf_counter() - t0
    print(f'training: {len(sols)}/{len(train)} solved, library {len(lib)} macros, acquisition {acq:.0f} s', flush=True)
    tasks = [t for c in CATS for t in ev[c]]
    jobs = [(a, t, lib, seconds) for a in ('empty', 'learned', 'learned-portfolio') for t in tasks]; random.Random(5).shuffle(jobs)
    with Pool(W) as p: rows = p.map(eval_job, jobs, chunksize=1)
    M = {a: {r['task']: int(r['hidden_ok']) for r in rows if r['arm'] == a} for a in ('empty', 'learned', 'learned-portfolio')}
    res = {'prereg': 'PREREG_CA2.md', 'family_sha256': hashlib.sha256(raw).hexdigest(), 'validity': validity, 'train_solved': len(sols),
           'library_size': len(lib), 'acquisition_seconds': round(acq, 1), 'seconds': seconds, 'workers': W, 'by_category': {}}
    for c in CATS:
        ids = [t['id'] for t in ev[c]]
        res['by_category'][c] = {a: sum(M[a][i] for i in ids) for a in M} | {'n': len(ids)}
    prim = [t['id'] for c in ('shared', 'novel') for t in ev[c]]
    for a in ('learned', 'learned-portfolio'):
        d = [M[a][i] - M['empty'][i] for i in prim]; lo, hi = boot(d)
        res[f'primary_{a}'] = {'n': len(prim), 'diff': sum(d), 'pp': round(100 * sum(d) / len(prim), 1), 'ci95': [lo, hi],
                               'wins': sum(x > 0 for x in d), 'losses': sum(x < 0 for x in d)}
    pr = res['primary_learned']
    res['success'] = pr['pp'] >= 5 and pr['ci95'][0] > 0
    sec = {a: sum(r['seconds'] for r in rows if r['arm'] == a) for a in M}
    res['amortised'] = {'eval_seconds': sec, 'acquisition_per_eval_task': round(acq / max(1, len(tasks)), 2)}
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in res.items()}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
