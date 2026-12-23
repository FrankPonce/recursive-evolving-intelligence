import sys, json
sys.path[:0] = ['D:/Repos/REI', 'D:/Repos/REI/experiments/CARRY-1-carryover']
import run as R
import rei.engine
from rei.work import Meter, work_mode
import rei.engine
from exnihilo.lineage import full_hash
E = 'D:/automata-eval/ab1/dev9/io'; stream = [{'name': 'S0A', 'identity': 'S0', 'path': f'{E}/S0A-io.json'}]
rei = R.new_rei(); m = Meter()
with work_mode(m):
    R.run_session(rei, stream[0], 0, stream, {'secs': 0.3, 'smoke': True}, {'arm': 'E', 'rep': 0})
st = rei.g.state
out = {}
for k, v in st.items():
    if k == 'witnesses': continue
    if isinstance(v, dict):
        for k2, v2 in v.items(): out[f'{k}.{k2}'] = full_hash(v2)
    else: out[k] = full_hash(v)
print(json.dumps(out))
