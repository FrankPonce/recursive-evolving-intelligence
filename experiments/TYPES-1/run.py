"""TYPES-1, half 2 of CHECK-PLAN.md: tasks of the new kinds, one arm per call. Files in the format of MATERIAL-REQUEST.md.

    python -I run.py OUT --tasks FILE.json --arm off|on [--secs 10] [--workers N] [--decimals] [--backend native3|python]
    python -I run.py --validate FILE.json         format and counts only, no solve

A fresh single-shot Rei per task, learning off, work budget. The arm off gets tuples as lists. Rows (OUT/rows-w*.jsonl) hold ids and
outcomes, never programs or values. Printed: counts only. Also per task what a trivial program scores: the same constant for every
input, the input itself, or one argument as it is.
"""
import argparse
import collections
import hashlib
import json
import os
import sys
import time
from multiprocessing import get_context
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def value(v, tuples=True):
    """a value of the file as Python's; `tuples` False: tuples stay lists"""
    if isinstance(v, dict):
        if set(v) != {'tuple'}: raise ValueError('only {"tuple": [...]} is allowed as an object')
        e = [value(x, tuples) for x in v['tuple']]; return tuple(e) if tuples else e
    if isinstance(v, list): return [value(x, tuples) for x in v]
    if v is None: raise ValueError('null')
    return v


def load(path):
    tasks = json.loads(Path(path).read_text(encoding='utf-8'))
    if len({t['id'] for t in tasks}) != len(tasks): raise ValueError('an id occurs twice')
    for t in tasks:
        if type(t.get('arity')) is not int or t['arity'] < 1 or not t.get('group'): raise ValueError(f'{t["id"]}: arity or group')
        for c in t['visible'] + t['hidden']:
            value(c['input']); value(c['output'])
            if t['arity'] > 1 and not (isinstance(c['input'], list) and len(c['input']) == t['arity']): raise ValueError(f'{t["id"]}: arguments')
        if not t['visible'] or not t['hidden']: raise ValueError(f'{t["id"]}: no cases')
    return tasks


def cases(cs, tuples=True): return [{'input': value(c['input'], tuples), 'output': value(c['output'], tuples)} for c in cs]


def equal(a, b, same=None):
    """the answer check on the caller's values: same containers, equal elements (Python's ==, so True equals 1); decimals by the door's rule"""
    if isinstance(b, (list, tuple)): return type(a) is type(b) and len(a) == len(b) and all(equal(x, y, same) for x, y in zip(a, b))
    if isinstance(a, (list, tuple)): return False
    if same is not None and type(b) is float: return same(a, b)
    return a == b


def trivial(task, same=None):
    """does one of the trivial programs fit every visible case and every hidden case?"""
    vis, hid = cases(task['visible']), cases(task['hidden']); first = vis[0]['output']
    fs = [lambda x: first, lambda x: x]
    if task['arity'] > 1: fs += [lambda x, i=i: x[i] for i in range(task['arity'])]
    return any(all(equal(f(c['input']), c['output'], same) for c in vis + hid) for f in fs)


def one(task, arm, secs):
    from rei import types1, work as W
    from rei.solver import Rei, language
    on = arm == 'on'; vis, hid = cases(task['visible'], on), cases(task['hidden'], on)
    from rei import decimals
    same = decimals.close; row = {'id': task['id'], 'group': task['group'], 'arm': arm, 'secs': secs, 'trivial': trivial(task, same)}
    t0 = time.perf_counter(); meter = W.Meter(); found = right = False
    try:
        rei = Rei(mode='single-shot'); rei._load_memory()
        q = {'cases': vis}
        if task['arity'] > 1 and on: q['arity'] = task['arity']
        with language():
            with W.work_mode(meter), rei.exam(): r = rei.solve(q, secs)
            found = r.get('program') is not None
            row.update(via=r.get('via'), door='door' in r)
            if found:
                right = bool(r['ok'](hid))
                if 'door' in r:                                    # the answers in the caller's own kinds decide
                    try: own = all(types1.right(rei, r, c) if r['door'].dec else equal(types1.answer(rei, r, c['input']), c['output']) for c in hid)
                    except Exception:  # noqa: BLE001  (undefined on an unseen input)
                        own = False
                    row['judges_differ'] = own != right; right = own and right
    except Exception as e:  # noqa: BLE001  (a value this arm cannot read: not answered)
        row['error'] = type(e).__name__
    row.update(found=found, right=right, wrong=found and not right, units=meter.units(), wall_s=round(time.perf_counter() - t0, 2))
    return row


def worker(k, jobs, cfg):
    os.environ['REI_PORTFOLIO'] = '0'
    from rei import engine, backend, solver, types1  # noqa: F401
    backend.apply(cfg['backend']); types1.SWITCH[0] = False; solver.warm_process(1.0)
    types1.SWITCH[0] = cfg['arm'] == 'on'
    if cfg['decimals']: types1.DECIMALS[0] = cfg['arm'] == 'on'
    else: types1.DECIMALS[0] = False
    with open(Path(cfg['out']) / f'rows-w{k}.jsonl', 'w', encoding='utf-8', newline='\n') as f:
        for t in jobs: f.write(json.dumps(one(t, cfg['arm'], cfg['secs'])) + '\n'); f.flush()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out', nargs='?'); ap.add_argument('--tasks'); ap.add_argument('--arm', choices=('off', 'on'))
    ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=1); ap.add_argument('--decimals', action='store_true')
    ap.add_argument('--backend', default='native3', choices=('native3', 'python')); ap.add_argument('--limit', type=int); ap.add_argument('--validate')
    a = ap.parse_args(); path = a.validate or a.tasks
    if not path: ap.error('a task file is needed')
    tasks = load(path); sha = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    groups = dict(sorted(collections.Counter(t['group'] for t in tasks).items()))
    if a.validate: print(json.dumps({'valid': True, 'tasks': len(tasks), 'groups': groups, 'sha256': sha})); return 0
    if not a.out or not a.arm: ap.error('OUT and --arm are needed')
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if list(out.glob('rows-w*')): ap.error('OUT already holds rows')
    if a.limit: tasks = tasks[::max(1, len(tasks) // a.limit)][:a.limit]
    cfg = {'out': str(out), 'arm': a.arm, 'secs': a.secs, 'backend': a.backend, 'decimals': a.decimals, 'tasks_sha256': sha, 'n': len(tasks)}
    (out / 'config.json').write_text(json.dumps(cfg, indent=1), encoding='utf-8')
    n = max(1, min(a.workers, len(tasks)))
    if n == 1: worker(0, tasks, cfg); dead = 0
    else:
        ctx = get_context('spawn'); ps = [ctx.Process(target=worker, args=(k, tasks[k::n], cfg)) for k in range(n)]
        for p in ps: p.start()
        for p in ps: p.join()
        dead = sum(p.exitcode != 0 for p in ps)
    rows = [json.loads(l) for p in sorted(out.glob('rows-w*.jsonl')) for l in open(p, encoding='utf-8')]
    print(f"arm {a.arm}: {len(rows)} of {len(tasks)} rows, dead workers {dead}, right {sum(r['right'] for r in rows)}, wrong {sum(r['wrong'] for r in rows)}, "
          f"not readable {sum('error' in r for r in rows)}, judges differ {sum(bool(r.get('judges_differ')) for r in rows)}")
    return 0 if not dead and len(rows) == len(tasks) else 1


if __name__ == '__main__': sys.exit(main())
