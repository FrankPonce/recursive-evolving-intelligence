"""Regression checks for analyst.py (Astra's review of 0d0f27d, items 3 and 6). Uses only FAKE families and synthetic
tasks on a captured development state: no reference material.

    py -3.12 -I analyst_check.py CAPTURE.pkl.gz

0. Family loader: both family-file formats, ids repeated across sessions, uses, error frames.
1. Operator identity and isolation: two families whose concepts share the label c1 but differ in definition are run
   in ONE warmed worker in the order A, B, A, and each also in its own fresh process. Every outcome (fit, hidden
   verdict, charged units, acceptance, program hash) must be identical across the two modes and between A's two runs;
   the injected operator identities must differ between the families.
2. Hidden evaluation at the budget boundary: with the allowance set to the solve's own charged work, judging the hidden
   cases (inside the operator scope) must not change acceptance or charged units relative to not judging.
"""
import gzip
import json
import multiprocessing as mp
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

FAM = {'A': {'c1': 'def c1(xs):\n    return [(v * 7 + 3) % 11 for v in xs][::-1]'},
       'B': {'c1': 'def c1(xs):\n    return [(v * 5 + 1) % 13 for v in xs]'}}
XS = [[3, 1, 4, 1, 5], [9, 2, 6], [5, 3, 5, 8, 9, 7], [2, 7, 1, 8]]
HX = [[6, 2, 8, 3], [1, 1, 2, 3, 5, 8]]


def env_of(f):
    env = {}
    for s in FAM[f].values():
        exec(s, env)  # noqa: S102  (fake test family)
    return env


def capture_for(cap, f):
    g = env_of(f)['c1']
    task = {'id': f'SYNTHETIC-{f}', 'level': 3, 'cases': [{'input': x, 'output': g(x)} for x in XS],
            'hidden': [{'input': x, 'output': g(x)} for x in HX]}
    return dict(cap, task=pickle.dumps(task))


def run_one(args):
    cap_file, f, scale, judge = args
    import run as D
    if not getattr(run_one, '_ready', False):
        D._init('native2'); run_one._ready = True
    import analyst as A
    cap = capture_for(pickle.load(gzip.open(cap_file)), f)
    fit, ok, units, acc, contam, prog, unch, allow = A.knowledge_branch(cap, env_of(f), f, FAM[f], ['c1'], scale, judge=judge)
    return {'family': f, 'fit': fit, 'hidden_ok': ok, 'units': units, 'accepted': acc, 'contaminated': contam, 'program': prog,
            'hidden_uncharged': unch, 'allowance_units': allow}


def seq_worker(args):
    return [run_one(a) for a in args]


def loader_checks():
    """Family-file formats (custodian 'sessions' format and ORACLE-1 'tasks' format), session-letter disambiguation of
    ids repeated across sessions, 'uses' handling, and repository-relative error frames. Fake data only."""
    import tempfile
    import analyst as A
    d = Path(tempfile.mkdtemp())
    real = {'family': 'FX', 'concepts': {'c1': FAM['A']['c1'], 'c2': FAM['B']['c1'].replace('c1', 'c2')},
            'sessions': {'A': [{'id': 'FX-L1-01', 'level': 1, 'uses': ['c1'], 'code': 'def f(xs):\n    return c1(xs)'}],
                         'B': [{'id': 'FX-L1-01', 'level': 1, 'uses': ['c2'], 'code': 'def f(xs):\n    return c2(xs)'},
                               {'id': 'FX-B-L2-02', 'level': 2, 'uses': ['c1', 'c2'], 'code': 'def f(xs):\n    return c2(c1(xs))'}]}}
    old = {'concepts': {'c1': FAM['A']['c1']}, 'tasks': [{'id': 'FY-L1-01', 'code': 'def f(xs):\n    return c1(xs)'}]}
    (d / 'FX.json').write_text(json.dumps(real)); (d / 'FY.json').write_text(json.dumps(old))
    srcs, by = A.load_family(d, 'FX')
    tA, la = A.find_task(by, 'FX-L1-01', 'FXA')
    tB, lb = A.find_task(by, 'FX-L1-01', 'FXB')
    t2, l2 = A.find_task(by, 'FX-B-L2-02', 'FXB')
    srcs_o, by_o = A.load_family(d, 'FY')
    to, lo = A.find_task(by_o, 'FY-L1-01', 'FYA')
    try:
        {}['missing']
    except KeyError:
        err = A.safe_error()
    return {'custodian format: concepts loaded': sorted(srcs) == ['c1', 'c2'],
            'repeated id resolved by session letter (A)': la == 'A' and tA['uses'] == ['c1'],
            'repeated id resolved by session letter (B)': lb == 'B' and tB['uses'] == ['c2'],
            'unique id found': l2 == 'B' and t2['uses'] == ['c1', 'c2'],
            'uses agrees with code-derived concepts': set(t2['uses']) == set(A.used_concepts(t2['code'], sorted(srcs))),
            'ORACLE-1 format still loads': to is not None and lo == '',
            'error frames repository-relative and non-empty': bool(err['frames']) and all(f.split('/')[0] in ('rei', 'experiments', 'engine') for f in err['frames'])}


def main():
    cap_file = sys.argv[1]
    import analyst as A
    check0 = loader_checks()
    ids = {f: A.op_id(f, 'c1', FAM[f]['c1']) for f in FAM}
    ctx = mp.get_context('spawn')
    with ctx.Pool(1) as p:
        same = p.apply(seq_worker, ([(cap_file, 'A', 1, True), (cap_file, 'B', 1, True), (cap_file, 'A', 1, True)],))
    iso = []
    for f in ('A', 'B'):
        with ctx.Pool(1) as p:
            iso.append(p.apply(run_one, ((cap_file, f, 1, True),)))
    key = lambda r: (r['fit'], r['hidden_ok'], r['units'], r['accepted'], r['program'])  # noqa: E731
    check1 = {'distinct operator identities': ids['A'] != ids['B'],
              'A first == A repeated (same worker)': key(same[0]) == key(same[2]),
              'same worker == isolated (A)': key(same[0]) == key(iso[0]),
              'same worker == isolated (B)': key(same[1]) == key(iso[1]),
              'both families solved with their own concept': same[0]['hidden_ok'] and same[1]['hidden_ok'],
              'no contamination': not any(r['contaminated'] for r in same + iso)}
    # 2. budget boundary: allowance = the solve's own charged units
    cap = pickle.load(gzip.open(cap_file))
    from rei.work import SCALE
    base = same[0]['units']
    scale = base / (cap['seconds'] * SCALE)
    with ctx.Pool(1) as p:
        off, on = p.apply(seq_worker, ([(cap_file, 'A', scale, False), (cap_file, 'A', scale, True)],))
    check2 = {'boundary: identical acceptance with and without hidden judging': off['accepted'] == on['accepted'],
              'boundary: identical charged units with and without hidden judging': off['units'] == on['units'],
              'boundary: identical program': off['program'] == on['program'],
              'boundary: hidden evaluation reported uncharged': on['hidden_uncharged'] is True or on['program'] is None,
              'boundary allowance units (= base charged units)': base}
    res = {'family loader and error frames': check0, 'operator isolation': check1, 'hidden judging at the budget boundary': check2,
           'runs': {'same worker': same, 'isolated': iso, 'boundary off/on': [off, on]}}
    print(json.dumps(res, indent=1, default=str))
    ok = all(v for k, v in {**check0, **check1, **check2}.items() if isinstance(v, bool))
    print('ANALYST CHECK:', 'PASSED' if ok else 'FAILED')


if __name__ == '__main__':
    main()
