"""NATIVE-2 A/B under deterministic work budgets: Python REI-best vs native REI-best (and with the native bidir stage).

    python -I ab.py BACKEND MODE SECS [--data DIR] [--n N]

BACKEND  python   the reference (every stage in Python)
         reibest  REI-best's enumerators native (rei.solver.REIBEST_NATIVE)
         bidir    C1's native configuration: native bidir enumerator + native reference execution (REI-best in Python)
         all      bidir + native execution + native REI-best
         kernel   all + rei.native_exec.EXTENDED_HIGHER (reference executions in REI-best's contexts native)
         native3  kernel + NATIVE-3 ports (solver.NATIVE_FITSCAN)
MODE     solves   one CTX REI (local), session X1; every task solved in its own exam() with a fresh meter
         traj     two sessions X1 -> X2 (returning context) under CARRY-1's run_session, one meter, learning on
Prints one JSON line: rows, library hash, counters, wall time, and the native searches / fallbacks used.
Material: experiments/NATIVE-2-factorial/material (synthetic, from the in-repo curriculum).
"""
import hashlib, json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'experiments' / 'CARRY-1-carryover')]

backend, mode, secs = sys.argv[1], sys.argv[2], float(sys.argv[3])
opt = lambda n, d: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
data = Path(opt('--data', str(HERE / 'material'))); ntask = int(opt('--n', 1000))
from rei import engine  # noqa: F401
import rei.native_exec  # noqa: F401  (clean-state capture first)
from rei import native_factorial as NF, solver, work as W
import run as R
from exnihilo.cosmos import dump
from rei import backend as _backend; _backend.apply('python')   # every arm builds on the Python reference (rei/backend.py)
if backend in ('bidir', 'all', 'kernel', 'native3'):
    from rei.native_enum import NativeEnumerator
    solver.BIDIR_ENUMERATOR = NativeEnumerator; W.NATIVE_EXEC = True
if backend in ('reibest', 'all', 'kernel', 'native3'):
    solver.REIBEST_NATIVE = True
W.MEMO_CONCEPTS = True
if backend in ('kernel', 'native3'):           # + the kernel with REI-best's higher-order operators
    rei.native_exec.EXTENDED_HIGHER = True
if backend == 'native3':                      # + NATIVE-3 ports
    solver.NATIVE_FITSCAN = True; NF.LAZY_LEVELS = True; NF.COMPACT = True; NF.NATIVE_REACH = True; NF.NATIVE_KGSEARCH = True; import rei.deduce as _d; _d.NATIVE = True; import rei.native_backward as _nb; _nb.enable()
solver.warm_process(0.5)
RECORDED_ONLY = ('visits_actual', 'exec_native', 'exec_python', 'memo_hits', 'memo_saved_executions')
h = lambda x: hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:12]
t0 = time.perf_counter()
if mode == 'solves':
    from rei import context as CX
    from rei.solver import language
    rei = R.new_rei(); rei._load_memory(); out = []
    d = json.load(open(data / 'X1-io.json'))
    with language():
        CX.set_session(rei, 'X1', 'X')
        for t in d['tasks'][:ntask]:
            m = W.Meter(); t1 = time.perf_counter()
            with W.work_mode(m), rei.exam():
                r = rei.solve({'cases': t['cases']}, secs)
            out.append([t['id'], r['via'], h(dump(r['program'])), {k: v for k, v in m.c.items() if v}, round(time.perf_counter() - t1, 3),
                        m.solves[-1].get('mem') if m.solves else None])
    res = {'rows': [x[:4] for x in out], 'walls': [x[4] for x in out], 'mem': [x[5] for x in out]}    # mem: recorded only
else:
    stream = [{'name': n, 'identity': 'X', 'path': str(data / f'{n}-io.json')} for n in ('X1', 'X2')]
    rei = R.new_rei(); m = W.Meter(); rows = []
    with W.work_mode(m):
        for si, s in enumerate(stream):
            r, c = R.run_session(rei, s, si, stream, {'secs': secs, 'smoke': False}, {'arm': backend, 'rep': 0})
            rows += [[x['session'], x['phase'], x['task'], x['via'], x['fit'], x['hidden_ok']] for x in r]
    res = {'rows': rows, 'library': h(sorted(map(json.dumps, rei.library))), 'counters': dict(m.c)}
res.update(backend=backend, mode=mode, secs=secs, wall=round(time.perf_counter() - t0, 2), native=dict(NF.NATIVE_SEARCHES),
           fallbacks=dict(NF.FALLBACKS))
print(json.dumps(res))
