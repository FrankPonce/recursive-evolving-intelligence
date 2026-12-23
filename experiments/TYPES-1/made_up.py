"""TYPES-1: made-up development tasks (written by the builder; they judge nothing). RULES: name -> (group, arity, function, input maker).
python experiments/TYPES-1/made_up.py [--secs 2] [--only GROUP] [--mode single-shot] prints solved / wrong with the switch off and on (work budget, one process)."""
import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def ints(r, lo=2, hi=7): return [r.randint(-9, 20) for _ in range(r.randint(lo, hi))]
def flags(r): return [True] * r.randint(2, 9) if r.random() < .3 else [r.random() < .5 for _ in range(r.randint(2, 7))]
def word(r): return ''.join(r.choice('abcdeXYZ019') for _ in range(r.randint(3, 8)))
def tup(r, n=None): return tuple(r.randint(-9, 20) for _ in range(n or r.randint(2, 6)))
def flip(r): return r.random() < .5
def dec(r): return round(r.uniform(0, 50), r.choice((1, 2, 3)))
def decs(r, lo=2, hi=6): return [dec(r) for _ in range(r.randint(lo, hi))]


RULES = {
    # several arguments
    'take_k': ('args', 2, lambda x, k: x[:k], lambda r: (ints(r, 4), r.randint(1, 3))),
    'add_k': ('args', 2, lambda x, k: [v + k for v in x], lambda r: (ints(r), r.randint(1, 5))),
    'join': ('args', 2, lambda a, b: a + b, lambda r: (ints(r), ints(r))),
    'join_rev': ('args', 2, lambda a, b: a + b[::-1], lambda r: (ints(r), ints(r))),
    'sum_two': ('args', 2, lambda a, b: a + b, lambda r: (r.randint(0, 50), r.randint(0, 50))),
    'max_two': ('args', 2, max, lambda r: (r.randint(0, 50), r.randint(0, 50))),
    'product3': ('args', 3, lambda a, b, c: a * b * c, lambda r: tuple(r.randint(1, 9) for _ in range(3))),
    'above_k': ('args', 2, lambda x, k: [v for v in x if v > k], lambda r: (ints(r, 5), r.randint(0, 9))),
    'contains': ('args', 2, lambda x, k: k in x, lambda r: (lambda x: (x, r.choice(x) if flip(r) else 30))(ints(r))),
    'len_sum': ('args', 2, lambda a, b: len(a) + sum(b), lambda r: (ints(r), ints(r))),
    # a true/false argument or result, and positions with both
    'pick': ('bool', 3, lambda f, a, b: a if f else b, lambda r: (flip(r), r.randint(0, 50), r.randint(0, 50))),
    'rev_if': ('bool', 2, lambda x, f: x[::-1] if f else x, lambda r: (ints(r), flip(r))),
    'negate': ('bool', None, lambda f: not f, flip),
    'both': ('bool', 2, lambda a, b: a and b, lambda r: (flip(r), flip(r))),
    'differ': ('bool', 2, lambda a, b: a != b, lambda r: (flip(r), flip(r))),
    'mixed_double': ('bool', None, lambda v: v * 2, lambda r: flip(r) if flip(r) else r.randint(0, 30)),
    'mixed_add': ('bool', 2, lambda a, b: a + b, lambda r: (flip(r) if flip(r) else r.randint(0, 30), r.randint(0, 9))),
    'longer': ('bool', 2, lambda a, b: len(a) > len(b), lambda r: (ints(r), ints(r))),
    # lists of true/false
    'count_true': ('flags', None, sum, flags),
    'any_true': ('flags', None, any, flags),
    'all_true': ('flags', None, all, flags),
    'rev_flags': ('flags', None, lambda x: x[::-1], flags),
    'not_all': ('flags', None, lambda x: [not v for v in x], flags),
    'positive': ('flags', None, lambda x: [v > 0 for v in x], ints),
    'evens': ('flags', None, lambda x: [v % 2 == 0 for v in x], ints),
    'big': ('flags', None, lambda x: [v > 5 for v in x], ints),
    'above_flags': ('flags', 2, lambda x, k: [v > k for v in x], lambda r: (ints(r), r.randint(0, 9))),
    # tuples
    'tup_rev': ('tuple', None, lambda t: t[::-1], tup),
    'tup_sum': ('tuple', None, sum, tup),
    'tup_double': ('tuple', None, lambda t: tuple(2 * v for v in t), tup),
    'to_tuple': ('tuple', None, lambda x: tuple(sorted(x)), ints),
    'swap': ('tuple', None, lambda t: (t[1], t[0]), lambda r: tup(r, 2)),
    'min_max': ('tuple', None, lambda x: (min(x), max(x)), ints),
    'firsts': ('tuple', None, lambda x: [t[0] for t in x], lambda r: [tup(r, 2) for _ in range(r.randint(2, 5))]),
    'pair_sums': ('tuple', None, lambda x: [a + b for a, b in x], lambda r: [tup(r, 2) for _ in range(r.randint(2, 5))]),
    'tup_join': ('tuple', 2, lambda a, b: a + b, lambda r: (tup(r), tup(r))),
    'name_age': ('tuple', None, lambda t: t[1], lambda r: (word(r), r.randint(1, 90))),
    # decimals (step 3; needs types1.DECIMALS)
    'd_half': ('dec', None, lambda v: v / 2, lambda r: r.randint(1, 99)),
    'd_mean': ('dec', None, lambda x: sum(x) / len(x), ints),
    'd_mean2': ('dec', 2, lambda a, b: (a + b) / 2, lambda r: (dec(r), dec(r))),
    'd_ratio': ('dec', 2, lambda a, b: a / b, lambda r: (r.randint(1, 60), r.randint(1, 12))),
    'd_total': ('dec', None, sum, decs),
    'd_largest': ('dec', None, max, decs),
    'd_sorted': ('dec', None, sorted, decs),
    'd_thirds': ('dec', None, lambda x: [v / 3 for v in x], ints),
    'd_double': ('dec', None, lambda x: [v * 2 for v in x], decs),
    'd_plus': ('dec', 2, lambda x, k: [v + k for v in x], lambda r: (decs(r), dec(r))),
    'd_area': ('dec', 2, lambda a, b: a * b / 2, lambda r: (r.randint(1, 30), r.randint(1, 30))),
    'd_fahr': ('dec', None, lambda c: c * 9 / 5 + 32, lambda r: r.randint(-20, 60)),
    'd_whole': ('dec', None, int, dec),
    'd_spread': ('dec', None, lambda x: max(x) - min(x), decs),
    'd_big': ('dec', None, lambda x: [v for v in x if v > 25], lambda r: decs(r, 4, 7)),
    'd_product': ('dec', 2, lambda a, b: a * b, lambda r: (dec(r), dec(r))),
    # text through the same door
    'txt_rev': ('text', None, lambda s: s[::-1], word),
    'txt_upper': ('text', None, str.upper, word),
    'txt_len': ('text', None, len, word),
    'txt_join': ('text', 2, lambda a, b: a + b, lambda r: (word(r), word(r))),
    'txt_first': ('text', 2, lambda s, k: s[:k], lambda r: (word(r), r.randint(1, 3))),
}


def tasks(seed=20261223, only=None):
    out = []
    for name, (group, n, f, make) in RULES.items():
        if only and group != only: continue
        r = random.Random(f'{seed}-{name}'); cases = []; seen = set()
        for _ in range(400):
            x = make(r)
            if repr(x) in seen: continue
            seen.add(repr(x)); cases.append({'input': list(x) if n else x, 'output': f(*x) if n else f(x)})   # arguments as a plain list: fair to the switch-off arm
            if len(cases) == 18: break
        k = max(2, len(cases) // 2) if len(cases) < 18 else 8       # true/false alone has only 2 to 4 different inputs
        if len({repr(c['output']) for c in cases}) == 1 or len(cases) < 5: k = len(cases)
        t = {'id': name, 'group': group, 'cases': cases[:k], 'hidden': cases[k:] or cases}
        out.append(dict(t, arity=n) if n else t)
    return out


def export(path, decimals):
    """the made-up tasks in MATERIAL-REQUEST.md's format, for smoke runs"""
    import json
    def mark(v): return {'tuple': [mark(e) for e in v]} if isinstance(v, tuple) else [mark(e) for e in v] if isinstance(v, list) else v  # noqa: E306
    cs = lambda l: [{'input': mark(c['input']), 'output': mark(c['output'])} for c in l]  # noqa: E731
    ts = [{'id': t['id'], 'group': t['group'], 'arity': t.get('arity', 1), 'visible': cs(t['cases']), 'hidden': cs(t['hidden'])} for t in tasks() if (t['group'] == 'dec') == decimals]
    Path(path).write_text(json.dumps(ts), encoding='utf-8'); print(len(ts), 'tasks')


def main():
    if '--export' in sys.argv: export(sys.argv[sys.argv.index('--export') + 1], '--decimals' in sys.argv); return
    ap = argparse.ArgumentParser(); ap.add_argument('--secs', type=float, default=2.0); ap.add_argument('--only'); ap.add_argument('--mode', default='single-shot')
    ap.add_argument('--arms', default='off,on'); a = ap.parse_args()
    import os
    os.environ['REI_PORTFOLIO'] = '0'
    from rei import engine, backend, solver, types1, work  # noqa: F401
    from exnihilo.cosmos import dump
    backend.apply('native3'); solver.warm_process(1.0); total = {}
    ts = tasks(only=a.only)
    for arm in a.arms.split(','):
        types1.SWITCH[0] = types1.DECIMALS[0] = arm == 'on'
        for t in ts:
            rei = solver.Rei(mode=a.mode); err = None; ok = False; r = {}
            m = work.Meter()
            with solver.language(), work.work_mode(m), rei.exam():
                try:
                    q = {k: t[k] for k in ('cases', 'arity') if k in t}
                    r = rei.solve(q, a.secs)
                    if r.get('program') is not None: ok = r['ok'](t['hidden'])
                    if ok and 'door' in r and r['door'].dec: ok = all(types1.right(rei, r, c) for c in t['hidden']) or 'ANSWER'
                    elif ok and 'door' in r:                   # the answer in the caller's own kinds, types included
                        ok = all(repr(types1.answer(rei, r, c['input'])) == repr(types1._fit(c['output'], r['door'].to) if not isinstance(c['output'], (list, tuple)) else c['output']) for c in t['hidden']) or 'ANSWER'
                except Exception as e:  # noqa: BLE001
                    err = f'{type(e).__name__}: {e}'
            c = total.setdefault((t['group'], arm), [0, 0, 0]); c[0] += 1; c[1] += ok is True; c[2] += r.get('program') is not None and not ok
            print(arm, t['group'], t['id'], 'right' if ok is True else ok if ok else 'WRONG' if r.get('program') is not None else '-', r.get('via'), round(m.units() / 1e11, 2),
                  dump(r['program'])[:150] if r.get('program') is not None else '', err or '', flush=True)
    for k, v in sorted(total.items()): print(*k, 'tasks %d right %d wrong %d' % tuple(v))


if __name__ == '__main__': main()
