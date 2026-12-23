"""Accounting v7 regression check on intervene captures (custodian run): the exact candidate-level stop removes the
dependence of the stop point on process history.

    python -I v7_capture_verify.py CAPS.pkl [CAPS2.pkl ...] [--ids F6-A-L3-20,F0-A-L2-19,F1-A-L1-08] [--backend native2]

CAPS.pkl: rei.intervene.Capture.items pickled (as intervene_check.py writes them). Captures are selected by task id
(the task's 'id', else the capture's 'index'); without --ids, all. Each selected capture is branched without
intervention:
  A  in a fresh process (setup only);
  B  in a second process that first branches every OTHER selected capture (a different process history);
  C  twice in the same process.
PASS requires A == B == C on program, via, the per-solve record (units, allowance, accepted, exhausted, exhausted_at,
overshoot) and the logical counter deltas, with no contamination. Under v6 these captures differed trunk vs fresh
branch by 2 logical visits at the stop point (a 64-candidate batch boundary). The v6 trunk record stored in the capture
is printed next to the v7 result for information: v7 moves the stop point by design, so it is not expected to match.
Backends (the setup Gate 0 uses): native (BIDIR native + NATIVE_EXEC + MEMO_CONCEPTS), native2 (+ REIBEST_NATIVE +
EXTENDED_HIGHER), native3 (+ NATIVE_FITSCAN + LAZY_LEVELS + COMPACT).
"""
import json, multiprocessing as mp, pickle, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(HERE)]
KEYS = ('program', 'via', 'solve', 'logical_delta', 'activated', 'contaminated')


def setup(backend):
    from gate0 import load_runner
    load_runner()                                    # CTX-1b runner module (classes the pickled REI may reference)
    from rei import engine  # noqa: F401
    import rei.native_exec as nx
    from rei import solver, work as W
    from rei.native_enum import NativeEnumerator
    assert W.ACCOUNTING_VERSION == 'v7', W.ACCOUNTING_VERSION
    solver.BIDIR_ENUMERATOR = NativeEnumerator; W.NATIVE_EXEC = True; W.MEMO_CONCEPTS = True
    if backend in ('native2', 'native3'):
        solver.REIBEST_NATIVE = True; nx.EXTENDED_HIGHER = True
    if backend == 'native3':
        from rei import native_factorial as NF
        solver.NATIVE_FITSCAN = True; NF.LAZY_LEVELS = True; NF.COMPACT = True
    solver.warm_process(1.0)


def _key(c):
    try:
        t = pickle.loads(c['task'])
        if isinstance(t, dict) and t.get('id'): return str(t['id'])
    except Exception:
        pass
    return str(c.get('index'))


def load(paths, ids):
    caps = [c for p in paths for c in pickle.load(open(p, 'rb'))]
    return [c for c in caps if ids is None or _key(c) in ids]


def branch_set(args):
    """In this (spawned) process: branch the `others` first (history), then the targets; returns the targets' results."""
    backend, paths, ids, targets, others = args
    setup(backend)
    from rei import intervene
    caps = {_key(c): c for c in load(paths, ids)}
    for k in others: intervene.branch(caps[k])
    return {k: {x: intervene.branch(caps[k]).get(x) for x in KEYS} for k in targets}


def main():
    a = sys.argv[1:]
    paths = [x for i, x in enumerate(a) if not x.startswith('--') and (i == 0 or not a[i - 1].startswith('--'))]
    ids = set(a[a.index('--ids') + 1].split(',')) if '--ids' in a else None
    backend = a[a.index('--backend') + 1] if '--backend' in a else 'native2'
    caps = load(paths, ids); keys = [_key(c) for c in caps]
    if not caps: raise SystemExit('no captures selected')
    ctx = mp.get_context('spawn')
    with ctx.Pool(1) as p: A = p.apply(branch_set, ((backend, paths, ids, keys, []),))
    B = {}
    for k in keys:
        with ctx.Pool(1) as p: B.update(p.apply(branch_set, ((backend, paths, ids, [k], [o for o in keys if o != k]),)))
    with ctx.Pool(1) as p: C1 = p.apply(branch_set, ((backend, paths, ids, keys, keys),))     # each target branched twice
    rows, ok = [], True
    for c, k in zip(caps, keys):
        same = A[k] == B[k] == C1[k] and not A[k]['contaminated']
        ok &= same
        rows.append({'capture': k, 'identical A=B=C': same, 'v7': A[k]['solve'] | {'program': A[k]['program'], 'via': A[k]['via']},
                     'v6 trunk (information)': c.get('trunk', {}).get('solve'),
                     'differences': {x: [A[k][x], B[k][x], C1[k][x]] for x in KEYS if not (A[k][x] == B[k][x] == C1[k][x])}})
    print(json.dumps(rows, indent=1, default=str))
    print('V7 CAPTURE CHECK:', 'PASSED' if ok else 'FAILED', f'({len(caps)} captures, backend {backend})')


if __name__ == '__main__':
    main()
