"""The README's worked example: one made-up task through REI's single-shot profile (not a development, held-out or
benchmark task). Run from the repository root:  py -3.12 assets/scripts/worked_example.py

Recorded 2026-12-22 (Python backend, deterministic work budget of 10 reference seconds): found by deduction, the first
stage; program h_map(d_mul(x, c_3), h_filter(d_even(x), input)); all four examples and the unseen case pass. Earlier
wall-clock runs found the same program in 1.67 to 1.85 s on a laptop.
"""
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO), str(REPO / 'engine')]


def task(f, inputs):
    return {'cases': [{'input': i, 'output': f(i)} for i in inputs]}


def main():
    from rei import solver
    from rei import work as W
    from rei.solver import Rei
    from exnihilo.cosmos import dump
    t = task(lambda xs: [x * 3 for x in xs if x % 2 == 0], [[1, 2, 3, 4], [6, 5, 0], [7, 9], [8]])
    for c in t['cases']:
        print(c['input'], '->', c['output'])
    rei = Rei(mode='single-shot')
    with solver.language():
        start = time.time()
        with W.work_mode(W.Meter()):      # deterministic work budget (reference seconds), not wall time
            r = rei.solve(t, 10.0)
        print('found by', r['via'], f'({time.time() - start:.2f} s of wall time):', dump(r['program']))
        print('all examples pass:', r['ok'](t['cases']))
        print('unseen [10, 3, 12] -> [30, 36] passes:', r['ok']([{'input': [10, 3, 12], 'output': [30, 36]}]))


if __name__ == '__main__':
    main()
