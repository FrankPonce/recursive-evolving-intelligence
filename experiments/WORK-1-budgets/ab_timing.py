"""Timing and equality: Python reference vs full native mode (native enumerator + native execution + concept memo) under
identical work budgets, on a tuned-on stream. One configuration per process (pin it with taskset):

    python -I ab_timing.py OUT.json --backend python|native --budget 0.5 --data DIR [--sessions S0A:S0,S0B:S0]

Prints/writes rows, the learned library hash, budget counters, wall and CPU time (setup excluded: timed from the first
session's start)."""
import hashlib, json, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'experiments' / 'CARRY-1-carryover')]
from rei import engine  # noqa: F401
import rei.native_exec  # noqa: F401  (clean-state capture before any language())
import rei.work as W
from rei import solver
from rei.solver import warm_process
import run as R

a = sys.argv[1:]; out = Path(a[0]); opt = lambda n, d: a[a.index(n) + 1] if n in a else d
backend, budget, data = opt('--backend', 'python'), float(opt('--budget', '0.5')), opt('--data', 'data')
sessions = [dict(zip(('name', 'identity'), s.split(':'))) for s in opt('--sessions', 'S0A:S0,S0B:S0').split(',')]
for s in sessions: s['path'] = f"{data}/{s['name']}-io.json"
if backend == 'native':
    from rei.native_enum import NativeEnumerator
    solver.BIDIR_ENUMERATOR = NativeEnumerator; W.NATIVE_EXEC = True; W.MEMO_CONCEPTS = True
else:
    W.NATIVE_EXEC = False; W.MEMO_CONCEPTS = False
warm_process(0.5)
rei = R.new_rei(); m = W.Meter(); rows = []
solve_t = [0.0]; _real_solve = rei.solve


def _timed_solve(task, secs):
    t = time.perf_counter()
    try: return _real_solve(task, secs)
    finally: solve_t[0] += time.perf_counter() - t
rei.solve = _timed_solve
t0 = time.perf_counter(); c0 = time.process_time()
with W.work_mode(m):
    for si, s in enumerate(sessions):
        r, _ = R.run_session(rei, s, si, sessions, {'secs': budget, 'smoke': False}, {'arm': 'E', 'rep': 0})
        rows += [[x['session'], x['phase'], x['task'], x['via'], x['fit'], x['hidden_ok']] for x in r]
wall, cpu = time.perf_counter() - t0, time.process_time() - c0
lib = hashlib.sha256(json.dumps(sorted(map(json.dumps, rei.library))).encode()).hexdigest()[:12]
skip = ('visits_actual', 'exec_native', 'exec_python', 'memo_hits', 'memo_saved_executions')
res = {'backend': backend, 'budget': budget, 'rows': rows, 'library': lib, 'counters': {k: v for k, v in m.c.items() if v and k not in skip},
       'recorded': {k: m.c[k] for k in skip}, 'wall': wall, 'cpu': cpu, 'solve_wall': solve_t[0]}
out.write_text(json.dumps(res)); print(backend, budget, 'wall', round(wall, 1), 'solved', sum(r[5] for r in rows))
