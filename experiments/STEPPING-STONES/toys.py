"""STEPPING-STONES toy concepts (builder's own, for testing the harness only; NOT development or evaluation material).
Same fields as the custodian's format (SPEC-mbx.md): types, generator, reference, regularities, parts, placebo parts,
transfer (chains and non-chains). Witnesses are omitted here (the harness never reads them for solving)."""
from __future__ import annotations


class Undefined(Exception):
    pass


def _lst(rng, lo=-5, hi=20, n=(3, 8)):
    return [rng.randint(lo, hi) for _ in range(rng.randint(*n))]


def gen_list(rng):
    return _lst(rng)


def gen_nonneg(rng):
    return _lst(rng, 0, 20)


def evens(xs):
    return [x for x in xs if x % 2 == 0]


def squares(xs):
    return [x * x for x in xs]


def running_max(xs):
    out, m = [], None
    for x in xs:
        m = x if m is None else max(m, x)
        out.append(m)
    return out


def drop_first(xs):
    return xs[1:]


def reverse(xs):
    return xs[::-1]


def doubled(xs):
    return [2 * x for x in xs]


def task(tid, gen, ref, types=('list', 'list'), regularities=(), form='plain', size=None):
    return {'id': tid, 'gen': gen, 'reference': ref, 'types': {'in': types[0], 'out': types[1]},
            'regularities': list(regularities), 'form': form, 'size': size}


TOYS = [
    {**task('T1', gen_list, lambda xs: sum(squares(evens(xs))), ('list', 'number')), 'group': 'long',
     'parts': [task('T1.p1', gen_list, evens), task('T1.p2', gen_list, squares)],
     'placebo_parts': [task('T1.q1', gen_list, reverse), task('T1.q2', gen_list, doubled)],
     'transfer': [task('T1.c1', gen_list, lambda xs: sum(squares(evens(xs))) + len(xs), ('list', 'number')),
                  task('T1.c2', gen_list, lambda xs: [sum(squares(evens(xs)))], ('list', 'list')),
                  task('T1.n1', gen_list, lambda xs: squares(evens(xs))[::-1]),
                  task('T1.n2', gen_list, lambda xs: max(squares(evens(xs)) or [0]), ('list', 'number'))]},
    {**task('T2', gen_nonneg, lambda xs: [m - x for m, x in zip(running_max(xs), xs)], regularities=('nonneg',)), 'group': 'short-form',
     'parts': [task('T2.p1', gen_nonneg, running_max, regularities=('nonneg',)), task('T2.p2', gen_nonneg, lambda xs: max(xs) if xs else 0, ('list', 'number'), regularities=('nonneg',))],
     'placebo_parts': [task('T2.q1', gen_nonneg, drop_first, regularities=('nonneg',)), task('T2.q2', gen_nonneg, len, ('list', 'number'), regularities=('nonneg',))],
     'transfer': [task('T2.c1', gen_nonneg, lambda xs: sum(m - x for m, x in zip(running_max(xs), xs)), ('list', 'number')),
                  task('T2.c2', gen_nonneg, lambda xs: [m - x for m, x in zip(running_max(xs), xs)][::-1]),
                  task('T2.n1', gen_nonneg, lambda xs: running_max(xs[::-1])),
                  task('T2.n2', gen_nonneg, lambda xs: [m for m in running_max(xs) if m % 2 == 0])]},
]
