"""Observation only (no solver change): why do backward witnesses yield so few solution paths?
Per task: time in each stage; whether backward search ran; its end reason, goals, ops, duration; per-witness deltas
of applied / accepted / rejected / reasoning_calls; whether it found the solution."""
import sys, json, time, copy
sys.path.insert(0, 'D:/Repos/REI'); sys.path.insert(0, 'D:/Repos/REI/experiments/CARRY-1-carryover')
import run as R
from rei.solver import warm_process, Rei
from rei import deduce as Dmod, solver as S
from exnihilo import genesis, reasoning

LOG = {'cur': None}
_bk, _dd, _bd, _rs = genesis.Genesis._backward_in, Dmod.deduce, Rei._bidir, reasoning.solve


def bk(self, task, e, deadline, ops, selector='all'):
    u0 = copy.deepcopy({c: x['utility'] for c, x in self.state['witnesses']['entries'].items()})
    t0 = time.perf_counter(); left = deadline - t0
    p, info = _bk(self, task, e, deadline, ops, selector)
    u1 = {c: x['utility'] for c, x in self.state['witnesses']['entries'].items()}
    delta = {k: sum(u1[c][k] - u0[c][k] for c in u1) for k in ('reasoning_calls', 'applied', 'accepted', 'rejected', 'on_solution_path')}
    LOG['cur']['backward'] = {'ran': True, 'budget_s': round(left, 2), 'used_s': round(time.perf_counter() - t0, 2), 'found': p is not None,
                              'end': info.get('end'), 'goals': info.get('goals'), 'ops': info.get('ops'), 'table': info.get('table'),
                              'witnesses touched': sum(1 for c in u1 if u1[c]['applied'] > u0[c]['applied']), **delta}
    return p, info


def timed(name, f):
    def g(*a, **k):
        t0 = time.perf_counter()
        try: return f(*a, **k)
        finally: LOG['cur']['stage_s'][name] = round(LOG['cur']['stage_s'].get(name, 0) + time.perf_counter() - t0, 2)
    return g


genesis.Genesis._backward_in = bk
Dmod.deduce = timed('deduce', _dd)
Rei._bidir = lambda self, task, macros, seconds: timed('bidir', _bd)(self, task, macros, seconds)
reasoning.solve = timed('reibest', _rs)

if __name__ == '__main__':
    E = 'D:/automata-eval/ab1/dev9/io'; secs = float(sys.argv[1])
    stream = [{'name': 'S0A', 'identity': 'S0', 'path': f'{E}/S0A-io.json'}, {'name': 'S1A', 'identity': 'S1', 'path': f'{E}/S1A-io.json'}]
    warm_process(1.0); rei = R.new_rei(); out = []
    orig_solve = rei.solve
    def solve(t, s):
        LOG['cur'] = {'task': t.get('id'), 'stage_s': {}, 'backward': {'ran': False}}
        r = orig_solve(t, s); LOG['cur']['via'] = r['via']; out.append(LOG['cur']); return r
    rei.solve = solve
    for si, s in enumerate(stream):
        R.run_session(rei, s, si, stream, {'secs': secs, 'smoke': False}, {'arm': 'diag', 'rep': 0})
    json.dump(out, open(f'witdiag-{int(secs)}.json', 'w'), indent=1)
    ran = [x for x in out if x['backward']['ran']]
    print('tasks', len(out), 'solved by stage', {v: sum(1 for x in out if x['via'] == v) for v in sorted({str(x['via']) for x in out})})
    print('backward ran on', len(ran), 'tasks; found', sum(x['backward']['found'] for x in ran))
    print('end reasons', {e: sum(1 for x in ran if x['backward']['end'] == e) for e in {x['backward']['end'] for x in ran}})
    for k in ('budget_s', 'used_s', 'goals', 'ops', 'witnesses touched', 'applied', 'accepted', 'rejected'):
        v = [x['backward'][k] or 0 for x in ran]; print(f'  {k}: mean {sum(v)/max(1,len(v)):.2f}  max {max(v) if v else 0}')
    for st in ('deduce', 'bidir', 'reibest'):
        v = [x['stage_s'].get(st, 0) for x in out]; print(f'stage {st}: mean {sum(v)/len(v):.2f}s')
