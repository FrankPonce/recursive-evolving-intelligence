"""Expressibility audit in Σ2 (docs/INVENTION_ENGINE.md 72.3): the 16 round-1 failures with no known Σ1 implementation
(71.2: 4 blocked by semantics, 12 by the language), written in Σ2 with general primitives only (no task-specific
operations), checked on all 32 cases. Reports representable / executes, and size, not reachability or discovery.
  python examples/expressibility_audit_s2.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from exnihilo import sigma2 as S  # noqa: E402


def v(n): return ['v', n]
def p(name, *a): return ['prim', name] + list(a)
def lit(x): return ['lit', x]
def fn(ps, body): return ['fn', ps, body]
def let(n, val, body): return ['let', n, val, body]
def iff(c, a, b): return ['if', c, a, b]
def tup(*a): return ['tuple'] + list(a)
def lst(*a): return ['list'] + list(a)
def nth(a, i): return p('nth', a, lit(i) if isinstance(i, int) else i)


X = v('x'); L = p('len', X)


def fold(f, init, xs): return ['fold', f, init, xs]
def rng(n): return ['range', n]
def count_pairs(cond, xs):            # i < j over xs (cond gets names i, j)
    return fold(fn(['c', 'j'], fold(fn(['c2', 'i'], iff(cond, p('add', v('c2'), lit(1)), v('c2'))), v('c'), rng(v('j')))), lit(0), rng(p('len', xs)))


DIGITSUM = S.procedure(1, S.named(nth(['while', fn(['s'], p('gt', nth(v('s'), 0), lit(0))),
                                               fn(['s'], tup(p('fdiv', nth(v('s'), 0), lit(10)), p('add', nth(v('s'), 1), p('mod', nth(v('s'), 0), lit(10))))),
                                               tup(p('abs', v('n')), lit(0)), lit(40)], 1), scope=['n']), 'taught', 'digit sum of |n|')
KEYLE = S.procedure(2, S.named(let('ka', ['call', DIGITSUM, v('a')], let('kb', ['call', DIGITSUM, v('b')],
                     iff(p('lt', v('ka'), v('kb')), lit(True), iff(p('gt', v('ka'), v('kb')), lit(False),
                         iff(p('lt', p('abs', v('a')), p('abs', v('b'))), lit(True), iff(p('gt', p('abs', v('a')), p('abs', v('b'))), lit(False),
                             p('le', v('a'), v('b')))))))), scope=['a', 'b']), 'taught', 'G14 order: digit sum, |v|, v')

PROGRAMS = {
    'G20': iff(p('eq', L, lit(0)), lit([]), ['scan', fn(['a', 'e'], p('max2', v('a'), v('e'))), p('head', X), X]),
    'F27': p('take', X, ['while', fn(['i'], iff(p('lt', v('i'), L), p('ge', nth(X, v('i')), lit(0)), lit(False))),
                         fn(['i'], p('add', v('i'), lit(1))), lit(0), p('add', L, lit(1))]),
    'F28': ['map', fn(['i'], iff(p('gt', v('i'), lit(0)), iff(p('eq', nth(X, v('i')), nth(X, p('sub', v('i'), lit(1)))),
                                                              p('mul', nth(X, v('i')), lit(2)), nth(X, v('i'))), nth(X, v('i')))), rng(L)],
    'E31': iff(p('eq', L, lit(0)), lit(0),
               nth(fold(fn(['s', 'e'], let('c', p('max2', p('add', nth(v('s'), 0), v('e')), v('e')), tup(v('c'), p('max2', nth(v('s'), 1), v('c'))))),
                        tup(p('head', X), p('head', X)), p('tail', X)), 1)),
    'F33': iff(p('lt', L, lit(2)), lit(False),
               let('total', p('sum', X), p('member', lit(True), ['map', fn(['q'], p('eq', p('mul', v('q'), lit(2)), v('total'))),
                                                                p('init', ['scan', fn(['a', 'e'], p('add', v('a'), v('e'))), lit(0), X])]))),
    'F15': let('S', p('cons', lit(0), ['scan', fn(['a', 'e'], p('add', v('a'), v('e'))), lit(0), X]),
               fold(fn(['best', 'i'], fold(fn(['b', 'j'], iff(['and', p('gt', v('j'), v('i')), p('eq', nth(v('S'), v('j')), nth(v('S'), v('i')))],
                                                         p('max2', v('b'), p('sub', v('j'), v('i'))), v('b'))), v('best'), rng(p('len', v('S'))))),
                    lit(0), rng(p('len', v('S'))))),
    'E33': fold(fn(['c', 'k'], fold(fn(['c2', 'j'], fold(fn(['c3', 'i'], iff(p('eq', p('add', nth(X, v('i')), nth(X, v('j'))), nth(X, v('k'))),
                                                                        p('add', v('c3'), lit(1)), v('c3'))), v('c2'), rng(v('j')))), v('c'), rng(v('k')))),
                lit(0), rng(L)),
    'H30': fold(fn(['c', 'k'], fold(fn(['c2', 'j'], fold(fn(['c3', 'i'], iff(['and', p('lt', nth(X, v('i')), nth(X, v('j'))), p('lt', nth(X, v('j')), nth(X, v('k')))],
                                                                        p('add', v('c3'), lit(1)), v('c3'))), v('c2'), rng(v('j')))), v('c'), rng(v('k')))),
                lit(0), rng(L)),
    'G18': let('y', ['map', fn(['e'], p('mod', v('e'), lit(7))), X], count_pairs(p('gt', nth(v('y'), v('i')), nth(v('y'), v('j'))), v('y'))),
    'H09': p('len', ['filter', fn(['e'], iff(p('lt', v('e'), lit(2)), lit(False),
                                             let('d', ['while', fn(['d'], iff(p('le', p('mul', v('d'), v('d')), v('e')), p('ne', p('mod', v('e'), v('d')), lit(0)), lit(False))),
                                                       fn(['d'], p('add', v('d'), lit(1))), lit(2), p('add', v('e'), lit(1))],
                                                 p('gt', p('mul', v('d'), v('d')), v('e'))))), X]),
    'H08': fold(fn(['g', 'e'], nth(['while', fn(['s'], p('ne', nth(v('s'), 1), lit(0))), fn(['s'], tup(nth(v('s'), 1), p('mod', nth(v('s'), 0), nth(v('s'), 1)))),
                                    tup(v('g'), p('abs', v('e'))), lit(200)], 0)), lit(0), X),
    'G14': let('s', fold(fn(['acc', 'w'], let('i', p('len', ['filter', fn(['a'], ['call', KEYLE, v('a'), v('w')]), v('acc')]),
                                            p('concat', p('snoc', p('take', v('acc'), v('i')), v('w')), p('drop', v('acc'), v('i'))))), lit([]), X),
               ['map', fn(['i'], p('sub', nth(v('s'), p('add', v('i'), lit(1))), nth(v('s'), v('i')))), rng(p('sub', p('len', v('s')), lit(1)))]),
    'E09': let('runs', fold(fn(['rs', 'e'], iff(p('eq', p('len', v('rs')), lit(0)), p('snoc', v('rs'), lst(v('e'), lit(1))),
                                              iff(p('eq', nth(p('last', v('rs')), 0), v('e')),
                                                  p('snoc', p('init', v('rs')), lst(v('e'), p('add', nth(p('last', v('rs')), 1), lit(1)))),
                                                  p('snoc', v('rs'), lst(v('e'), lit(1)))))), lit([]), X),
               fold(fn(['acc', 'r'], p('concat', v('acc'), v('r'))), lit([]), v('runs'))),
    'E12': let('st', fold(fn(['s', 'e'], iff(p('eq', v('e'), lit(0)), tup(p('concat', nth(v('s'), 0), p('reverse', nth(v('s'), 1))), lit([])),
                                            tup(nth(v('s'), 0), p('snoc', nth(v('s'), 1), v('e'))))), tup(lit([]), lit([])), X),
               p('concat', nth(v('st'), 0), p('reverse', nth(v('st'), 1)))),
    'G28': nth(fold(fn(['s', 'e'], iff(p('eq', p('len', nth(v('s'), 0)), lit(0)), tup(lit([1]), v('e')),
                                       iff(p('gt', v('e'), nth(v('s'), 1)), tup(p('snoc', p('init', nth(v('s'), 0)), p('add', p('last', nth(v('s'), 0)), lit(1))), v('e')),
                                           tup(p('snoc', nth(v('s'), 0), lit(1)), v('e'))))), tup(lit([]), lit(0)), X), 0),
    'H34': let('final', fold(fn(['st', 'e'],
                                fold(fn(['acc', 'q'], iff(p('member', nth(v('q'), 0), ['map', fn(['r'], nth(v('r'), 0)), v('acc')]),
                                                          ['map', fn(['r'], iff(p('eq', nth(v('r'), 0), nth(v('q'), 0)), lst(nth(v('r'), 0), p('max2', nth(v('r'), 1), nth(v('q'), 1))), v('r'))), v('acc')],
                                                          p('snoc', v('acc'), v('q')))),
                                     lit([]), p('concat', v('st'), ['map', fn(['q'], lst(p('add', nth(v('q'), 0), v('e')), p('add', nth(v('q'), 1), lit(1)))), v('st')]))),
                             lit([[0, 0]]), X),
               nth(p('head', ['filter', fn(['q'], p('eq', nth(v('q'), 0), lit(0))), v('final')]), 1)),
}
# 72.8: the two efficiency cases rewritten with a persistent map and tuple ordering
PROGRAMS['H34m'] = let('final', fold(fn(['st', 'e'], let('ks', p('mkeys', v('st')), let('vs', p('mvalues', v('st')),
                         fold(fn(['acc', 'i'], let('key', p('add', nth(v('ks'), v('i')), v('e')),
                                                    p('mput', v('acc'), v('key'), p('max2', p('mget', v('acc'), v('key'), lit(-1)), p('add', nth(v('vs'), v('i')), lit(1)))))),
                              v('st'), rng(p('len', v('ks'))))))),
                       p('mput', p('mempty'), lit(0), lit(0)), X),
                   p('mget', v('final'), lit(0), lit(0)))
PROGRAMS['G14d'] = let('s', ['map', fn(['t'], nth(v('t'), 2)), p('sort', ['map', fn(['w'], tup(['call', DIGITSUM, v('w')], p('abs', v('w')), v('w'))), X])],
                       ['map', fn(['i'], p('sub', nth(v('s'), p('add', v('i'), lit(1))), nth(v('s'), v('i')))), rng(p('sub', p('len', v('s')), lit(1)))])
TASK = {'H34m': 'H34', 'G14d': 'G14'}
CLASS = {'G20': 'semantics', 'F27': 'semantics', 'F28': 'semantics', 'E31': 'semantics'}


def main():
    out = {}; ok_all = 0
    for tid, prog in PROGRAMS.items():
        q = S.named(prog); t = json.loads((ROOT / 'data' / 'ext2-round1' / 'evaluation' / f'{TASK.get(tid, tid)}.json').read_text())
        ok, errs = 0, {}
        for c in t['visible'] + t['hidden']:
            try: ok += json.dumps(S.run(q, c['input'])) == json.dumps(c['output'])
            except (S.Invalid, S.Undefined, S.Exhausted) as e: errs[type(e).__name__] = errs.get(type(e).__name__, 0) + 1
        out[tid] = {'was': CLASS.get(tid, 'language'), 'fits': ok, 'of': 32, 'errors': errs, 'nodes': S.nodes(q), 'program': q}
        ok_all += ok == 32
        print(f"{tid} (was {CLASS.get(tid, 'language'):9s}) {ok:2d}/32  nodes {S.nodes(q):3d}  {errs or ''}")
    print(f'representable and correct on all 32 cases: {ok_all} of {len(PROGRAMS)}')
    (ROOT / 'results' / 'expressibility-audit-s2-2026-12-07.json').write_text(json.dumps({'procedures': S.procedures(), 'tasks': out}, indent=1))


if __name__ == '__main__':
    main()
