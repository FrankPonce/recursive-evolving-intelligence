"""Build and verify curriculum positional v0 (docs/INVENTION_ENGINE.md 69.1) on language extension v2.
Lessons pair REI's program with an independent Python reference; kept only if the program reproduces every example.
  python examples/curriculum_positional.py [--out curriculum/positional_v0.json]
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from exnihilo import folds, numeric, positional, pulsar, strict, typed  # noqa: E402
from exnihilo.cosmos import dump, execute  # noqa: E402
from exnihilo.genesis import _ctx  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402

X = ['input']; H, L, M = ['d_head', X], ['d_last', X], ['d_nth', X, ['d_k1', X]]
INPUTS = [[3, 1, 4, 1, 5], [2, 7, 1, 8, 2, 8], [6, 2], [0, 0, 3], [9, 4, 7, 2], [5, 5, 5], [1, 2, 3, 4, 5, 6], [8, 3, 5], [-2, 4, -1, 3]]


def win(x, i): return (x[i - 1] if i > 0 else x[i], x[i], x[i + 1] if i + 1 < len(x) else x[i])


def runmin(x):
    out, m = [], None
    for v in x: m = v if m is None else min(m, v); out.append(m)
    return out


LESSONS = [
    ('pos.scale_by_index', 'multiply each element by its position', ['map', 'index'], ['e_mapi', ['d_mul', H, L], X], lambda x: [i * v for i, v in enumerate(x)]),
    ('pos.add_index', 'add its position to each element', ['map', 'index'], ['e_mapi', ['add', H, L], X], lambda x: [i + v for i, v in enumerate(x)]),
    ('pos.even_positions', 'elements at even positions', ['filter', 'index'], ['e_filteri', ['d_even', H], X], lambda x: x[0::2]),
    ('pos.odd_positions', 'elements at odd positions', ['filter', 'index'], ['e_filteri', ['d_even', ['add', H, ['d_k1', X]]], X], lambda x: x[1::2]),
    ('win.neighbour_sum', 'each element plus its neighbours (edges count the element twice)', ['window'], ['e_mapw', ['add', ['add', H, M], L], X],
     lambda x: [sum(win(x, i)) for i in range(len(x))]),
    ('win.local_max', 'elements strictly greater than both neighbours', ['window', 'filter'], ['e_filterw', ['d_gt', M, ['d_max', ['pair', H, L]]], X],
     lambda x: [x[i] for i in range(len(x)) if x[i] > max(win(x, i)[0], win(x, i)[2])]),
    ('win.rise', 'elements greater than the previous one (the first kept if greater than itself: never)', ['window', 'filter'], ['e_filterw', ['d_gt', M, H], X],
     lambda x: [x[i] for i in range(len(x)) if x[i] > win(x, i)[0]]),
    ('state.running_min', 'running minimum', ['scan', 'state'], ['e_scan2h', ['pair', ['d_min', ['pair', H, L]], L], X], runmin),
    ('state.running_count_even', 'running count of even elements', ['scan', 'state'],
     ['e_scan2', ['pair', ['add', H, ['d_ifn', ['d_even', L], ['d_k1', X], ['d_k0', X]]], L], X],
     lambda x: [sum(1 for v in x[:i + 1] if v % 2 == 0) for i in range(len(x))]),
    ('fix.drop_until_short', 'repeatedly drop the first element while more than two remain', ['fixed point'],
     ['e_fix', ['d_ifl', ['d_gt', ['length', X], ['d_k2', X]], ['d_tail', X], X], X], lambda x: x[-2:] if len(x) > 2 else x),
]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default=str(ROOT / 'curriculum' / 'positional_v0.json')); a = ap.parse_args()
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).current(); kept, rejected = [], []
    with folds.installed(), numeric.installed(), positional.installed(), _ctx(g.state['substrate']), typed.installed(), strict.installed('strict-v1'):
        for lid, concept, pre, prog, ref in LESSONS:
            ex, bad = [], []
            for x in INPUTS:
                want = ref(list(x))
                try: got = execute(prog, list(x), {})
                except Exception as e: got = f'error {type(e).__name__}: {e}'
                ex.append({'input': x, 'output': want})
                if dump(got) != dump(want): bad.append({'input': x, 'expected': want, 'got': got})
            e = {'id': lid, 'concept': concept, 'prerequisites': pre, 'program': prog, 'examples': ex, 'requires': ['folds', 'numeric', 'positional', 'typed'],
                 'provenance': 'taught', 'teacher': 'Claude'}
            (rejected if bad else kept).append(dict(e, mismatches=bad) if bad else e)
    out = {'version': 'positional_v0', 'note': 'docs/INVENTION_ENGINE.md 69.1', 'lessons': kept, 'rejected': rejected}
    Path(a.out).write_text(json.dumps(out, indent=1)); print(f'kept {len(kept)}, rejected {len(rejected)}')
    for r in rejected: print('REJECTED', r['id'], json.dumps(r['mismatches'][:2])[:300])


if __name__ == '__main__':
    main()
