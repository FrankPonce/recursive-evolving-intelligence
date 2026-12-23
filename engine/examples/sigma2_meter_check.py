"""How does Σ2 fuel relate to process CPU time on sampled workloads? (docs/INVENTION_ENGINE.md 72.6; Astra's audit A)
Reports CPU microseconds per fuel unit for programs dominated by node evaluation, primitive work (sum, member, eq, sort),
allocation, nested closures and while loops. Sampled workloads only: this is not a universal bound on CPU per fuel unit (72.7, Astra).
  python examples/sigma2_meter_check.py
"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exnihilo import sigma2 as S  # noqa: E402

V = lambda i: ['var', i]; P = lambda n, *a: ['prim', n] + list(a)
X = list(range(-500, 500))
SQ = S.procedure(1, ['prim', 'mul', V(0), V(0)], 'taught', 'square (meter check)')
CASES = {
    'node-heavy map (x*x+1)': ['map', ['lam', 1, P('add', P('mul', V(0), V(0)), ['lit', 1])], V(0)],
    'sum over list': P('sum', V(0)),
    'member scan (absent)': ['map', ['lam', 1, P('member', ['lit', 99999], V(1))], ['range', ['lit', 50]]],
    'eq on whole lists': ['map', ['lam', 1, P('eq', V(1), V(1))], ['range', ['lit', 50]]],
    'sort': ['map', ['lam', 1, P('len', P('sort', V(1)))], ['range', ['lit', 30]]],
    'fold with list state (copying snoc)': P('len', ['fold', ['lam', 2, P('snoc', V(0), V(1))], ['lit', []], V(0)]),
    'nested closures (pairs i<j)': ['fold', ['lam', 2, ['fold', ['lam', 2, P('add', V(0), ['lit', 1])], V(0), ['range', V(1)]]], ['lit', 0], ['range', ['lit', 60]]],
    'while loop': ['while', ['lam', 1, P('lt', V(0), ['lit', 9000])], ['lam', 1, P('add', V(0), ['lit', 1])], ['lit', 0], ['lit', 9001]],
    'stored procedure calls': ['map', ['lam', 1, ['call', SQ, V(0)]], V(0)],
    'tuple state fold': P('nth', ['fold', ['lam', 2, ['tuple', P('add', P('nth', V(0), ['lit', 0]), V(1)), P('max2', P('nth', V(0), ['lit', 1]), V(1))]],
                                  ['tuple', ['lit', 0], ['lit', -1000]], V(0)], ['lit', 1]),
    'nested lists (pairs of values)': P('len', ['map', ['lam', 1, ['list', V(0), P('neg', V(0))]], V(0)]),
}


def main():
    rows = []
    for name, prog in CASES.items():
        best = None
        for _ in range(3):                                   # process CPU time, through run(), repeated to >= 0.3 s CPU
            n, c0 = 0, time.process_time()
            while time.process_time() - c0 < 0.3: S.run(prog, X, meter=S.Meter(S.CEILING)); n += 1
            dt = (time.process_time() - c0) / n; best = dt if best is None else min(best, dt)
        m = S.Meter(S.CEILING); S.run(prog, X, meter=m); rows.append((name, m.used, best, best * 1e6 / max(1, m.used)))
    for name, fuel, dt, r in rows: print(f'{name:38s} fuel {fuel:9d}  process CPU {dt*1e3:8.2f} ms  {r:6.2f} us/unit')
    rs = [r for *_, r in rows]; print(f'ratio spread: max/min = {max(rs) / min(rs):.1f}x')


if __name__ == '__main__':
    main()
