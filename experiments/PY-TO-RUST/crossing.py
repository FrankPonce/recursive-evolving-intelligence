"""What a native execution pays at the border:      python crossing.py PROFILE_DIR OUT.json [MAX]

PROFILE_DIR/p*.json hold samples of Kernel.execute_one(program, input) calls from real solves (hook/sitecustomize.py). Each is timed again
beside variants that share all but one part, minimum of 15 rounds:
  call     identity on a number:       the empty call, with its result tuple
  parse    program on None (raises before evaluation) - identity on None:   reading the program out of Python lists
  values   identity on the input and on the result, half of each round trip:   turning values into Rust ones and back
  error    identity on None - identity on a number:   making the exception object, for calls that end in an error
The rest is evaluation. Calls that do not repeat their outcome here (operators of a context that is gone) are left out."""
import glob
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))


def best(f, *a, n=15):
    pc = time.perf_counter; b = 1e9
    for _ in range(n):
        t = pc(); f(*a); d = pc() - t
        if d < b: b = d
    return b


def main():
    from rei import backend, bench, const1, solver
    from exnihilo import folds, numeric
    from rei import native_exec as nx
    backend.apply('native3')
    calls = [r for f in sorted(glob.glob(sys.argv[1] + '/p*.json')) for r in json.load(open(f, encoding='utf-8'))['rec']]
    top = int(sys.argv[3]) if len(sys.argv) > 3 else 6000
    calls = calls[::max(1, len(calls) // top)]
    lits = {n for p, _, _ in calls for n in const1.literals_in(json.loads(p))}       # the literals each solve had in its tables
    with solver.language(), solver.ab_ctx(), numeric.installed(), folds.installed(), const1.literals_installed(lits):
        bench.require_language()
        run = nx.kernel().execute_one; ident = json.loads(json.dumps(solver.IDENT)); tot = dict.fromkeys(('full', 'call', 'parse', 'values', 'error'), 0.0); n = left = errors = 0
        call = best(run, ident, 0, n=2000); none = best(run, ident, None, n=2000)
        for p, x, was in calls:
            p, x = json.loads(p), json.loads(x)
            s, v, _ = run(p, x)
            if s != was: left += 1; continue
            full = best(run, p, x); parse = max(0.0, best(run, p, None) - none)
            vals = (max(0.0, best(run, ident, x) - call) + (max(0.0, best(run, ident, v) - call) if s == 0 else 0.0)) / 2; err = max(0.0, none - call) if s else 0.0
            n += 1; errors += s != 0; tot['error'] += min(err, max(0.0, full - call - parse)); tot['full'] += full; tot['call'] += call; tot['parse'] += parse; tot['values'] += min(vals, max(0.0, full - call - parse - err))
    f = tot['full'] or 1.0
    o = {'calls': n, 'left_out': left, 'errors': errors, 'us_per_call': 1e6 * f / max(1, n), 'share': {k: tot[k] / f for k in ('call', 'parse', 'values', 'error')}}
    o['share']['evaluation'] = 1 - sum(o['share'].values())
    Path(sys.argv[2]).write_text(json.dumps(o, indent=1), encoding='utf-8'); print(json.dumps(o))


if __name__ == '__main__': main()
