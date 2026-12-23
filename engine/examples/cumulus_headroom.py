"""CUMULUS oracle-library headroom check (docs/INVENTION_ENGINE.md 73.3; Astra: establish headroom before the experiment).

Can suitable callable procedures make compositions reachable that the same structured synthesizer cannot reach alone?
Arms (same synthesizer, same budget): none | oracle (taught helpers the tasks are built from) | irrelevant (size- and
loop-matched taught helpers unrelated to the tasks). Development material, written by Claude: this checks headroom, it
is not the experiment (which needs independently authored evaluation material and acquired libraries).
  python examples/cumulus_headroom.py [--seconds 20]
"""
import argparse
import json
import random
import sys
import time
from math import gcd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from exnihilo import sigma2 as S, sigma2_acquire as A, sigma2_synth as Y  # noqa: E402


def v(n): return ['v', n]
def p(name, *a): return ['prim', name] + list(a)
def lit(x): return ['lit', x]
def fn(ps, body): return ['fn', ps, body]
def tup(*a): return ['tuple'] + list(a)
def nth(a, i): return p('nth', a, lit(i))


def proc(params, body, note):
    return S.procedure(len(params), S.named(body, scope=params), 'taught', note)


def helpers():
    W = lambda c, f, init, cap: ['while', c, f, init, cap]
    ds = proc(['n'], nth(W(fn(['s'], p('gt', nth(v('s'), 0), lit(0))), fn(['s'], tup(p('fdiv', nth(v('s'), 0), lit(10)), p('add', nth(v('s'), 1), p('mod', nth(v('s'), 0), lit(10))))),
                           tup(p('abs', v('n')), lit(0)), lit(40)), 1), 'digit sum of |n|')
    prime = proc(['n'], ['if', p('lt', v('n'), lit(2)), lit(False),
                         p('gt', p('mul', v('d'), v('d')), v('n'))] if False else
                 ['if', p('lt', v('n'), lit(2)), lit(False),
                  ['let', 'd', W(fn(['d'], ['if', p('le', p('mul', v('d'), v('d')), v('n')), p('ne', p('mod', v('n'), v('d')), lit(0)), lit(False)]),
                                 fn(['d'], p('add', v('d'), lit(1))), lit(2), p('add', p('abs', v('n')), lit(2))),
                   p('gt', p('mul', v('d'), v('d')), v('n'))]], 'is prime')
    g = proc(['a', 'b'], nth(W(fn(['s'], p('ne', nth(v('s'), 1), lit(0))), fn(['s'], tup(nth(v('s'), 1), p('mod', nth(v('s'), 0), nth(v('s'), 1)))),
                               tup(p('abs', v('a')), p('abs', v('b'))), lit(200)), 0), 'gcd')
    sq = proc(['x'], p('mul', v('x'), v('x')), 'square')
    collatz = proc(['n'], nth(W(fn(['s'], p('gt', nth(v('s'), 0), lit(1))), fn(['s'], tup(['if', p('eq', p('mod', nth(v('s'), 0), lit(2)), lit(0)),
                                                                                         p('fdiv', nth(v('s'), 0), lit(2)), p('add', p('mul', nth(v('s'), 0), lit(3)), lit(1))],
                                                                                    p('add', nth(v('s'), 1), lit(1)))),
                                 tup(p('add', p('abs', v('n')), lit(1)), lit(0)), lit(500)), 1), 'collatz steps')
    rev = proc(['n'], nth(W(fn(['s'], p('gt', nth(v('s'), 0), lit(0))), fn(['s'], tup(p('fdiv', nth(v('s'), 0), lit(10)), p('add', p('mul', nth(v('s'), 1), lit(10)), p('mod', nth(v('s'), 0), lit(10))))),
                            tup(p('abs', v('n')), lit(0)), lit(40)), 1), 'reverse digits')
    tri = proc(['n'], p('fdiv', p('mul', v('n'), p('add', v('n'), lit(1))), lit(2)), 'triangle number')
    big = proc(['a', 'b'], p('max2', p('abs', v('a')), p('abs', v('b'))), 'larger magnitude')
    return {'oracle': [ds, prime, g, sq], 'irrelevant': [collatz, rev, tri, big]}


def is_prime(n): return n >= 2 and all(n % d for d in range(2, int(n ** 0.5) + 1))
def dsum(n): return sum(int(c) for c in str(abs(n)))
def runs_gcd(x):
    out, a = [], 0
    for e in x: a = gcd(a, e); out.append(a)
    return out


TASKS = {
    'count primes': lambda x: sum(1 for e in x if is_prime(e)),
    'sum of digit sums': lambda x: sum(dsum(e) for e in x),
    'keep even digit sums': lambda x: [e for e in x if dsum(e) % 2 == 0],
    'max digit sum': lambda x: max([dsum(e) for e in x]) if x else None,
    'squares of primes': lambda x: [e * e for e in x if is_prime(e)],
    'coprime with first (closure)': lambda x: sum(1 for e in x if gcd(e, x[0]) == 1) if x else None,
    'running gcd': runs_gcd,
    'any prime': lambda x: any(is_prime(e) for e in x),
    'digit sums of squares': lambda x: [dsum(e * e) for e in x],
    'primes among digit sums': lambda x: sum(1 for e in x if is_prime(dsum(e))),
}


def cases(f, rng, n, nonempty):
    out = []
    while len(out) < n:
        x = [rng.randint(-20, 99) for _ in range(rng.randint(1 if nonempty else 0, 7))]
        y = f(x)
        if y is not None: out.append({'input': x, 'output': y})
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--seconds', type=float, default=20); a = ap.parse_args()
    libs = helpers(); rng = random.Random(7303); rows = []
    for name, f in TASKS.items():
        ne = name in ('max digit sum', 'coprime with first (closure)')
        vis, hid = cases(f, rng, 10, ne), cases(f, rng, 20, ne)
        row = {'task': name}
        for arm in ('none', 'oracle', 'irrelevant'):
            lib = [] if arm == 'none' else libs[arm]
            t0 = time.process_time(); q, st = Y.synthesize(vis, seconds=a.seconds, library=lib); cpu = time.process_time() - t0
            ok = q is not None and all(Y._safe_run(q, c['input']) == c['output'] for c in hid)
            row[arm] = {'hidden_ok': ok, 'found': q is not None, 'size': st.get('size'), 'cpu_s': round(cpu, 2), 'candidates': st['candidates'],
                        'use': A.uses(q, set(lib)) if q else None, 'program': q}
        rows.append(row)
        print(f"{name:30s} " + '  '.join(f"{arm}: {'OK ' if row[arm]['hidden_ok'] else ('fit' if row[arm]['found'] else '-  ')} {row[arm]['cpu_s']:5.1f}s" for arm in ('none', 'oracle', 'irrelevant')))
    summ = {arm: {'hidden_ok': sum(r[arm]['hidden_ok'] for r in rows), 'false_fits': sum(r[arm]['found'] and not r[arm]['hidden_ok'] for r in rows),
                  'cpu_s': round(sum(r[arm]['cpu_s'] for r in rows), 1), 'composition_uses': sum(r[arm]['use'] == 'composition' for r in rows)}
            for arm in ('none', 'oracle', 'irrelevant')}
    print(json.dumps(summ, indent=1))
    (ROOT / 'results' / 'cumulus-headroom-2026-12-07.json').write_text(json.dumps({'summary': summ, 'rows': rows, 'seconds': a.seconds}, indent=1))


if __name__ == '__main__':
    main()
