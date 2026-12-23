"""H28 seed evaluation harness (research/seed_spec.md).

  python examples/seed_eval.py check SEED.json
  python examples/seed_eval.py run OUT.json --family FAMILY.json|lf:DIR --seeds a.json,b.json,... [--seconds 20] [--workers 6]

Per task: exact OE enumeration on the task's visible inputs with the seed's macros (one-step operators) and element
functions (added to the h_map/h_filter pools), for a fixed wall-clock budget; first program matching all visible cases is
checked on hidden cases. The empty seed is always included. Sealed families: only aggregates are printed.
"""
import copy
import hashlib
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import execute, dump, infer, size, kind  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import libenum  # noqa: E402

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError)
MAX_ENTRIES, MAX_OPS = 32, 8


def ops(p): return sum(1 for q in _nodes(p) if len(q) > 1)


def _nodes(p):
    yield p
    for c in p[1:]:
        if isinstance(c, list): yield from _nodes(c)


def check(seed):
    problems = []
    entries = seed.get('macros', []) + seed.get('element_functions', [])
    if len(entries) > MAX_ENTRIES: problems.append(f'{len(entries)} entries > {MAX_ENTRIES}')
    with installed(A3), higher_installed(HIGHER_OPS):
        for i, m in enumerate(seed.get('macros', [])):
            try:
                if ops(m['body']) > MAX_OPS: problems.append(f'macro {i}: > {MAX_OPS} operators')
                infer(m['body'], m['kind'], {})  # type-checks; runtime domain (numbers vs records) is the designer's choice
            except ERR as e: problems.append(f'macro {i}: {type(e).__name__} {e}')
        for i, f in enumerate(seed.get('element_functions', [])):
            try:
                if ops(f['body']) > MAX_OPS: problems.append(f'element function {i}: > {MAX_OPS} operators')
                if infer(f['body'], f['in'], {}) != f['out']: problems.append(f'element function {i}: output kind')
                execute(f['body'], 7, {})
            except ERR as e: problems.append(f'element function {i}: {type(e).__name__} {e}')
    return problems


def load_family(spec):
    if spec.startswith('lf:'):
        out = []
        for f in sorted(Path(spec[3:]).glob('c*.json')):
            d = json.loads(f.read_text(encoding='utf-8')); ex = [(json.loads(e['input']), json.loads(e['target'])) for e in d['examples']]
            out.append({'id': f.stem, 'cases': [{'input': x, 'output': y} for x, y in ex[:16]], 'hidden': [{'input': x, 'output': y} for x, y in ex[16:]]})
        return out, False
    return json.loads(Path(spec).read_text(encoding='utf-8')), '/sealed/' in spec.replace('\\', '/')


def job(a):
    seed_name, seed, task, seconds = a; t0 = time.perf_counter()
    with installed(A3), higher_installed(HIGHER_OPS):
        xs = []; seen = set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input'])
        k = kind(xs[0])
        macros = [(m['kind'], m['body']) for m in seed.get('macros', []) if m['kind'] == k]
        e = libenum.Enumerator({'t': {'train': xs, 'probe': xs}}, macros)
        e.run(0.0)  # builds the shared element-function pool (substrate cost, not charged)
        pools = copy.deepcopy(e.pools)
        for f in seed.get('element_functions', []):
            pools.setdefault((f['in'], f['out']), []).append((f['body'], max(1, ops(f['body']))))
        e.pools = pools; t1 = time.perf_counter()
        levels = e.run(seconds); solved = None
        for t in e.trials:
            try:
                if all(dump(execute(t['program'], c['input'], {})) == dump(c['output']) for c in task['cases']):
                    hidden = all(dump(execute(t['program'], c['input'], {})) == dump(c['output']) for c in task['hidden'])
                    solved = {'program': t['program'], 'hidden_ok': hidden, 'proposals_to_solve': t['trial']}; break
            except ERR: pass
    return {'seed': seed_name, 'task': task['id'], 'solved': solved is not None, 'hidden_ok': bool(solved and solved['hidden_ok']),
            'program': solved and solved['program'], 'levels': levels, 'seconds': time.perf_counter() - t1}


def main(argv):
    cmd = argv[0]
    if cmd == 'check':
        seed = json.loads(Path(argv[1]).read_text(encoding='utf-8')); pr = check(seed)
        print(json.dumps({'entries': len(seed.get('macros', [])) + len(seed.get('element_functions', [])), 'problems': pr, 'ok': not pr}, indent=1)); return
    out = Path(argv[1]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    family, sealed = load_family(opt('--family', None)); seconds = float(opt('--seconds', 20)); W = int(opt('--workers', 6))
    seeds = {'empty': {}}
    for path in [s for s in opt('--seeds', '').split(',') if s]:
        seeds[Path(path).stem] = json.loads(Path(path).read_text(encoding='utf-8'))
        pr = check(seeds[Path(path).stem])
        if pr: raise SystemExit(f'seed {path} invalid: {pr}')
    jobs = [(n, s, t, seconds) for n, s in seeds.items() for t in family]; random.Random(28).shuffle(jobs)
    with Pool(W) as pool: rows = pool.map(job, jobs, chunksize=1)
    res = {'family_tasks': len(family), 'seconds': seconds, 'workers': W,
           'seed_sha256': {n: hashlib.sha256(json.dumps(s, sort_keys=True).encode()).hexdigest()[:16] for n, s in seeds.items()},
           'per_seed': {n: {'solved': sum(r['solved'] for r in rows if r['seed'] == n), 'hidden_ok': sum(r['hidden_ok'] for r in rows if r['seed'] == n)} for n in seeds}}
    if not sealed: res['rows'] = rows
    else:
        # Anonymous per-task outcomes for paired statistics: task index in file order; no ids, programs or contents.
        res['anonymous_hidden_ok'] = {n: [int(next(r['hidden_ok'] for r in rows if r['seed'] == n and r['task'] == t['id'])) for t in family] for n in seeds}
        res['anonymous_solved'] = {n: [int(next(r['solved'] for r in rows if r['seed'] == n and r['task'] == t['id'])) for t in family] for n in seeds}
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
