"""Build and verify curriculum v0 (docs/INVENTION_ENGINE.md section 62): CS concepts expressible in REI's language.

Each lesson pairs REI's program with an independent Python reference of the concept. Examples are generated from the
REFERENCE on fixed inputs (including edge cases), and the lesson is kept only if REI's program reproduces every example
under REI's trusted evaluator. Mismatches are recorded, not hidden. Written from general CS knowledge; no Rule et al.
task was consulted.   python examples/curriculum_build.py [--out curriculum/cs_v0.json]
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from exnihilo import folds, pulsar, strict  # noqa: E402
from exnihilo.cosmos import dump, execute  # noqa: E402
from exnihilo.genesis import _ctx  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402

X = ['input']
INPUTS = [[3, 1, 4, 1, 5], [2, 7, 1, 8, 2, 8], [6], [0, 0, 3], [9, 4, 7, 2], [5, 5, 5], [1, 2, 3, 4, 5, 6], [8, 3]]


def dedup(x):
    out = []
    for v in x:
        if v not in out: out.append(v)
    return out


def scan(f, x, start=0):
    out, acc = [], start
    for v in x: acc = f(acc, v); out.append(acc)
    return out


LESSONS = [
    # id, concept, prerequisites, program, reference, scope
    ('seq.reverse', 'reverse a sequence', [], ['reverse', X], lambda x: x[::-1], ''),
    ('seq.sort', 'sort ascending', [], ['sort', X], sorted, ''),
    ('seq.distinct', 'distinct elements, first occurrence order', [], ['unique', X], dedup, ''),
    ('seq.head', 'first element', [], ['d_head', X], lambda x: x[0], 'non-empty'),
    ('seq.last', 'last element', [], ['d_last', X], lambda x: x[-1], 'non-empty'),
    ('seq.tail', 'all but the first', ['seq.head'], ['d_tail', X], lambda x: x[1:], ''),
    ('seq.init', 'all but the last', ['seq.last'], ['d_init', X], lambda x: x[:-1], ''),
    ('reduce.sum', 'sum', [], ['sum', X], sum, ''),
    ('reduce.product', 'product', [], ['d_product', X], lambda x: __import__('math').prod(x), ''),
    ('reduce.max', 'maximum', [], ['d_max', X], max, 'non-empty'),
    ('reduce.min', 'minimum', [], ['d_min', X], min, 'non-empty'),
    ('reduce.count', 'number of elements', [], ['length', X], len, ''),
    ('scan.prefix_sum', 'running total', ['reduce.sum', 'fold'], ['e_scan0', ['add', ['d_head', X], ['d_last', X]], X], lambda x: scan(lambda a, v: a + v, x), ''),
    ('scan.running_max', 'running maximum', ['reduce.max', 'fold'], ['e_scan0', ['d_max', X], X], lambda x: scan(max, x), 'non-negative elements (the scan starts at 0)'),
    ('map.square', 'square every element', ['map'], ['h_map', ['d_mul', X, X], X], lambda x: [v * v for v in x], ''),
    ('map.double', 'double every element', ['map'], ['h_map', ['add', X, X], X], lambda x: [2 * v for v in x], ''),
    ('map.increment', 'add one to every element', ['map'], ['h_map', ['add', X, ['d_k1', X]], X], lambda x: [v + 1 for v in x], ''),
    ('filter.even', 'keep even elements', ['filter'], ['h_filter', ['d_even', X], X], lambda x: [v for v in x if v % 2 == 0], ''),
    ('filter.gt2', 'keep elements greater than 2', ['filter'], ['h_filter', ['d_gt', X, ['d_k2', X]], X], lambda x: [v for v in x if v > 2], ''),
    ('compose.descending', 'sort descending', ['seq.sort', 'seq.reverse'], ['reverse', ['sort', X]], lambda x: sorted(x, reverse=True), ''),
    ('compose.sum_squares', 'sum of squares', ['map.square', 'reduce.sum'], ['sum', ['h_map', ['d_mul', X, X], X]], lambda x: sum(v * v for v in x), ''),
    ('compose.count_even', 'how many elements are even', ['filter.even', 'reduce.count'], ['length', ['h_filter', ['d_even', X], X]], lambda x: sum(v % 2 == 0 for v in x), ''),
    ('compose.sorted_distinct', 'distinct elements in ascending order', ['seq.sort', 'seq.distinct'], ['unique', ['sort', X]], lambda x: sorted(set(x)), ''),
    ('compose.range', 'maximum minus minimum', ['reduce.max', 'reduce.min'], ['subtract', ['d_max', X], ['d_min', X]], lambda x: max(x) - min(x), 'non-empty'),
    ('window.differences', 'differences of consecutive elements', [], ['delta', X], lambda x: [b - a for a, b in zip(x, x[1:])], ''),
    ('select.take2', 'first two elements', [], ['d_take', X, ['d_k2', X]], lambda x: x[:2], ''),
    ('select.second_smallest', 'second smallest element', ['seq.sort'], ['d_nth', ['sort', X], ['d_k1', X]], lambda x: sorted(x)[1], 'length at least 2'),
    ('compose.max_difference', 'largest consecutive increase', ['window.differences', 'reduce.max'], ['d_max', ['delta', X]], lambda x: max(b - a for a, b in zip(x, x[1:])), 'length at least 2'),
]
BLOCKED = [('ai.mean', 'arithmetic mean', 'no division operator'), ('ai.dot', 'dot product of two vectors', 'no pairwise combination of two lists into numbers'),
           ('scan.running_min', 'running minimum', 'scans start at 0 and there is no reduce-scan'), ('ai.linear', 'linear function y = a x + b on lists', 'no parameters or tuples'),
           ('cs.graph_bfs', 'breadth-first search', 'no graph values, no general recursion'), ('cs.dp_kadane', 'maximum subarray', 'fold accumulators are scalar')]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default=str(ROOT / 'curriculum' / 'cs_v0.json')); a = ap.parse_args()
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).current(); kept, rejected = [], []
    with folds.installed(), _ctx(g.state['substrate']), strict.installed('strict-v1'):
        for lid, concept, pre, prog, ref, scope in LESSONS:
            ex, bad = [], []
            for x in INPUTS:
                if 'non-empty' in scope and not x: continue
                if 'at least 2' in scope and len(x) < 2: continue
                if 'non-negative' in scope and min(x, default=0) < 0: continue
                want = ref(list(x))
                try: got = execute(prog, list(x), {})
                except Exception as e: got = f'error {type(e).__name__}'
                ex.append({'input': x, 'output': want})
                if dump(got) != dump(want): bad.append({'input': x, 'expected': want, 'got': got})
            entry = {'id': lid, 'concept': concept, 'prerequisites': pre, 'program': prog, 'examples': ex, 'scope': scope, 'provenance': 'taught', 'teacher': 'Claude'}
            (rejected if bad else kept).append(dict(entry, mismatches=bad) if bad else entry)
    out = {'version': 'cs_v0', 'note': 'docs/INVENTION_ENGINE.md section 62; examples come from independent Python references',
           'lessons': kept, 'rejected': rejected, 'blocked': [{'id': i, 'concept': c, 'blocked_by': w} for i, c, w in BLOCKED]}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(out, indent=1))
    print(f'kept {len(kept)}, rejected {len(rejected)}, blocked {len(BLOCKED)}')
    for r in rejected: print('REJECTED', r['id'], r['mismatches'][:2])


if __name__ == '__main__':
    main()
