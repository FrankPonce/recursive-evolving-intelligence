"""A/B: Python vs native forward enumerator under identical work budgets. mode 'solves' or 'traj'."""
import sys, json, hashlib
sys.path[:0] = ['D:/Repos/REI', 'D:/Repos/REI/experiments/CARRY-1-carryover']
import run as R
import rei.engine
from rei import solver
from rei.solver import warm_process, language
from rei.work import Meter, work_mode
from exnihilo.cosmos import dump
backend, mode, secs = sys.argv[1], sys.argv[2], float(sys.argv[3])
import rei.work as _rw
from rei import backend as _backend; _backend.apply('python')   # every arm builds on the Python reference (rei/backend.py)
_rw.MEMO_CONCEPTS = 'nomemo' not in sys.argv
if backend in ('native', 'native2'):
    from rei.native_enum import NativeEnumerator; solver.BIDIR_ENUMERATOR = NativeEnumerator
    if backend == 'native2':
        import rei.work; rei.work.NATIVE_EXEC = True
warm_process(0.5)
E = 'D:/automata-eval/ab1/dev9/io'
strip = lambda c: {k: v for k, v in c.items() if v and k not in ('visits_actual', 'exec_native', 'exec_python', 'memo_hits', 'memo_saved_executions')}
if mode == 'solves':
    rei = R.new_rei(); rei._load_memory(); out = []
    from rei import context as CX
    with language():
        CX.set_session(rei, 'S0A', 'S0')
        for t in json.load(open(f'{E}/S0A-io.json'))['tasks'][:24]:
            m = Meter()
            with work_mode(m), rei.exam():
                r = rei.solve({'cases': t['cases']}, secs)
            out.append([t['id'], r['via'], hashlib.sha256(dump(r['program']).encode()).hexdigest()[:10], strip(m.c)])
    print(json.dumps(out))
else:
    stream = [{'name': 'S0A', 'identity': 'S0', 'path': f'{E}/S0A-io.json'}, {'name': 'S0B', 'identity': 'S0', 'path': f'{E}/S0B-io.json'}]
    rei = R.new_rei(); m = Meter(); rows = []
    import time; t0 = time.perf_counter()
    with work_mode(m):
        for si, s in enumerate(stream):
            r, c = R.run_session(rei, s, si, stream, {'secs': secs, 'smoke': False}, {'arm': 'E', 'rep': 0})
            rows += [[x['session'], x['phase'], x['task'], x['via'], x['fit'], x['hidden_ok']] for x in r]
    lib = hashlib.sha256(json.dumps(sorted(map(json.dumps, rei.library))).encode()).hexdigest()[:12]
    print(json.dumps({'rows': rows, 'library': lib, 'counters': strip(m.c), 'wall': time.perf_counter() - t0}))
