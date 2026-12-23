"""Sealed deep panel for the delayed-credit confirmation (written 2026-12-01).

Never used during development. Kept outside the `exnihilo` package so search code
cannot import it. Do not edit after the protocol hash is frozen; write a new panel.
Limitation: written by the same agent that built the engine, not independently.
"""
import json


def _jsort(xs):
    return sorted(xs, key=lambda v: json.dumps(v, sort_keys=True, separators=(',', ':')))


def _uniq(xs):
    out = []
    for x in xs:
        if x not in out: out.append(x)
    return out


def _counts(xs):
    c = {}
    for v in xs:
        k = json.dumps(v, separators=(',', ':')); c[k] = c.get(k, 0) + 1
    return [c[k] for k in sorted(c)]


TEXTS = ['Cobalt cobalt Zinc tin TIN Tin', 'Opal Jade opal Ruby', 'Gold gold GOLD silver Silver lead',
         'Quartz', 'Iron Nickel iron Copper copper COPPER Brass', 'Amber Onyx amber onyx Topaz Pearl',
         'Mica mica']
LISTS = [[17, 25, 33, 41, 17], [52, 58, 70, 52, 88, 94], [36, 39, 45, 54, 66], [71, 72, 74, 77, 81, 86],
         [90, 30, 60, 90, 30], [23, 47, 23, 71, 95, 47, 19], [64, 65]]
RECORDS = [[{'m': 700 + j, 'n': (i + j) % 3} for j in range(i)] + [{'o': 'w' * i, 'n': i % 2}] for i in range(1, 7)]


def tasks():
    def lw(x): return x.lower().split()
    def lc(x): return list(x.lower())
    def gaps(xs):
        y = _jsort(xs); return [b - a for a, b in zip(y, y[1:])]
    def cells(rs):
        keys = sorted({k for r in rs for k in r})
        return [r.get(k) for k in keys for r in rs]
    spec = [
        ('lower-char-multiplicity-profile', 'text', TEXTS, lambda x: _counts(lc(x)),
         ['values', ['histogram', ['chars', ['lower', ['input']]]]]),
        ('distinct-lower-word-bigrams', 'text', TEXTS, lambda x: len(_uniq([[a, b] for a, b in zip(lw(x), lw(x)[1:])])),
         ['length', ['unique', ['adjacent', ['words', ['lower', ['input']]]]]]),
        ('sorted-lower-word-multiplicities', 'text', TEXTS, lambda x: _jsort(_counts(lw(x))),
         ['sort', ['values', ['histogram', ['words', ['lower', ['input']]]]]]),
        ('distinct-lower-char-multiplicities', 'text', TEXTS, lambda x: len(_uniq(_counts(lc(x)))),
         ['length', ['unique', ['values', ['histogram', ['chars', ['lower', ['input']]]]]]]),
        ('reverse-sorted-distinct-gaps', 'list', LISTS, lambda x: _jsort(_uniq(gaps(x)))[::-1],
         ['reverse', ['sort', ['unique', ['delta', ['sort', ['input']]]]]]),
        ('distinct-gap-pairs', 'list', LISTS, lambda x: len(_uniq([[a, b] for a, b in zip(gaps(x), gaps(x)[1:])])),
         ['length', ['unique', ['adjacent', ['delta', ['sort', ['input']]]]]]),
        ('distinct-cell-encodings', 'records', RECORDS,
         lambda rs: sorted({json.dumps(v, separators=(',', ':')) for v in cells(rs)}),
         ['keys', ['histogram', ['flatten', ['values', ['columns', ['input']]]]]]),
    ]
    return [{'id': name, 'root': root, 'cases': [{'input': v, 'output': f(v)} for v in xs], 'reference': ref}
            for name, root, xs, f, ref in spec]
