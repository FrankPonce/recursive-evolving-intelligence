"""Fresh list-function material for the semantic-cognition study (docs/SEMANTIC_COGNITION.md section 3).

  python examples/sc_fresh_tasks.py            # writes data/sc-fresh/{calibration,development}/<id>.json

Written by Claude on 2026-12-07 from general programming knowledge, as plain Python functions, before the curriculum
(curriculum/*.json) was reread and without opening any Rule et al. task (development or evaluation). The functions are
NOT expressed in REI's operator language, so some are unreachable for her, as human-authored tasks are.
Calibration and development use disjoint functions and disjoint seeds. Each task: 6 visible cases, 10 hidden cases,
integer lists with values 0..19.
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data' / 'sc-fresh'
N_VISIBLE, N_HIDDEN = 6, 10


def _median_low(x): s = sorted(x); return s[(len(s) - 1) // 2]


def _dedup_adjacent(x): return [v for i, v in enumerate(x) if i == 0 or v != x[i - 1]]


def _takewhile_nondecreasing(x):
    out = []
    for v in x:
        if out and v < out[-1]: break
        out.append(v)
    return out


def _running_max(x):
    out, m = [], None
    for v in x: m = v if m is None else max(m, v); out.append(m)
    return out


def _cumsum(x):
    out, s = [], 0
    for v in x: s += v; out.append(s)
    return out


def _drop_first_max(x): i = x.index(max(x)); return x[:i] + x[i + 1:]


# (id, min_len, function); calibration and development functions are disjoint
CALIBRATION = [
    ('k01', 1, lambda x: x[1:] + x[:1]),                          # rotate left by one
    ('k02', 1, lambda x: [v for v in x if v > x[0]]),             # keep elements above the first
    ('k03', 0, lambda x: [v + 1 for v in x]),                     # increment each
    ('k04', 0, lambda x: sum(1 for v in x if v % 2 == 0)),        # count evens
    ('k05', 0, lambda x: sorted(x, reverse=True)),                # sort descending
    ('k06', 2, lambda x: x[-2:]),                                 # last two
    ('k07', 0, lambda x: sum(v for v in x if v > 5)),             # sum of elements above 5
    ('k08', 1, lambda x: [v - min(x) for v in x]),                # subtract the minimum
    ('k09', 0, lambda x: x + x),                                  # duplicate the list
    ('k10', 2, lambda x: x[1:-1]),                                # drop first and last
    ('k11', 0, lambda x: x[1::2]),                                # odd positions
    ('k12', 1, lambda x: max(x) - min(x)),                        # range
    ('k13', 0, _cumsum),                                          # prefix sums
    ('k14', 0, lambda x: len(set(x))),                            # number of distinct values
]

DEVELOPMENT = [
    ('f01', 1, _drop_first_max),                                  # drop the (first) maximum
    ('f02', 0, lambda x: sorted(x, reverse=True)[:3]),            # three largest, descending
    ('f03', 0, lambda x: [v * v for v in x]),                     # squares
    ('f04', 0, lambda x: [v for v in x if v % 2 == 1]),           # keep odd values
    ('f05', 1, lambda x: x.count(x[0])),                          # occurrences of the first element
    ('f06', 0, lambda x: x + [len(x)]),                           # append the length
    ('f07', 0, lambda x: [sum(x)] + x),                           # prepend the sum
    ('f08', 0, _running_max),                                     # running maximum
    ('f09', 1, lambda x: [abs(x[i + 1] - x[i]) for i in range(len(x) - 1)]),  # absolute differences
    ('f10', 0, lambda x: x + x[::-1]),                            # mirror
    ('f11', 0, lambda x: sorted(set(x))),                         # sorted distinct values
    ('f12', 1, lambda x: sorted(x)[1] if len(x) > 1 else x[0]),   # second smallest (with repeats)
    ('f13', 1, lambda x: [v for v in x if v != x[-1]]),           # remove every copy of the last element
    ('f14', 0, lambda x: x[::2]),                                 # even positions
    ('f15', 0, lambda x: [2 * v + 1 for v in x]),                 # 2v + 1
    ('f16', 1, lambda x: x[0] + x[-1]),                           # first plus last
    ('f17', 0, lambda x: sum(x) % 10),                            # sum mod 10
    ('f18', 0, lambda x: sum(1 for v in x if v > 10)),            # count above 10
    ('f19', 0, _takewhile_nondecreasing),                         # longest non-decreasing prefix
    ('f20', 0, lambda x: [v for v in x for _ in (0, 1)]),         # repeat each element twice
    ('f21', 0, lambda x: [v % 3 for v in x]),                     # each mod 3
    ('f22', 1, lambda x: [x[0]] * len(x)),                        # first element, length times
    ('f23', 1, _median_low),                                      # lower median
    ('f24', 2, lambda x: sorted(x[2:])),                          # drop two, then sort
    ('f25', 0, lambda x: _cumsum(x)[::-1]),                       # prefix sums, reversed
    ('f26', 1, lambda x: [x[i] + x[i + 1] for i in range(len(x) - 1)]),  # pairwise sums
    ('f27', 1, lambda x: [v for v in x if v < x[-1]]),            # keep elements below the last
    ('f28', 1, lambda x: [min(x[i], x[i + 1]) for i in range(len(x) - 1)]),  # pairwise minima
    ('f29', 1, lambda x: [max(x)] + x),                           # prepend the maximum
    ('f30', 0, _dedup_adjacent),                                  # collapse adjacent repeats
    ('f31', 1, lambda x: x.index(max(x))),                        # position of the first maximum
    ('f32', 0, lambda x: sum(v for v in x if v % 2 == 0)),        # sum of evens
    ('f33', 2, lambda x: sorted(x)[1:-1]),                        # sorted, without the extremes
    ('f34', 1, lambda x: [v - x[0] for v in x]),                  # offsets from the first element
    ('f35', 1, lambda x: sum(1 for v in x if v * len(x) > sum(x))),  # count above the mean
    ('f36', 1, lambda x: x[-1] - x[0]),                           # last minus first
    ('f37', 0, lambda x: [min(v, 9) for v in x]),                 # clamp at 9
    ('f38', 0, lambda x: [v for v in x if v % 2 == 0] + [v for v in x if v % 2]),  # evens then odds
    ('f39', 0, lambda x: x[len(x) // 2:] + x[:len(x) // 2]),      # swap halves
    ('f40', 0, lambda x: [x[i] + x[len(x) - 1 - i] for i in range(len(x))]),  # add the mirror image
]


def _inputs(rng, min_len, n):
    xs, seen = [], set()
    while len(xs) < n:
        L = rng.randint(max(min_len, 1 if min_len else 0), 9)
        x = [rng.randint(0, 19) for _ in range(L)]
        if tuple(x) in seen: continue
        seen.add(tuple(x)); xs.append(x)
    return xs


def make(part, base_seed):
    fns = CALIBRATION if part == 'calibration' else DEVELOPMENT; out = []
    for i, (tid, ml, f) in enumerate(fns):
        rng = random.Random(base_seed + i); xs = _inputs(rng, ml, N_VISIBLE + N_HIDDEN)
        cases = [{'input': x, 'output': f(list(x))} for x in xs]
        out.append({'id': tid, 'part': part, 'visible': cases[:N_VISIBLE], 'hidden': cases[N_VISIBLE:],
                    'source': 'examples/sc_fresh_tasks.py (Claude, 2026-12-07)', 'seed': base_seed + i})
    return out


SEEDS = {'calibration': 7701, 'development': 7801}


def split():
    return {p: [t for t, _, _ in (CALIBRATION if p == 'calibration' else DEVELOPMENT)] for p in SEEDS}


def load(part, tid):
    return json.loads((OUT / part / f'{tid}.json').read_text())


def main():
    for part, seed in SEEDS.items():
        d = OUT / part; d.mkdir(parents=True, exist_ok=True)
        for t in make(part, seed): (d / f"{t['id']}.json").write_text(json.dumps(t))
        print(part, len(list(d.glob('*.json'))))


if __name__ == '__main__':
    sys.exit(main())
