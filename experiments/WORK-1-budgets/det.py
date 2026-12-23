"""Determinism check for work mode: solve tasks under a virtual budget; print per-task (id, via, program digest, counters)."""
import sys, json, hashlib
sys.path[:0] = ['D:/Repos/REI', 'D:/Repos/REI/experiments/CARRY-1-carryover']
import run as R
from rei.solver import warm_process, language
from rei.work import Meter, work_mode
from exnihilo.cosmos import dump
path, n, secs, warm = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4] == 'warm'
if warm: warm_process(0.5)
rei = R.new_rei(); rei._load_memory()
tasks = json.load(open(path))['tasks'][:n]
out = []
from rei import context as CX
with language():
    CX.set_session(rei, 'S0A', 'S0') if hasattr(CX, 'set_session') else None
    for t in tasks:
        m = Meter()
        with work_mode(m), rei.exam():
            r = rei.solve({'cases': t['cases']}, secs)
        out.append([t['id'], r['via'], hashlib.sha256(dump(r['program']).encode()).hexdigest()[:10], {k: v for k, v in m.c.items() if v}])
print(json.dumps(out))
