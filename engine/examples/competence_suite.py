"""Compositional-competence suite (docs/INVENTION_ENGINE.md 69.8; Astra: "measure where discovery collapses").

Random compositions over an independent Python primitive library, stratified by the size of their REI translation.
References are plain Python (never REI's kernel). Each primitive's REI translation is verified against its Python
reference on random inputs before use; a translated task is kept only if the REI program reproduces every example.
Runners see only id, visible and hidden; structure and programs go to a separate meta file.

  python examples/competence_suite.py SEED [--per 30] [--out data/competence]
Shaping seed 6908 (development), judging seed 6909 (never inspected task by task before mechanisms are fixed).
"""
import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import cosmos, positional, pulsar  # noqa: E402
from exnihilo.cosmos import dump, execute  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
import memory_m3 as M3  # noqa: E402

X = ['input']; H, L = ['d_head', X], ['d_last', X]


def k(n): return [f'd_k{n}', X]


def sub(body, arg):
    """Replace the bare input inside an element body by arg (body composition)."""
    if body == X: return arg
    return [body[0]] + [sub(c, arg) for c in body[1:]]


# element functions: (name, python, REI body)
FUNS = [(f'x+{n}', (lambda n: lambda v: v + n)(n), ['add', X, k(n)]) for n in (1, 2, 3)] + \
       [(f'x*{n}', (lambda n: lambda v: v * n)(n), ['d_mul', X, k(n)]) for n in (2, 3)] + \
       [('x*x', lambda v: v * v, ['d_mul', X, X]), ('-x', lambda v: -v, ['subtract', k(0), X]), ('abs', abs, ['abs', X]),
        ('max(x,0)', lambda v: max(v, 0), ['d_max', ['pair', X, k(0)]]), ('x-1', lambda v: v - 1, ['subtract', X, k(1)])] + \
       [(f'x mod {n}', (lambda n: lambda v: v % n)(n), ['d_mod', X, k(n)]) for n in (2, 3)] + \
       [(f'x div {n}', (lambda n: lambda v: v // n)(n), ['d_floor', ['d_div', X, k(n)]]) for n in (2, 3)]
PREDS = [('even', lambda v: v % 2 == 0, ['d_even', X]), ('odd', lambda v: v % 2 != 0, ['d_even', ['add', X, k(1)]])] + \
        [(f'x>{n}', (lambda n: lambda v: v > n)(n), ['d_gt', X, k(n)]) for n in (0, 2, 5)] + \
        [(f'x<{n}', (lambda n: lambda v: v < n)(n), ['d_gt', k(n), X]) for n in (0, 3)]


def _pref(x):
    out, s = [], 0
    for v in x: s += v; out.append(s)
    return out


def _uniq(x):
    out = []
    for v in x:
        if v not in out: out.append(v)
    return out


def _prod(x):
    p = 1
    for v in x: p *= v
    return p


# list -> list steps: (name, python, REI wrapper taking the REI program of the argument)
LSTEPS = [('reverse', lambda x: x[::-1], lambda a: ['reverse', a]), ('sort', sorted, lambda a: ['d_nsort', a]),
          ('unique', _uniq, lambda a: ['unique', a]), ('tail', lambda x: x[1:], lambda a: ['d_tail', a]),
          ('init', lambda x: x[:-1], lambda a: ['d_init', a]), ('prefix sums', _pref, lambda a: ['e_scan0', ['add', H, L], a]),
          ('differences', lambda x: [b - a for a, b in zip(x, x[1:])], lambda a: ['delta', a])]
# list -> number finals
FINALS = [('sum', sum, lambda a: ['sum', a]), ('length', len, lambda a: ['length', a]), ('max', max, lambda a: ['d_max', a]),
          ('min', min, lambda a: ['d_min', a]), ('product', _prod, lambda a: ['d_product', a]), ('first', lambda x: x[0], lambda a: ['d_head', a]),
          ('last', lambda x: x[-1], lambda a: ['d_last', a])]


def rand_fun(rng, depth):
    names, py, body = [], (lambda v: v), X
    for _ in range(depth):
        n, f, b = rng.choice(FUNS); names.append(n); py = (lambda f, g: lambda v: f(g(v)))(f, py); body = sub(b, body)
    return ' then '.join(names), py, body


def rand_step(rng, body_depth):
    """One list->list step; map/filter get bodies of the given depth."""
    r = rng.random()
    if r < 0.35:
        n, f, b = rand_fun(rng, body_depth); return f'map({n})', (lambda f: lambda x: [f(v) for v in x])(f), (lambda b: lambda a: ['h_map', b, a])(b)
    if r < 0.6:
        n, p, b = rng.choice(PREDS)
        if body_depth > 1:
            fn, f, fb = rand_fun(rng, body_depth - 1); n = f'{fn} then {n}'; p = (lambda p, f: lambda v: p(f(v)))(p, f); b = sub(b, fb)
        return f'filter({n})', (lambda p: lambda x: [v for v in x if p(v)])(p), (lambda b: lambda a: ['h_filter', b, a])(b)
    return rng.choice(LSTEPS)


def rand_program(rng, steps, body_depth, final):
    names, py, rei = [], (lambda x: x), X
    for _ in range(steps):
        n, f, w = rand_step(rng, body_depth); names.append(n); py = (lambda f, g: lambda x: f(g(x)))(f, py); rei = w(rei)
    if final:
        n, f, w = rng.choice(FINALS); names.append(n); py = (lambda f, g: lambda x: f(g(x)))(f, py); rei = w(rei)
    return ' -> '.join(names) or 'identity', py, rei


def inputs(rng, n):
    out, seen = [], set()
    while len(out) < n:
        x = [rng.randint(-20, 20) for _ in range(rng.randint(1, 8))]
        if dump(x) not in seen: seen.add(dump(x)); out.append(x)
    return out


def size(p): return 1 + sum(size(c) for c in p[1:]) if isinstance(p, list) and p and isinstance(p[0], str) else 0


SHAPES = [(1, 1, False), (0, 1, True), (1, 1, True), (2, 1, False), (1, 2, False), (2, 1, True), (1, 2, True), (2, 2, True), (3, 1, True), (3, 2, True)]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('seed', type=int); ap.add_argument('--per', type=int, default=24)
    ap.add_argument('--out', default=str(ROOT / 'data' / 'competence')); a = ap.parse_args()
    rng = random.Random(a.seed); out = Path(a.out) / str(a.seed); (out / 'tasks').mkdir(parents=True, exist_ok=True)
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).fork(); meta, rejected = {}, {'untranslatable': 0, 'degenerate': 0, 'duplicate': 0}
    seen = set()
    with M3.ctx(g), positional.installed():
        for steps, bd, final in SHAPES:
            made, tries = 0, 0
            while made < a.per and tries < a.per * 40:
                tries += 1; desc, py, rei = rand_program(rng, steps, bd, final)
                xs = inputs(rng, 32); cases = []
                try: cases = [{'input': x, 'output': py(list(x))} for x in xs]
                except Exception: rejected['degenerate'] += 1; continue
                outs = [dump(c['output']) for c in cases]
                if len(set(outs[:8])) < 3 or any(isinstance(c['output'], int) and abs(c['output']) > 10 ** 9 for c in cases):
                    rejected['degenerate'] += 1; continue
                sig = dump(outs)
                if sig in seen: rejected['duplicate'] += 1; continue
                try: ok = all(dump(execute(rei, list(c['input']), {})) == dump(c['output']) for c in cases)
                except Exception: ok = False
                if not ok: rejected['untranslatable'] += 1; continue
                seen.add(sig); tid = f'c{a.seed % 100:02d}_{len(meta):03d}'
                (out / 'tasks' / f'{tid}.json').write_text(json.dumps({'id': tid, 'visible': cases[:8], 'hidden': cases[8:]}))
                meta[tid] = {'structure': {'steps': steps, 'body_depth': bd, 'final': final}, 'python': desc, 'rei_program': rei, 'rei_size': size(rei)}
                made += 1
    (out / 'meta.json').write_text(json.dumps({'seed': a.seed, 'rejected': rejected, 'tasks': meta}, indent=1))
    bysize = {}
    for m in meta.values(): bysize[m['rei_size']] = bysize.get(m['rei_size'], 0) + 1
    print(json.dumps({'tasks': len(meta), 'rejected': rejected, 'by_rei_size': dict(sorted(bysize.items()))}))


if __name__ == '__main__':
    main()
