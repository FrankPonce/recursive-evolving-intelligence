"""Same process, fresh Rei each solve, recording OFF: do charged units differ between the first and second solve of the
same task? Prints units, every charged counter that differs, and recorded-only counters that differ."""
import json, sys
sys.path.insert(0, sys.argv[1])
backend = sys.argv[2] if len(sys.argv) > 2 else 'python'
from rei import backend as B
B.apply(backend)
from rei import solver, work as W
fs = {'maxmin': (lambda x: max(x) - min(x), 0.5), 'sumsq': (lambda x: sum(v * v for v in x), 0.3),
      'rev': (lambda x: x[::-1], 0.3), 'sortrev': (lambda x: sorted(x)[::-1], 0.5)}
xs = [[3, 1, 2], [5, -2, 7, 7], [0, 4], [9, 9, 4, 1, 6], [2, 8, 1]]
out = {}
REIS = [solver.Rei(mode='single-shot') for _ in range(3 * len(fs))]   # built before language() (known trap)
with solver.language():
    for name, (f, secs) in fs.items():
        task = {'cases': [{'input': x, 'output': f(x)} for x in xs]}
        res = []
        for k in range(3):
            rei = REIS.pop(0)
            m = W.Meter()
            with W.work_mode(m):
                r = rei.solve(task, secs)
            res.append({'units': m.units(), 'c': dict(m.c), 'program': json.dumps(r.get('program'))})
        diff_ch = sorted({k for a in res[1:] for k in W.COUNTERS if a['c'][k] != res[0]['c'][k]})
        diff_rec = sorted({k for a in res[1:] for k in a['c'] if k not in W.COUNTERS and a['c'][k] != res[0]['c'].get(k)})
        out[name] = {'units': [a['units'] for a in res], 'charged_counters_differing': {k: [a['c'][k] for a in res] for k in diff_ch},
                     'recorded_only_differing': {k: [a['c'][k] for a in res] for k in diff_rec},
                     'same_program': len({a['program'] for a in res}) == 1}
print('RESULT ' + json.dumps({'backend': backend, 'tasks': out}, indent=1))
