"""LESSONS-3 smoke toys (builder's own; NOT development or evaluation material). The custodian's interface:
draw(id, rng) -> [(input, output)] (8 visible); draw_hidden(id, rng, n=32, exclude=()) -> [(input, output, stratum)].
T2 and T3 are built so that the visible cases leave a threshold ambiguous (values 10 to 13 never appear in them), which
the gate's broad cases expose: they exercise the counterexample retry (B). T1 has two procedure pieces under one root,
which exercises the lesson search (A). T4's middle step is a list piece (a map) whose body is a number procedure kept one
step earlier; its root needs that list piece, which runs only if the procedure stays visible (H)."""
import json


def _sq_delta_rev(xs):
    r = xs[::-1]
    return sum(d * d for d in (b - a for a, b in zip(r, r[1:]))) + len(xs)


REFS = {'T1': _sq_delta_rev,
        'T2': lambda xs: sum(e for e in xs if e > 13),
        'T3': lambda xs: len([e for e in xs if e > 13]),
        'T4': lambda xs: sum(d * d + 1 for d in (b - a for a, b in zip(xs, xs[1:])))}


def _visible_list(rng):
    return [rng.choice([rng.randint(-5, 9), rng.randint(14, 25)]) for _ in range(rng.randint(3, 8))]


def _broad_list(rng):
    return [rng.randint(-10, 30) for _ in range(rng.randint(0, 10))]


def _cases(sid, rng, n, gen, exclude=()):
    seen = {json.dumps(x) for x in exclude}; out = []
    for _ in range(100 * n):
        if len(out) >= n:
            break
        x = gen(rng); k = json.dumps(x)
        if k in seen:
            continue
        seen.add(k); out.append((x, REFS[sid](x)))
    return out


def draw(sid, rng):
    return _cases(sid, rng, 8, _visible_list if sid in ('T2', 'T3') else _broad_list)


def draw_hidden(sid, rng, n=32, exclude=()):
    return [(x, y, 'wide') for x, y in _cases(sid, rng, n, _broad_list, exclude)]
