"""TEACH task families: parameterized integer-list task generators (P4 TEACH; experiments/TEACH/PREREG.md section 1).

The families were written from word descriptions of the kinds of tasks REI misses at 10 s (position edits, constant
outputs, head-parameterized operations, value relations, counts, segment operations, aggregates). The family code reads
no evaluation data. Each family is a function f(params) -> (x -> y | raises); a task is f applied to seeded random
inputs: 8 visible and 12 hidden cases, all generated. `exclude_dev` drops every generated task whose function
reproduces all visible outputs of any evaluation task (evaluation VISIBLE cases only).

These functions define tasks for REI to solve. They are never given to REI as programs (Autonomous profile).
"""
import hashlib
import json
import random

ERR = (ValueError, TypeError, IndexError, ZeroDivisionError, KeyError, OverflowError)


def _rng(*parts):
    return random.Random(int(hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:16], 16))


def need(cond):
    if not cond:
        raise ValueError('undefined')


# ---- families: name -> (parameter sampler, maker) ------------------------------------------------------------------
def _k(r, lo=0, hi=3): return r.randint(lo, hi)
def _c(r, big): return r.randint(0, 99 if big else 9)


def set_at(k, c):
    def f(x): need(len(x) > k); return x[:k] + [c] + x[k + 1:]
    return f


def insert_at(k, c):
    def f(x): need(len(x) >= k); return x[:k] + [c] + x[k:]
    return f


def delete_at(k):
    def f(x): need(len(x) > k); return x[:k] + x[k + 1:]
    return f


def swap(i, j):
    def f(x):
        need(len(x) > max(i, j)); y = list(x); y[i], y[j] = y[j], y[i]; return y
    return f


def swap_last(i):
    def f(x):
        need(len(x) > i); y = list(x); y[i], y[-1] = y[-1], y[i]; return y
    return f


def prepend(cs):
    return lambda x: list(cs) + x


def append(cs):
    return lambda x: x + list(cs)


def wrap(a, b):
    return lambda x: list(a) + x + list(b)


def const_list(cs):
    return lambda x: list(cs)


def const_len(c):
    return lambda x: [c] * len(x)


def rotate(k):
    def f(x): need(len(x) > 0); s = k % len(x); return x[s:] + x[:s]
    return f


def reverse_prefix(k):
    def f(x): need(len(x) >= k); return x[:k][::-1] + x[k:]
    return f


def sort_prefix(k):
    def f(x): need(len(x) >= k); return sorted(x[:k]) + x[k:]
    return f


def take_head():
    def f(x): need(len(x) > 0); return x[1:1 + x[0]]
    return f


def drop_head():
    def f(x): need(len(x) > 0); return x[1 + x[0]:]
    return f


def repeat_head(n):
    def f(x): need(len(x) > 0); return [x[0]] * n
    return f


def head_times_head():
    def f(x): need(len(x) > 0 and x[0] <= 12); return [x[0]] * x[0]
    return f


def count_head():
    def f(x): need(len(x) > 0); return [x.count(x[0])]
    return f


def filter_eq_head():
    def f(x): need(len(x) > 0); return [v for v in x if v == x[0]]
    return f


def filter_ne_head():
    def f(x): need(len(x) > 0); return [v for v in x if v != x[0]]
    return f


def elem_at_head():
    def f(x): need(len(x) > 0 and 0 <= x[0] < len(x)); return [x[x[0]]]
    return f


def after_first(c):
    def f(x): need(c in x); return x[x.index(c) + 1:]
    return f


def before_first(c):
    def f(x): need(c in x); return x[:x.index(c)]
    return f


def remove_value(c):
    return lambda x: [v for v in x if v != c]


def replace_value(a, b):
    return lambda x: [b if v == a else v for v in x]


def count_value(c):
    return lambda x: [x.count(c)]


def count_gt(c):
    return lambda x: [sum(v > c for v in x)]


def keep_gt_first():
    def f(x): need(len(x) > 0); return [v for v in x[1:] if v > x[0]]
    return f


def dedup_first():
    def f(x):
        out = []
        for v in x:
            if v not in out: out.append(v)
        return out
    return f


def singles():
    return lambda x: [v for v in x if x.count(v) == 1]


def repeated():
    return lambda x: [v for v in x if x.count(v) > 1]


def count_distinct():
    return lambda x: [len(set(x))]


def max_minus_min():
    def f(x): need(len(x) > 0); return [max(x) - min(x)]
    return f


def index_of_max():
    def f(x): need(len(x) > 0); return [x.index(max(x))]
    return f


def prefix_max():
    def f(x):
        out, m = [], None
        for v in x:
            m = v if m is None else max(m, v); out.append(m)
        return out
    return f


def pair_sums():
    return lambda x: [a + b for a, b in zip(x, x[1:])]


def even_index():
    return lambda x: x[::2]


def odd_index():
    return lambda x: x[1::2]


def every_k(k):
    return lambda x: x[::k]


def positions_of(c):
    return lambda x: [i for i, v in enumerate(x) if v == c]


def interleave_halves():
    def f(x):
        h = (len(x) + 1) // 2; a, b = x[:h], x[h:]; out = []
        for i in range(h):
            out.append(a[i])
            if i < len(b): out.append(b[i])
        return out
    return f


def sort_desc():
    return lambda x: sorted(x, reverse=True)


def evens_then_odds():
    return lambda x: [v for v in x if v % 2 == 0] + [v for v in x if v % 2]


def add_index():
    return lambda x: [v + i for i, v in enumerate(x)]


def mul_const(c):
    return lambda x: [v * c for v in x]


def sum_list():
    return lambda x: [sum(x)]


def last_k(k):
    return lambda x: x[-k:] if k else []


def first_k(k):
    return lambda x: x[:k]


def duplicate_each():
    return lambda x: [v for v in x for _ in (0, 1)]


def move_first_last():
    def f(x): need(len(x) > 0); return x[1:] + x[:1]
    return f


def move_max_front():
    def f(x):
        need(len(x) > 0); i = x.index(max(x)); return [x[i]] + x[:i] + x[i + 1:]
    return f


def range_head():
    def f(x): need(len(x) > 0 and x[0] <= 12); return list(range(1, x[0] + 1))
    return f


def count_lt_each():
    return lambda x: [sum(w < v for w in x) for v in x]


def digits_join_rev():
    def f(x):
        need(0 < len(x) <= 6 and all(0 <= v <= 9 for v in x)); return int(''.join(str(v) for v in reversed(x)))
    return f


def digits_join():
    def f(x):
        need(0 < len(x) <= 6 and all(0 <= v <= 9 for v in x) and x[0] != 0); return int(''.join(str(v) for v in x))
    return f


FAMILIES = {
    # name: (params(r) -> tuple, maker)
    'set_at': (lambda r: (_k(r), _c(r, r.random() < .5)), set_at),
    'insert_at': (lambda r: (_k(r), _c(r, r.random() < .5)), insert_at),
    'delete_at': (lambda r: (_k(r),), delete_at),
    'swap': (lambda r: tuple(sorted(r.sample(range(4), 2))), swap),
    'swap_last': (lambda r: (_k(r, 0, 2),), swap_last),
    'prepend': (lambda r: (tuple(_c(r, True) for _ in range(r.randint(1, 4))),), prepend),
    'append': (lambda r: (tuple(_c(r, True) for _ in range(r.randint(1, 4))),), append),
    'wrap': (lambda r: (tuple(_c(r, True) for _ in range(r.randint(1, 3))), tuple(_c(r, True) for _ in range(r.randint(1, 3)))), wrap),
    'const_list': (lambda r: (tuple(_c(r, True) for _ in range(r.randint(1, 10))),), const_list),
    'const_len': (lambda r: (_c(r, True),), const_len),
    'rotate': (lambda r: (r.randint(1, 3),), rotate),
    'reverse_prefix': (lambda r: (r.randint(2, 4),), reverse_prefix),
    'sort_prefix': (lambda r: (r.randint(2, 4),), sort_prefix),
    'take_head': (lambda r: (), take_head), 'drop_head': (lambda r: (), drop_head),
    'repeat_head': (lambda r: (r.randint(2, 10),), repeat_head), 'head_times_head': (lambda r: (), head_times_head),
    'count_head': (lambda r: (), count_head), 'filter_eq_head': (lambda r: (), filter_eq_head),
    'filter_ne_head': (lambda r: (), filter_ne_head), 'elem_at_head': (lambda r: (), elem_at_head),
    'after_first': (lambda r: (_c(r, False),), after_first), 'before_first': (lambda r: (_c(r, False),), before_first),
    'remove_value': (lambda r: (_c(r, False),), remove_value),
    'replace_value': (lambda r: (_c(r, False), _c(r, True)), replace_value),
    'count_value': (lambda r: (_c(r, False),), count_value), 'count_gt': (lambda r: (_c(r, True),), count_gt),
    'keep_gt_first': (lambda r: (), keep_gt_first), 'dedup_first': (lambda r: (), dedup_first),
    'singles': (lambda r: (), singles), 'repeated': (lambda r: (), repeated),
    'count_distinct': (lambda r: (), count_distinct), 'max_minus_min': (lambda r: (), max_minus_min),
    'index_of_max': (lambda r: (), index_of_max), 'prefix_max': (lambda r: (), prefix_max),
    'pair_sums': (lambda r: (), pair_sums), 'even_index': (lambda r: (), even_index),
    'odd_index': (lambda r: (), odd_index), 'every_k': (lambda r: (r.randint(3, 4),), every_k),
    'positions_of': (lambda r: (_c(r, False),), positions_of), 'interleave_halves': (lambda r: (), interleave_halves),
    'sort_desc': (lambda r: (), sort_desc), 'evens_then_odds': (lambda r: (), evens_then_odds),
    'add_index': (lambda r: (), add_index), 'mul_const': (lambda r: (r.randint(2, 9),), mul_const),
    'sum_list': (lambda r: (), sum_list), 'last_k': (lambda r: (r.randint(1, 4),), last_k),
    'first_k': (lambda r: (r.randint(1, 4),), first_k), 'duplicate_each': (lambda r: (), duplicate_each),
    'move_first_last': (lambda r: (), move_first_last), 'move_max_front': (lambda r: (), move_max_front),
    'range_head': (lambda r: (), range_head), 'count_lt_each': (lambda r: (), count_lt_each),
    'digits_join_rev': (lambda r: (), digits_join_rev), 'digits_join': (lambda r: (), digits_join),
}


def _input(r, big, digits=False):
    if digits:
        return [r.randint(0 if r.random() < .3 else 1, 9) for _ in range(r.randint(1, 6))]
    n = r.randint(0, 10)
    return [r.randint(0, 99 if big else 9) for _ in range(n)]


def make_task(family, k, seed, n_vis=8, n_hid=12, tries=400):
    """One task of `family` (instance k): parameters and inputs from a seeded RNG. None if the function is undefined on
    too many inputs or constant where the family is not a constant family."""
    sampler, maker = FAMILIES[family]
    r = _rng('teach', family, k, seed)
    params = sampler(r)
    f = maker(*params)
    big = r.random() < .5
    digits = family.startswith('digits')
    cases, seen = [], set()
    for _ in range(tries):
        x = _input(r, big, digits)
        if family in ('take_head', 'drop_head', 'elem_at_head', 'head_times_head', 'range_head') and x:
            x[0] = r.randint(0, min(len(x), 9))
        if family in ('after_first', 'before_first') and r.random() < .8 and x:
            x[r.randrange(len(x))] = params[0]
        key = json.dumps(x)
        if key in seen:
            continue
        try:
            y = f(list(x))
        except ERR:
            continue
        seen.add(key); cases.append({'input': x, 'output': y})
        if len(cases) == n_vis + n_hid:
            break
    if len(cases) < n_vis + n_hid:
        return None
    outs = {json.dumps(c['output']) for c in cases}
    if len(outs) == 1 and family != 'const_list':
        return None
    return {'id': f'teach:{family}:{seed}:{k}', 'family': family, 'params': list(params),
            'cases': cases[:n_vis], 'hidden': cases[n_vis:], 'generated': True, 'authored': False}


def generate(per_family, seed=0, families=None):
    out = []
    for fam in sorted(families or FAMILIES):
        for k in range(per_family):
            t = make_task(fam, k, seed)
            if t is not None:
                out.append(t)
    return out


def function_of(task):
    sampler, maker = FAMILIES[task['family']]
    return maker(*[tuple(p) if isinstance(p, list) else p for p in task['params']])


def exclude_dev(tasks, dev_visible):
    """Drop generated tasks whose function reproduces ALL visible outputs of some evaluation task. `dev_visible` is a
    list of visible-case lists (evaluation VISIBLE cases only; hidden cases are never passed in)."""
    keep, dropped = [], []
    for t in tasks:
        f = function_of(t); hit = None
        for i, cases in enumerate(dev_visible):
            ok = True
            for c in cases:
                try:
                    if f(list(c['input'])) != c['output']:
                        ok = False; break
                except ERR:
                    ok = False; break
                except Exception:  # noqa: BLE001  (non-list inputs etc.)
                    ok = False; break
            if ok and cases:
                hit = i; break
        (dropped if hit is not None else keep).append(t if hit is None else dict(t, dev_match=hit))
    return keep, dropped


def load_dev_visible(paths):
    """Visible cases only, from bench material files (*.jsonl tasks or *-io.json sessions)."""
    import glob
    out = []
    for pat in paths:
        for p in sorted(glob.glob(pat)):
            if p.endswith('.jsonl'):
                for l in open(p, encoding='utf-8'):
                    if l.strip():
                        out.append(json.loads(l)['cases'])
            else:
                for t in json.load(open(p, encoding='utf-8'))['tasks']:
                    out.append(t['cases'])
    return out
