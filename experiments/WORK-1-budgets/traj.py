"""Trajectory determinism: a full session (cold start, learning with consolidation, exams) under work mode."""
import sys, json, hashlib
sys.path[:0] = ['D:/Repos/REI', 'D:/Repos/REI/experiments/CARRY-1-carryover']
import run as R
from rei.solver import warm_process
from rei.work import Meter, work_mode
secs, warm = float(sys.argv[1]), sys.argv[2] == 'warm'
if warm: warm_process(0.5)
E = 'D:/automata-eval/ab1/dev9/io'
stream = [{'name': 'S0A', 'identity': 'S0', 'path': f'{E}/S0A-io.json'}, {'name': 'S0B', 'identity': 'S0', 'path': f'{E}/S0B-io.json'}]
rei = R.new_rei(); m = Meter(); rows = []
with work_mode(m):
    for si, s in enumerate(stream):
        r, c = R.run_session(rei, s, si, stream, {'secs': secs, 'smoke': False}, {'arm': 'E', 'rep': 0})
        rows += [[x['session'], x['phase'], x['task'], x['via'], x['fit'], x['hidden_ok']] for x in r]
lib = hashlib.sha256(json.dumps(sorted(map(json.dumps, rei.library))).encode()).hexdigest()[:12]
print(json.dumps({'rows': rows, 'library': lib, 'counters': m.snapshot(), 'fingerprint': R.fingerprint(rei)}))
