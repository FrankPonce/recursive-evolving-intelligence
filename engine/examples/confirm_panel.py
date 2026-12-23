"""Fresh confirmatory deep panel, written 2026-11-30 after development stopped.

Kept outside the `exnihilo` package so search code cannot import it. Oracles are
plain Python with the natural definitions; reference programs only prove each task
is reachable. Do not edit after the protocol hash is recorded; write a new panel.

Limitation: written by the same agent that built the engine, not independently.
"""
import json


def _jsort(xs):
    # The DSL's `sort` orders by JSON text; tasks use the same convention.
    return sorted(xs, key=lambda v: json.dumps(v, sort_keys=True, separators=(',', ':')))


def _uniq(xs):
    out = []
    for x in xs:
        if x not in out: out.append(x)
    return out


TEXTS = ['Moss moss Fern', 'Oak oak OAK Elm elm Ash', 'Lake River lake SEA sea Pond',
         'Kite kite Kite', 'Wind Rain snow RAIN wind Hail Fog', 'Bee Ant Bee ant Wasp']
LISTS = [[10, 20, 30, 20, 45], [11, 22, 33, 44, 11], [12, 15, 18, 30, 12, 15],
         [40, 50, 60, 70, 80, 50], [21, 24], [60, 62, 64, 90, 92, 60, 62, 64, 70],
         [13, 27, 13, 40, 27, 13, 58]]
RECORDS = [[{'x': 300 + j, 'y': j % 2} for j in range(i)] + [{'z': 'q' * i}] for i in range(1, 7)]


def tasks():
    def lw(x): return x.lower().split()
    def lc(x): return list(x.lower())
    def gaps(xs):
        y = _jsort(xs); return [b - a for a, b in zip(y, y[1:])]
    def cells(rs):
        keys = sorted({k for r in rs for k in r})
        return [r.get(k) for k in keys for r in rs]
    def counts(xs):
        c = {}
        for v in xs:
            k = json.dumps(v, separators=(',', ':')); c[k] = c.get(k, 0) + 1
        return [c[k] for k in sorted(c)]
    spec = [
        ('reverse-sorted-distinct-lower-words', 'text', TEXTS, lambda x: _jsort(_uniq(lw(x)))[::-1],
         ['reverse', ['sort', ['unique', ['words', ['lower', ['input']]]]]]),
        ('distinct-lower-char-bigrams', 'text', TEXTS, lambda x: len(_uniq([[a, b] for a, b in zip(lc(x), lc(x)[1:])])),
         ['length', ['unique', ['adjacent', ['chars', ['lower', ['input']]]]]]),
        ('lower-word-multiplicities', 'text', TEXTS, lambda x: counts(lw(x)),
         ['values', ['histogram', ['words', ['lower', ['input']]]]]),
        ('distinct-sorted-neighbour-pairs', 'list', LISTS, lambda x: len(_uniq([[a, b] for a, b in zip(_jsort(x), _jsort(x)[1:])])),
         ['length', ['unique', ['adjacent', ['sort', ['input']]]]]),
        ('distinct-multiplicities', 'list', LISTS, lambda x: len(_uniq(counts(x))),
         ['length', ['unique', ['values', ['histogram', ['input']]]]]),
        ('distinct-gaps-of-distinct-sorted', 'list', LISTS, lambda x: len(_uniq(gaps(_uniq(x)))),
         ['length', ['unique', ['delta', ['sort', ['unique', ['input']]]]]]),
        ('sorted-distinct-cell-values', 'records', RECORDS, lambda rs: _jsort(_uniq(cells(rs))),
         ['sort', ['unique', ['flatten', ['values', ['columns', ['input']]]]]]),
    ]
    return [{'id': name, 'root': root, 'cases': [{'input': v, 'output': f(v)} for v in xs], 'reference': ref}
            for name, root, xs, f, ref in spec]
