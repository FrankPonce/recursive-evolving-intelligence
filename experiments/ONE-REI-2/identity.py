"""ONE-REI-2 identity check for the prepared switch (claude/one-rei-2-switch, rei/lifelong_one.py): with the switch on, a
plain Rei() driven only through its public API (solve, learn, consolidate) must reproduce the frozen run's ONE rows on one
stream, exactly (the fields of verdict.py's determinism check). Run it on the merge candidate before merging a PASS.

    python3 -I experiments/ONE-REI-2/identity.py ONE_ROWS_DIR --io IO [--stream S0-S3:XYZW] [--orders XYZW,...]
                                                 [--secs 10] [--sessions 8] [--backend native3]
Exit 0 = identical.
"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'EXT-3'))
sys.path.insert(0, str(ROOT / 'experiments' / 'MBX-A0-S0-diagnostics'))
KEYS = ('kind', 'si', 'phase', 'task_id', 'units', 'fit', 'via', 'prog', 'hidden_ok', 'library_new')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('one_rows'); ap.add_argument('--io', required=True); ap.add_argument('--stream', default='S0-S3:XYZW')
    ap.add_argument('--orders', default='XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY')
    ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--sessions', type=int, default=8)
    ap.add_argument('--backend', default='native3'); ap.add_argument('--smoke', action='store_true'); ap.add_argument('--dump')
    a = ap.parse_args(argv)
    import bench_mode as BM
    BM.configure(a.backend)
    import run as D                                        # MBX-A0-S0 diagnostics (CTX-1b streams, CARRY-1 loader)
    R = D.load_runner()
    from rei import solver, defaults
    from rei.solver import Rei, language, lib_name
    import rei.work as W
    from importlib import util
    spec = util.spec_from_file_location('one_rei2_run', HERE / 'run.py'); RUN = util.module_from_spec(spec); spec.loader.exec_module(RUN)
    solver.warm_process(1.0)
    rei = Rei()
    assert defaults.lifelong_one(rei), 'the switch is not on for a plain Rei(): nothing to check'
    sessions = R.make_streams(a.io, R.DEV_SETS, tuple(a.orders.split(',')))[a.stream][:a.sessions]
    rows, seen, prev = [], set(), set()
    with language():
        for si, s in enumerate(sessions):
            d = R.C1.load(s['path'], a.smoke); returning = s['identity'] in seen; seen.add(s['identity'])

            def attempt(t, phase, learn):
                meter = W.Meter()
                try:
                    with W.work_mode(meter):
                        r = rei.solve({'cases': t['cases']}, a.secs)
                except Exception as e:  # noqa: BLE001
                    r = {'program': None, 'via': f'error:{type(e).__name__}'}
                p = r.get('program')
                rows.append({'kind': 'solve', 'si': si, 'phase': phase, 'task_id': t['id'],
                             'units': sum(x.get('units') or 0 for x in meter.solves) + ((rei.__dict__.get('_one_last') or {}).get('recall_units') or 0),
                             'fit': p is not None, 'via': r.get('via'),     # + recall work (ONE-MEM rows count it; 0 without memory)
                             'prog': RUN._ph(p), 'hidden_ok': bool(p is not None and r['ok'](t['hidden']))})
                if learn and p is not None and r['ok'](t['cases']):
                    rei.learn({'cases': t['cases'], 'level': t['level']}, p)

            if returning:
                for t in [x for x in d['tasks'] if x['level'] in (1, 2, 3)]:
                    attempt(t, 'cold', False)
            for lv in (0, 1, 2):
                for t in [x for x in d['tasks'] if x['level'] == lv]:
                    attempt(t, 'learn', True)
                rei._one_level = lv                         # as run.py: consolidate with this level
                rei.consolidate()
            for t in [x for x in d['tasks'] if x['level'] in (3, 'control')]:
                attempt(t, 'eval', False)
            lib = {lib_name(e) for e in rei.library}
            rows.append({'kind': 'session', 'si': si, 'library_new': sorted(lib - prev)}); prev = lib
    ref_path = Path(a.one_rows) / f'ONE__{R.safe(a.stream)}.jsonl'
    with open(ref_path, encoding='utf-8') as fh:
        ref = [json.loads(l) for l in fh if l.strip()]
    pick = lambda rs: [{k: r.get(k) for k in KEYS} for r in rs]
    if a.dump:
        Path(a.dump).write_text('\n'.join(json.dumps(r) for r in rows) + '\n', encoding='utf-8')
    same = pick(rows) == pick(ref)
    diffs = [i for i, (x, y) in enumerate(zip(pick(rows), pick(ref))) if x != y][:5]
    print(json.dumps({'identical': same, 'rows': len(rows), 'reference rows': len(ref), 'first differing rows': diffs,
                      'stream': a.stream, 'checked_at': time.time()}, indent=1))
    return 0 if same else 1


if __name__ == '__main__':
    sys.exit(main())
