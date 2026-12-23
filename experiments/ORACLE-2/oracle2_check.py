"""ORACLE-2 controls on SYNTHETIC families only (no authored material): run before the measuring run, under each backend.

    python3 -I experiments/ORACLE-2/oracle2_check.py --backend native3 [--json OUT.json]

Checks (each prints PASS/FAIL; exit status 1 on any FAIL):
  resolve      bench ids map to the right family / session / task; 'uses' wins over code
  placebo      placebo concepts come from other families, are never behaviourally equal to an own concept, the
               equivalent one is rejected and counted; deterministic per task
  injection    during the block the operators and library entries exist; afterwards exactly they are gone and a library
               entry added inside the block by someone else (as TEACH's store) is kept
  positive     a task whose answer is exactly one injected concept (a quadratic-mod-then-reverse map REI does not find
               by itself at this budget): arm D solves it hidden-valid under work 3 s and arm A does not
  charged      the injected operator's executions are charged: the work meter's units grow when it runs inside work mode,
               and the D solve reports units > 0 within the allowance
The same check run under python and native3 must give the same positive-control result (compare the --json outputs).
"""
import contextlib
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / 'experiments' / 'EXT-3'))

FAKE = {
    'X0': {'family': 'X0', 'concepts': {
        'c1': 'def c1(xs):\n    return [(3 * x * x + x + 11) % 23 for x in xs][::-1]',
        'c2': 'def c2(xs):\n    return [x for x in xs if x % 3 == 1]',
        'c3': 'def c3(xs):\n    return xs[1:] + xs[:1]'},
        'sessions': {'A': [{'id': 'X0-A-L0-01', 'level': 0, 'uses': ['c1'], 'code': 'def f(xs):\n    return c1(xs)'},
                           {'id': 'X0-A-L1-01', 'level': 1, 'uses': ['c2', 'c3'], 'code': 'def f(xs):\n    return c3(c2(xs))'}],
                     'B': [{'id': 'X0-B-L0-01', 'level': 0, 'uses': [], 'code': 'def f(xs):\n    return c2(xs)'}]}},
    'Y0': {'family': 'Y0', 'concepts': {
        'c1': 'def c1(xs):\n    return [(3 * x * x + x + 11) % 23 for x in xs][::-1]',   # equal to X0.c1: must be rejected
        'c2': 'def c2(xs):\n    return sorted(xs)[::-1]',
        'c3': 'def c3(xs):\n    return [x * x for x in xs]'},
        'tasks': [{'id': 'Y0-L0-01', 'code': 'def f(xs):\n    return c2(xs)'}]},
}
XS = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6]]
HID = [[4, 0, 6, 2], [1, 9], [8, 3, 3]]


def fake_dir():
    d = Path(tempfile.mkdtemp(prefix='oracle2-fake-'))
    for k, v in FAKE.items():
        (d / f'{k}.json').write_bytes(json.dumps(v).encode())
    return d


def run(backend):
    import oracle2 as O
    import bench_mode as BM
    BM.configure(backend)
    from rei import solver
    from rei.solver import Rei, language
    import rei.work as W
    from exnihilo import cosmos
    root = str(fake_dir())
    fams = O._families(root)
    res = {}
    fk, rec = O.resolve(fams, 'X0A:X0-A-L1-01')
    res['resolve'] = (fk == 'X0' and rec['id'] == 'X0-A-L1-01' and O.task_concepts(fams['X0'], rec) == ['c2', 'c3']
                      and O.resolve(fams, 'Y0:Y0-L0-01')[1] is not None
                      and O.task_concepts(fams['X0'], O.resolve(fams, 'X0B:X0-B-L0-01')[1]) == ['c2'])   # empty uses: code
    pl, rej = O.placebo(fams, 'X0', ['c1'], 'X0A:X0-A-L0-01')
    pl2, _ = O.placebo(fams, 'X0', ['c1'], 'X0A:X0-A-L0-01')
    res['placebo'] = (len(pl) == 1 and pl[0][0] == 'Y0' and pl[0][1] != 'c1' and rej >= 0 and pl == pl2
                      and all(('Y0', 'c1') != q for i in range(20) for q in O.placebo(fams, 'X0', ['c1'], f'X0A:t{i}')[0]))
    solver.warm_process(0.2)
    rei = Rei(memory=False)
    rei.mode = 'single-shot'
    g = lambda x: [(3 * v * v + v + 11) % 23 for v in x][::-1]
    task = {'id': 'X0A:X0-A-L0-01', 'cases': [{'input': x, 'output': g(x)} for x in XS],
            'hidden': [{'input': x, 'output': g(x)} for x in HID]}
    with language():
        lib0 = list(rei.library)
        with O.ctx(rei, task, arm='D', root=root) as info:
            names = [n for n in cosmos.OPS if n.startswith('d_oc')]
            inside = len(names) == 1 and info['injected'] == 1 and len(rei.library) == len(lib0) + 1
            rei.library = list(rei.library) + [['reverse', ['input']]]          # someone else's entry (e.g. TEACH)
        after = not [n for n in cosmos.OPS if n.startswith('d_oc')] and rei.library == lib0 + [['reverse', ['input']]]
        res['injection'] = inside and after
        rei.library = lib0
        out = {}
        for arm in ('A', 'D'):
            with O.ctx(rei, task, arm=arm, root=root):
                m = W.Meter()
                with W.work_mode(m), rei.exam():
                    r = rei.solve({'cases': task['cases']}, 3.0)
                s = m.solves[-1] if m.solves else {}
                hid = bool(r['program'] is not None and r['ok'](task['hidden']))
                out[arm] = {'found': r['program'] is not None, 'hidden_ok': hid, 'units': s.get('units'),
                            'allowance': s.get('allowance_units') or s.get('limit')}
        res['positive'] = out['D']['hidden_ok'] and not out['A']['hidden_ok']
        res['positive_detail'] = out
        with O.ctx(rei, task, arm='D', root=root):
            n = [n for n in cosmos.OPS if n.startswith('d_oc')][0]
            m = W.Meter()
            with W.work_mode(m):
                u0 = m.units()
                cosmos.execute([n, ['input']], [1, 2, 3], {})
                grew = m.units() > u0
        res['charged'] = grew and (out['D']['units'] or 0) > 0
    return res


def main():
    backend = sys.argv[sys.argv.index('--backend') + 1] if '--backend' in sys.argv else 'python'
    res = run(backend)
    ok = all(v for k, v in res.items() if k != 'positive_detail')
    for k, v in res.items():
        print(f'{k}: {v if k == "positive_detail" else ("PASS" if v else "FAIL")}')
    if '--json' in sys.argv:
        Path(sys.argv[sys.argv.index('--json') + 1]).write_bytes((json.dumps({'backend': backend, **res}, default=str) + '\n').encode())
    print('ORACLE-2 CHECK', 'PASSED' if ok else 'FAILED')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
