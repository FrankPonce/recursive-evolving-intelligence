"""Build and verify curriculum math v1 (docs/INVENTION_ENGINE.md section 63) on the language extension.

Levels: 0 arithmetic with division; 2 discrete calculus; 3 linear algebra on pairs (input: a list of [a, b] pairs);
4 statistics; DP: maximum subarray. Examples come from independent Python references; a lesson is kept only if REI's
program reproduces them all under the trusted evaluator (folds, numeric, typed, strict-v1 installed).
Written from general mathematics; no Rule et al. task was consulted.
  python examples/curriculum_math.py [--out curriculum/math_v1.json]
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from exnihilo import folds, numeric, pulsar, strict, typed  # noqa: E402
from exnihilo.cosmos import dump, execute  # noqa: E402
from exnihilo.genesis import _ctx  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402

X = ['input']
H, L, S0, S1 = ['d_head', X], ['d_last', X], ['d_head', X], ['d_nth', X, ['d_k1', X]]
LISTS = [[3, 1, 4, 1, 5], [2, 7, 1, 8, 2, 8], [6, 2], [0, 0, 3], [9, 4, 7, 2], [5, 5, 5], [1, 2, 3, 4, 5, 6], [8, 3, 5]]
SIGNED = [[1, -3, 4, -1, 2, 1, -5, 4], [-2, -1, -3], [5], [2, -1, 2, -1, 2], [3, -4, 5, -2, 1], [-1, 6, -2, 3]]
PAIRS = [[[1, 2], [3, 4]], [[2, 5], [1, 1], [0, 7]], [[3, 3]], [[1, 0], [0, 1], [2, 2]], [[4, 1], [2, 3], [1, 5], [0, 2]]]


def r12(v): return v if isinstance(v, (int, list)) else round(v, 12)


def div(a, b): return a // b if a % b == 0 else round(a / b, 12)


def kadane(x):
    best = cur = 0
    for v in x: cur = max(0, cur + v); best = max(best, cur)
    return best


MEAN = ['d_div', ['sum', X], ['length', X]]
LESSONS = [
    # id, level, concept, prerequisites, program, reference, inputs
    ('arith.mean', 0, 'arithmetic mean', ['reduce.sum', 'reduce.count', 'arith.division'], MEAN, lambda x: div(sum(x), len(x)), LISTS),
    ('arith.half_total', 0, 'half of the total', ['reduce.sum', 'arith.division'], ['d_div', ['sum', X], ['d_k2', X]], lambda x: div(sum(x), 2), LISTS),
    ('arith.floor_mean', 0, 'mean rounded down', ['arith.mean', 'arith.floor'], ['d_floor', MEAN], lambda x: sum(x) // len(x), LISTS),
    ('dcalc.difference', 2, 'discrete derivative: consecutive differences', ['window.differences'], ['delta', X], lambda x: [b - a for a, b in zip(x, x[1:])], LISTS),
    ('dcalc.second_difference', 2, 'second discrete derivative', ['dcalc.difference'], ['delta', ['delta', X]],
     lambda x: [b - a for a, b in zip(*(lambda d: (d, d[1:]))([b - a for a, b in zip(x, x[1:])]))], LISTS),
    ('dcalc.telescoping', 2, 'the sum of the differences equals last minus first', ['dcalc.difference', 'reduce.sum'], ['sum', ['delta', X]], lambda x: x[-1] - x[0], LISTS),
    ('dcalc.integral_of_derivative', 2, 'running sum of differences: each value minus the first', ['dcalc.difference', 'scan.prefix_sum'],
     ['e_scan0', ['add', H, L], ['delta', X]], lambda x: [v - x[0] for v in x[1:]], LISTS),
    ('stat.median_odd', 4, 'median of an odd-length list', ['seq.sort', 'arith.division', 'arith.floor'],
     ['d_nth', ['sort', X], ['d_floor', ['d_div', ['length', X], ['d_k2', X]]]], lambda x: sorted(x)[len(x) // 2], [v for v in LISTS if len(v) % 2]),
    ('stat.mean_of_squares', 4, 'second moment: mean of squares', ['map.square', 'arith.mean'], ['d_div', ['sum', ['h_map', ['d_mul', X, X], X]], ['length', X]],
     lambda x: div(sum(v * v for v in x), len(x)), LISTS),
    ('stat.range', 4, 'spread: maximum minus minimum', ['reduce.max', 'reduce.min'], ['subtract', ['d_max', X], ['d_min', X]], lambda x: max(x) - min(x), LISTS),
    ('stat.total_deviation_from_first', 4, 'sum of deviations from the first value', ['dcalc.integral_of_derivative', 'reduce.sum'],
     ['sum', ['e_scan0', ['add', H, L], ['delta', X]]], lambda x: sum(v - x[0] for v in x[1:]), LISTS),
    ('la.dot', 3, 'dot product of two vectors given as a list of pairs', ['reduce.sum', 'pairs'], ['sum', ['e_mapn', ['d_mul', H, L], X]],
     lambda p: sum(a * b for a, b in p), PAIRS),
    ('la.vector_sum', 3, 'elementwise sum of two vectors given as pairs', ['pairs'], ['e_mapn', ['add', H, L], X], lambda p: [a + b for a, b in p], PAIRS),
    ('la.l1_distance', 3, 'Manhattan distance between two vectors given as pairs', ['pairs', 'reduce.sum'], ['sum', ['e_mapn', ['abs', ['subtract', H, L]], X]],
     lambda p: sum(abs(a - b) for a, b in p), PAIRS),
    ('dp.max_subarray', 5, 'maximum subarray sum (Kadane), empty subarray allowed', ['fold2', 'reduce.max'],
     ['d_max', ['e_fold2', ['pair', ['d_max', ['pair', ['d_k0', X], ['add', S0, L]]], ['d_max', ['d_init', X]]], X]], kadane, SIGNED),
    ('dp.min_via_state', 5, 'minimum tracked through a fold state', ['fold2'], ['d_head', ['e_fold2h', ['pair', ['d_min', ['pair', S0, L]], L], X]], min, SIGNED),
]
BLOCKED = [('stat.variance', 'population variance', 'needs mean of squares minus squared mean: depth fits, but float rounding differs from the reference; exact rationals needed'),
           ('stat.mode', 'most frequent value', 'needs counting into a table (histogram records are not numeric)'),
           ('alg.poly_eval', 'evaluate a polynomial at x', 'needs a closure over x inside the fold step'),
           ('calc.symbolic_derivative', 'differentiate an expression', 'planned as program-transformation lessons (level 5)'),
           ('cs.graph_bfs', 'breadth-first search', 'no graph values, no general recursion')]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default=str(ROOT / 'curriculum' / 'math_v1.json')); a = ap.parse_args()
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).current(); kept, rejected = [], []
    with folds.installed(), numeric.installed(), _ctx(g.state['substrate']), typed.installed(), strict.installed('strict-v1'):
        for lid, level, concept, pre, prog, ref, inputs in LESSONS:
            ex, bad = [], []
            for x in inputs:
                want = r12(ref(json.loads(json.dumps(x))))
                try: got = execute(prog, x, {})
                except Exception as e: got = f'error {type(e).__name__}: {e}'
                ex.append({'input': x, 'output': want})
                if dump(got) != dump(want): bad.append({'input': x, 'expected': want, 'got': got})
            entry = {'id': lid, 'level': level, 'concept': concept, 'prerequisites': pre, 'program': prog, 'examples': ex,
                     'requires': ['folds', 'numeric', 'typed'], 'provenance': 'taught', 'teacher': 'Claude'}
            (rejected if bad else kept).append(dict(entry, mismatches=bad) if bad else entry)
    out = {'version': 'math_v1', 'note': 'docs/INVENTION_ENGINE.md section 63; examples from independent Python references', 'lessons': kept,
           'rejected': rejected, 'blocked': [{'id': i, 'concept': c, 'blocked_by': w} for i, c, w in BLOCKED]}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(out, indent=1))
    print(f'kept {len(kept)}, rejected {len(rejected)}, blocked {len(BLOCKED)}')
    for r in rejected: print('REJECTED', r['id'], json.dumps(r['mismatches'][:2])[:300])


if __name__ == '__main__':
    main()
