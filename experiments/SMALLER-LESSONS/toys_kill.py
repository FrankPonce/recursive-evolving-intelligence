"""SMALLER-LESSONS kill-test toys (builder's own, for testing the harness only; NOT development or evaluation material).
Same interface as the custodian's material: CONCEPTS with witnesses, draw(source_id, rng), draw_hidden(...)."""
from __future__ import annotations

import json


def _lst(rng, lo=-5, hi=20, n=(3, 8)):
    return [rng.randint(lo, hi) for _ in range(rng.randint(*n))]


REFS = {
    'K1': lambda xs: sum(b - a for a, b in zip(xs[::-1], xs[::-1][1:])),           # sum of differences of the reverse
    'K2': lambda xs: [e * e + e for e in xs if e % 2 == 0],                       # x*x + x over the even elements
    # K3: 11 nodes, meant to be out of reach at the smoke's 1 s alone and within reach once its pieces are kept
    'K3': lambda xs: sum(d * d for d in (lambda r: [b - a for a, b in zip(r, r[1:])])(xs[::-1])) + len(xs),
    # K4, K5: positive controls (meant: out of reach directly at 10 s, every step one operator on a kept piece).
    # K4 is list -> list throughout (library path); K5 ends in a list -> number step (procedure path calling pieces).
    'K4': lambda xs: _unique(_scan(_delta(_reverse(_scan(xs))[::2]))),
    'K5': lambda xs: sum(_delta(_reverse(_scan(xs)))[::2]),
}


def _scan(x):
    out, t = [], 0
    for e in x:
        t += e; out.append(t)
    return out


def _delta(x):
    return [b - a for a, b in zip(x, x[1:])]


def _reverse(x):
    return x[::-1]


def _unique(x):
    out = []
    for e in x:
        if e not in out:
            out.append(e)
    return out

CONCEPTS = [
    {'id': 'K1', 'set': 'H1', 'module': 'toys', 'source_id': 'K1',
     'witnesses': [['sum', ['delta', ['reverse', ['input']]]]]},
    {'id': 'K2', 'set': 'H2', 'module': 'toys', 'source_id': 'K2',
     'witnesses': [['h_map', ['add', ['d_mul', ['input'], ['input']], ['input']],
                    ['h_filter', ['equal', ['d_mod', ['input'], ['lit', 2]], ['lit', 0]], ['input']]]]},
    {'id': 'K3', 'set': 'H1', 'module': 'toys', 'source_id': 'K3',
     'witnesses': [['add', ['sum', ['h_map', ['d_mul', ['input'], ['input']], ['delta', ['reverse', ['input']]]]],
                    ['length', ['input']]]]},
    {'id': 'K4', 'set': 'H1', 'module': 'toys', 'source_id': 'K4',
     'witnesses': [['unique', ['d_scan', ['delta', ['d_every2', ['reverse', ['d_scan', ['input']]]]]]]]},
    {'id': 'K5', 'set': 'H2', 'module': 'toys', 'source_id': 'K5',
     'witnesses': [['sum', ['d_every2', ['delta', ['reverse', ['d_scan', ['input']]]]]]]},
]


def _cases(sid, rng, n, exclude=()):
    seen = {json.dumps(x) for x in exclude}; out = []
    for _ in range(50 * n):
        if len(out) >= n:
            break
        x = _lst(rng) if rng.random() < 0.7 else _lst(rng, -30, 60, (0, 12))
        k = json.dumps(x)
        if k in seen:
            continue
        seen.add(k); out.append((x, REFS[sid](x)))
    return out


def draw(sid, rng):
    return _cases(sid, rng, 8)


def draw_hidden(sid, rng, n=32, exclude=()):
    return [(x, y, 'as shown' if i < n // 4 else 'wide') for i, (x, y) in enumerate(_cases(sid, rng, n, exclude))]
