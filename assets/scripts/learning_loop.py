"""The README's learning loop: made-up tasks only (not development, held-out or benchmark tasks), lifelong profile,
no taught knowledge, a deterministic work budget of 10 reference seconds per task.
Run from the repository root:  py -3.12 assets/scripts/learning_loop.py

Recorded 2026-12-22 (Python backend, the same output on two runs): A1 and A2 solved by deduction; consolidation stored
d_l9238e22e = h_map(d_mul(x, d_k3(x)), input) and d_lc36598d3; the later task was solved by decompose-v1 as
h_filter(d_gt(x, d_k6(x)), d_l9238e22e(input)); a fresh REI without the library found no answer within the same budget.
Under 5 s of wall time instead, an earlier run solved the later task and a later run did not: wall-clock budgets vary.
One example, for illustration, not a measurement.
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BUDGET = 10.0   # reference seconds of work per task
sys.path[:0] = [str(REPO), str(REPO / 'engine')]


def task(f, inputs):
    return {'cases': [{'input': i, 'output': f(i)} for i in inputs]}


def main():
    from rei import solver
    from rei import work as W
    from rei.solver import Rei, lib_name

    def solve(rei, t):                     # deterministic work budget (reference seconds), not wall time
        with W.work_mode(W.Meter()):
            return rei.solve(t, BUDGET)
    from exnihilo.cosmos import dump
    ins = [[1, 2, 3], [4, 0, 5], [5, 7, 2, 6], [3], []]
    a1 = task(lambda xs: [x * 3 for x in xs], ins)
    a2 = task(lambda xs: [x * 3 for x in xs[1:]], ins[:4])
    later = task(lambda xs: [x for x in [y * 3 for y in xs] if x > 6], ins[:4] + [[9, 1, 8]])
    rei = Rei(taught=False)
    with solver.language():
        for name, t in (('A1 triple each', a1), ('A2 triple each after the first', a2)):
            r = solve(rei, t)
            print(name, ':', r['via'], dump(r['program']) if r['program'] is not None else None)
            if r['program'] is not None:
                rei.learn(t, r['program'], r['via'], name)
        rei.consolidate()
        for e in rei.library:
            print('library entry', lib_name(e), '=', dump(e))
        r = solve(rei, later)
        print('later task (keep tripled values above 6):', r['via'], dump(r['program']) if r['program'] is not None else None)
    fresh = Rei(taught=False)
    with solver.language():
        r = solve(fresh, later)
        print('fresh REI, no library:', r['via'], dump(r['program']) if r['program'] is not None else None)


if __name__ == '__main__':
    main()
