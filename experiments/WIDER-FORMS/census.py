"""WIDER-FORMS: how many of today's failures have the SHAPE of the planned forms? Visible cases only; prints counts only, no search.

    python -I census.py TASKS.jsonl ROWS_DIR
"""
import collections
import json
import sys
from pathlib import Path


def sub(y, x):
    it = iter(x); return all(any(a == b for b in it) for a in y)


def flat(v): return isinstance(v, list) and all(type(i) is int for i in v)


def shape(cases):
    xs, ys = [c['input'] for c in cases], [c['output'] for c in cases]
    if not all(map(flat, xs)): return 'input is not one integer list'
    if not all(map(flat, ys)): return 'output is not an integer list'
    if all(len(x) == len(y) for x, y in zip(xs, ys)):
        if all(sorted(x) == sorted(y) for x, y in zip(xs, ys)): return 'same length: a reordering'
        n = sum(map(len, xs)); same = sum(a == b for x, y in zip(xs, ys) for a, b in zip(x, y))
        return 'same length: most items kept in place' if n and same > n / 2 else 'same length: other (map or running value)'
    if all(sub(y, x) for x, y in zip(xs, ys)):
        if all(x[:len(y)] == y or x[len(x) - len(y):] == y for x, y in zip(xs, ys)): return 'items kept in order: always a prefix or suffix'
        return 'items kept in order: other (filter)'
    if all(sub(y, x[::-1]) or sub(y, sorted(x)) or sub(y, sorted(x)[::-1]) for x, y in zip(xs, ys)): return 'filter after reversing or sorting'
    if len({len(x) - len(y) for x, y in zip(xs, ys)}) == 1: return 'length changes by a constant'
    if all(len(y) <= 1 for y in ys): return 'at most one item out'
    return 'none of these'


def main(tasks, rows):
    T = {}
    for l in Path(tasks).read_text(encoding='utf-8').splitlines():
        t = json.loads(l); T[t['id']] = t
    c = {k: collections.Counter() for k in ('all', 'solved', 'failed', 'failed, more than 1 reference second left')}
    for p in sorted(Path(rows).glob('rows-w*.jsonl')):
        for l in p.read_text(encoding='utf-8').splitlines():
            r = json.loads(l); s = shape(T[r['id']]['cases']); c['all'][s] += 1
            if r.get('fit'): c['solved'][s] += 1
            else:
                c['failed'][s] += 1
                if 1e12 - r['units'] > 1e11: c['failed, more than 1 reference second left'][s] += 1
    print(json.dumps({k: {'total': sum(v.values()), **dict(v.most_common())} for k, v in c.items()}, indent=1))


if __name__ == '__main__': main(*sys.argv[1:])
