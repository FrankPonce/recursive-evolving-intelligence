"""SELECTION-COUNT: how many of the dev592 tasks today's default fails select part of a list with a number computed from
that list? Definitions: DEFINITIONS.md (frozen with this script, before the run). VISIBLE cases only; totals only.

    python -I experiments/SELECTION-COUNT/count.py IO_DIR ROWS_DIR [--out results/counts.json]
IO_DIR: S0A..S3B-io.json (dev592). ROWS_DIR: rows-w*.jsonl of today's default (rei-build/sw1 ss_DEFAULT), the rows
BUILDERS-AT-STEPS used. Stops unless (tasks, right, wrong, no program) = (592, 184, 2, 406). Hidden cases are never read
into the analysis (the loader keeps 'cases' only).
"""
import argparse
import itertools
import json
import random
import re
import sys
from pathlib import Path

COUNTS = (592, 184, 2, 406)
SEEDS = range(1, 21)                      # chance control: 20 fixed shuffles per task
MAX_COMBOS = 4096                         # ambiguous position choices tried per form (product over cases)
CONSTS = (-2, -1, 0, 1, 2)
TESTS = {'even': lambda e: e % 2 == 0, 'odd': lambda e: e % 2 == 1, 'positive': lambda e: e > 0, 'negative': lambda e: e < 0,
         'zero': lambda e: e == 0, 'nonzero': lambda e: e != 0}


def is_int_list(v):
    return isinstance(v, list) and all(type(e) is int for e in v)


# ---- forms: the output as a prefix, suffix or one element of a view of the input -------------------------------------
VIEWS = {'input': lambda x: list(x), 'sorted': lambda x: sorted(x), 'reversed': lambda x: list(x)[::-1],
         'sorted_desc': lambda x: sorted(x, reverse=True)}


def positions(view, y, kind):
    """the set of numbers that place y in the view: prefix -> {length}; suffix -> {length, start}; element -> {index,
    index from the end}. Each alternative is a separate representation, as a set of (repr, value) pairs; None if no fit."""
    n = len(view)
    if kind == 'prefix':
        return [{('len', len(y))}] if isinstance(y, list) and y == view[:len(y)] else None
    if kind == 'suffix':
        return [{('len', len(y)), ('start', n - len(y))}] if isinstance(y, list) and len(y) <= n and y == view[n - len(y):] else None
    if kind == 'element':
        if type(y) is not int:
            return None
        idx = [i for i, e in enumerate(view) if e == y]
        return [{('idx', i), ('from_end', n - 1 - i)} for i in idx] or None
    raise ValueError(kind)


def forms(cases):
    """per form (view, kind): for each case the list of fitting placements; only forms that fit every case"""
    out = {}
    for vname, vf in VIEWS.items():
        for kind in ('prefix', 'suffix', 'element'):
            per = []
            for c in cases:
                p = positions(vf(c['input']), c['output'], kind)
                if p is None:
                    break
                per.append(p)
            else:
                out[(vname, kind)] = per
    return out


def series(choice, rep):
    """the per-case values of one representation under one choice of placements (None if a case lacks it)"""
    vals = []
    for placement in choice:
        d = dict(placement)
        if rep not in d:
            return None
        vals.append(d[rep])
    return vals


REPS = {'prefix': ('len',), 'suffix': ('len', 'start'), 'element': ('idx', 'from_end')}


def loose_series(cases, choice, kind):
    """the representations whose values vary across cases and are not len(input) + a constant"""
    lens = [len(c['input']) for c in cases]
    good = []
    for rep in REPS[kind]:
        v = series(choice, rep)
        if v is None or len(set(v)) < 2 or len({a - b for a, b in zip(v, lens)}) == 1:
            continue
        good.append(v)
    return good


# ---- the number programs (DEFINITIONS.md 2) ----------------------------------------------------------------------------
def bases(x):
    b = {}
    if x:
        b.update(sum=sum(x), max=max(x), min=min(x), first=x[0], last=x[-1])
    else:
        b.update(sum=0)
    for name, t in TESTS.items():
        b['count_' + name] = sum(1 for e in x if t(e))
    return b


def programs(x):
    """name -> value of every number program on list x"""
    out = {}
    n = len(x)
    for name, v in bases(x).items():
        for c in CONSTS:
            out[f'{name}{c:+d}'] = v + c
        out[f'{name}//2'] = v // 2
        out[f'({name}+1)//2'] = (v + 1) // 2
        if n:
            out[f'{name}%len'] = v % n
    return out


def strict_fit(cases, vals):
    """True if one number program gives vals on every case"""
    progs = [programs(c['input']) for c in cases]
    names = set(progs[0])
    for p, v in zip(progs, vals):
        names = {k for k in names if k in p and p[k] == v}
        if not names:
            return False
    return bool(names)


def choices(per):
    """placement choices per case (the product), capped; and whether any case had several"""
    amb = any(len(p) > 1 for p in per)
    combos = itertools.islice(itertools.product(*per), MAX_COMBOS)
    return combos, amb


def classify(cases, shuffle_rng=None):
    """returns (loose, strict, ambiguous_loose, ambiguous_strict_fit, strict_form). shuffle_rng: permute the strict
    targets across cases (chance control; loose status is computed on the real values)"""
    loose = strict = amb_loose = amb_fit = False; sform = None
    for form, per in forms(cases).items():
        combos, amb = choices(per)
        for choice in combos:
            for vals in loose_series(cases, choice, form[1]):
                if amb:
                    amb_loose = True
                else:
                    loose = True
                tv = list(vals)
                if shuffle_rng is not None:
                    shuffle_rng.shuffle(tv)
                if strict_fit(cases, tv):
                    if amb:
                        amb_fit = True
                    else:
                        strict = True; sform = sform or form
    return loose, strict, amb_loose and not loose, amb_fit and not strict, sform


# ---- RELATIVE-1's form (DEFINITIONS.md 5) ------------------------------------------------------------------------------
AGG = {'sum': sum, 'length': len, 'largest': max, 'smallest': min, 'first': lambda x: x[0], 'last': lambda x: x[-1]}
CMP = {'>': lambda a, b: a > b, '<': lambda a, b: a < b, '==': lambda a, b: a == b, '!=': lambda a, b: a != b,
       '>=': lambda a, b: a >= b, '<=': lambda a, b: a <= b}
MAPS = {'v-A': lambda v, A: v - A, 'A-v': lambda v, A: A - v, 'v+A': lambda v, A: v + A,
        'v//A': lambda v, A: v // A if A else None, 'vmodA': lambda v, A: v % A if A else None}


def relative_expresses(cases):
    """a filter v (cmp) A or a map of v and A over a view of the input (A an aggregate of that view, at least two
    different values across cases) gives every visible output; list outputs only"""
    if not all(isinstance(c['output'], list) for c in cases):
        return None                                           # scalar outputs: cannot be told from this check
    for vf in VIEWS.values():
        views = [vf(c['input']) for c in cases]
        if any(not v for v in views):
            continue
        for af in AGG.values():
            A = [af(v) for v in views]
            if len(set(A)) < 2:
                continue
            for cf in CMP.values():
                if all([e for e in v if cf(e, a)] == c['output'] for v, a, c in zip(views, A, cases)):
                    return True
            for mf in MAPS.values():
                if all([mf(e, a) for e in v] == c['output'] for v, a, c in zip(views, A, cases)):
                    return True
    return False


def load(io_dir, rows_dir):
    tasks = {}
    for f in sorted(Path(io_dir).glob('S[0-3][AB]-io.json')):
        for t in json.loads(f.read_text(encoding='utf-8'))['tasks']:
            tasks[f"{f.name[:3]}:{t['id']}"] = [{'input': c['input'], 'output': c['output']} for c in t['cases']]   # visible only
    row = {}
    for p in sorted(Path(rows_dir).glob('rows-w*.jsonl')):
        for l in p.read_text(encoding='utf-8').splitlines():
            if re.search(r'"id": "S[0-3][AB]:', l):
                r = json.loads(l); row[r['id']] = (bool(r.get('fit')), bool(r.get('hidden_kernel')))
    if set(row) != set(tasks):
        sys.exit('integrity: the rows and the tasks are not the same set')
    n = (len(row), sum(h for f, h in row.values() if f), sum(f and not h for f, h in row.values()), sum(not f for f, _ in row.values()))
    if n != COUNTS:
        sys.exit(f'integrity: (tasks, right, wrong, no program) = {n}, expected {COUNTS}')
    return {i: tasks[i] for i in sorted(tasks) if not row[i][0]}


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('io_dir'); ap.add_argument('rows_dir'); ap.add_argument('--out')
    a = ap.parse_args(argv)
    failed = load(a.io_dir, a.rows_dir)
    tot = {'failed tasks': len(failed), 'int-list input on every visible case': 0, 'loose': 0, 'strict': 0,
           'ambiguous (loose only through repeated values)': 0, 'ambiguous with a number-program fit under some choice': 0,
           'strict by kind': {}, 'strict by view': {}}
    strict_cases = {}
    for tid, cases in failed.items():
        if not all(is_int_list(c['input']) for c in cases):
            continue
        tot['int-list input on every visible case'] += 1
        lo, st, al, af, sf = classify(cases)
        tot['loose'] += lo or st
        tot['strict'] += st
        tot['ambiguous (loose only through repeated values)'] += al
        tot['ambiguous with a number-program fit under some choice'] += af
        if st:
            strict_cases[tid] = cases
            tot['strict by kind'][sf[1]] = tot['strict by kind'].get(sf[1], 0) + 1
            tot['strict by view'][sf[0]] = tot['strict by view'].get(sf[0], 0) + 1
    chance = []
    for seed in SEEDS:
        k = 0
        for tid, cases in failed.items():
            if not all(is_int_list(c['input']) for c in cases):
                continue
            rng = random.Random(f'{seed}:{tid}')
            k += classify(cases, rng)[1]
        chance.append(k)
    rel = [relative_expresses(c) for c in strict_cases.values()]
    tot['chance control: strict after shuffling (20 seeds)'] = {'mean': round(sum(chance) / len(chance), 2), 'min': min(chance),
                                                                'max': max(chance)}
    tot['strict tasks RELATIVE-1 would express (visible cases)'] = {'yes': rel.count(True), 'no': rel.count(False),
                                                                    'cannot tell (scalar output)': rel.count(None)}
    s = tot['strict']; ch = tot['chance control: strict after shuffling (20 seeds)']
    clearly = s > ch['max'] and s >= 2 * ch['mean']            # DEFINITIONS.md 6: above every shuffle and at least twice the mean
    tot['rule'] = ('strict under 15 of 406: the line closes' if s < 15 else
                   ('15 or more and clearly above the chance control: may get a plan with its own rule' if clearly else
                    '15 or more but not clearly above the chance control: the line closes'))
    print(json.dumps(tot, indent=1))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(tot, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
