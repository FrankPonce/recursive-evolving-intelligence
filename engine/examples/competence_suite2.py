"""Compositional-competence suite v2 (docs/INVENTION_ENGINE.md 70.1): conditional and stateful computation, the families
REI trails Qwen on in EXT-2 (developed here, never on EXT-2's material).

Same method as examples/competence_suite.py: random compositions over an independent Python library, each REI
translation verified against its Python reference; a task is kept only if its REI program reproduces all 32 cases.
New primitives:
  conditional element rules  F1(x) if P(x) else F2(x)            -> d_ifn(P, F1, F2)
  stateful steps              prefix sums, running max/min, sums reset at zero, running count of a predicate,
                              running sum of a conditional rule   -> e_scan0 / e_scan2h bodies
Shapes mix them with the v1 steps (map, filter, sort, reverse, ...) and aggregates.

  python examples/competence_suite2.py SEED [--per 20] [--out data/competence2]
Shaping seed 6910 (development), judging seed 6911 (not run or inspected task by task before mechanisms are fixed).
"""
import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import competence_suite as C  # noqa: E402
from exnihilo import positional, pulsar  # noqa: E402
from exnihilo.cosmos import dump, execute  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
import memory_m3 as M3  # noqa: E402

X, k, sub = C.X, C.k, C.sub
A, E = ['d_head', X], ['d_last', X]                       # scan0 body input [acc, x]
S0, XE = ['d_head', X], ['d_last', X]                     # scan2h body input [s0, s1, x]


def rand_cond(rng):
    """F1(x) if P(x) else F2(x), with F1 != F2."""
    pn, p, pb = rng.choice(C.PREDS); (an, a, ab), (bn, b, bb) = rng.sample(C.FUNS + [('x', lambda v: v, X)], 2)
    return f'({an} if {pn} else {bn})', (lambda p, a, b: lambda v: a(v) if p(v) else b(v))(p, a, b), ['d_ifn', pb, ab, bb]


def _scan(step, init=0):
    def f(x):
        acc, out = init, []
        for v in x: acc = step(acc, v); out.append(acc)
        return out
    return f


def _running(op):
    def f(x):
        out, m = [], None
        for v in x: m = v if m is None else op(m, v); out.append(m)
        return out
    return f


def rand_state(rng):
    r = rng.random()
    if r < 0.2: return 'prefix sums', _scan(lambda s, v: s + v), lambda a: ['e_scan0', ['add', A, E], a]
    if r < 0.35: return 'running max', _running(max), lambda a: ['e_scan2h', ['pair', ['d_max', ['pair', S0, XE]], XE], a]
    if r < 0.5: return 'running min', _running(min), lambda a: ['e_scan2h', ['pair', ['d_min', ['pair', S0, XE]], XE], a]
    if r < 0.65: return 'sum reset at zero', _scan(lambda s, v: max(s + v, 0)), lambda a: ['e_scan0', ['d_max', ['pair', ['add', A, E], ['d_k0', X]]], a]
    if r < 0.82:
        pn, p, pb = rng.choice(C.PREDS)
        return f'running count({pn})', _scan((lambda p: lambda s, v: s + (1 if p(v) else 0))(p)), \
            (lambda pb: lambda a: ['e_scan0', ['add', A, ['d_ifn', sub(pb, E), ['d_k1', X], ['d_k0', X]]], a])(pb)
    fn, f, fb = rng.choice(C.FUNS)
    return f'running sum({fn})', _scan((lambda f: lambda s, v: s + f(v))(f)), (lambda fb: lambda a: ['e_scan0', ['add', A, sub(fb, E)], a])(fb)


def rand_step2(rng, kind):
    if kind == 'cond':
        n, f, b = rand_cond(rng); return f'map{n}', (lambda f: lambda x: [f(v) for v in x])(f), (lambda b: lambda a: ['h_map', b, a])(b)
    if kind == 'state': return rand_state(rng)
    return C.rand_step(rng, 1)


SHAPES2 = [('cond',), ('state',), ('cond', 'final'), ('state', 'final'), ('v1', 'cond'), ('cond', 'v1'), ('v1', 'state'),
           ('state', 'v1'), ('cond', 'state'), ('v1', 'cond', 'final')]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('seed', type=int); ap.add_argument('--per', type=int, default=20)
    ap.add_argument('--out', default=str(ROOT / 'data' / 'competence2')); a = ap.parse_args()
    rng = random.Random(a.seed); out = Path(a.out) / str(a.seed); (out / 'tasks').mkdir(parents=True, exist_ok=True)
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).fork(); meta, rej, seen = {}, {'untranslatable': 0, 'degenerate': 0, 'duplicate': 0}, set()
    with M3.ctx(g), positional.installed():
        for shape in SHAPES2:
            made, tries = 0, 0
            while made < a.per and tries < a.per * 60:
                tries += 1; names, py, rei = [], (lambda x: x), X
                for part in shape:
                    if part == 'final': n, f, w = rng.choice(C.FINALS)
                    else: n, f, w = rand_step2(rng, part)
                    names.append(n); py = (lambda f, g: lambda x: f(g(x)))(f, py); rei = w(rei)
                xs = C.inputs(rng, 32)
                try: cases = [{'input': x, 'output': py(list(x))} for x in xs]
                except Exception: rej['degenerate'] += 1; continue
                outs = [dump(c['output']) for c in cases]
                if len(set(outs[:8])) < 3 or any(isinstance(c['output'], int) and abs(c['output']) > 10 ** 9 for c in cases): rej['degenerate'] += 1; continue
                if dump(outs) in seen: rej['duplicate'] += 1; continue
                try: ok = all(dump(execute(rei, list(c['input']), {})) == dump(c['output']) for c in cases)
                except Exception: ok = False
                if not ok: rej['untranslatable'] += 1; continue
                seen.add(dump(outs)); tid = f'd{a.seed % 100:02d}_{len(meta):03d}'
                (out / 'tasks' / f'{tid}.json').write_text(json.dumps({'id': tid, 'visible': cases[:8], 'hidden': cases[8:]}))
                meta[tid] = {'shape': '+'.join(shape), 'python': ' -> '.join(names), 'rei_program': rei, 'rei_size': C.size(rei)}; made += 1
    (out / 'meta.json').write_text(json.dumps({'seed': a.seed, 'rejected': rej, 'tasks': meta}, indent=1))
    from collections import Counter
    print(json.dumps({'tasks': len(meta), 'rejected': rej, 'by_shape': Counter(m['shape'] for m in meta.values())}))


if __name__ == '__main__':
    main()
