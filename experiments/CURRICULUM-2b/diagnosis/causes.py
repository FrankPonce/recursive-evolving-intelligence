"""CURRICULUM-2b diagnosis, after the run (PLAN.md section 6; the 48 problems are development material and now seen).

    python -I causes.py LEARNED-INVENTED.json     writes causes.json: every missed direct and twist problem with its cause and a program
                                                  checked on all 31 cases, and what the lost compositions would have cost
"""
import copy
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'native' / 'rei_native' / 'target' / 'pyimport')]
from rei import engine, backend  # noqa: E402,F401
from rei import lang_str, relevant, seqtypes as ST, solver, taught, work as W  # noqa: E402
from exnihilo import cosmos  # noqa: E402

I = ['input']
k = lambda n: [f'd_k{n}', I]  # noqa: E731
a = lambda i, t: [f'd_a{i}{t}', I]  # noqa: E731


def swap(p, old, new):
    """p with every subtree `old` replaced by `new`, and how many were."""
    if p == old: return copy.deepcopy(new), 1
    n, out = 0, [p[0]]
    for c in p[1:]:
        q, m = swap(c, old, new); out.append(q); n += m
    return out, n


def main():
    S = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')); N = S['names']
    P = {d['id']: d for d in map(json.loads, (HERE.parent / 'problems.jsonl').read_text(encoding='utf-8').splitlines())}
    backend.apply('native3'); solver.warm_process(1.0)
    rei = solver.Rei(mode='single-shot'); taught.load_state(rei, S['procedures'])
    call = lambda t, arg: [N[t], arg]  # noqa: E731

    def right(f, d):
        good = 0
        for c in d['visible'] + d['hidden']:
            try: good += cosmos.dump(f(c['input'])) == cosmos.dump(c['output'])
            except taught.ERR: pass
        return good

    # three procedures were learned wrong (they pass every worked case): copies set right by hand, used only to test the claims below
    x1, x0 = a(1, 'n'), a(0, 'n'); mid = ['d_a1n', ['d_a1l', ['d_a0l', I]]]; hi = ['d_a0n', ['d_a1l', ['d_a0l', I]]]; st = ['d_a0l', ['d_a0l', I]]; i2 = a(2, 'n')
    gap = ['abs', x1]; far = ['abs', ['subtract', x1, ['d_a1n', ['d_a0l', I]]]]
    repairs = {'alternating-gap': [('v1', ['d_gt', k(7), gap], ['d_gt', ['add', k(5), k(1)], far]), ('v2', ['equal', i2, k(1)], ['equal', ['d_mod', i2, k(2)], k(1)])],
               'evens-then-odds': [(h, ['subtract', k(0), k(1)], ['subtract', k(0), ['d_mul', k(9), ['d_mul', k(9), k(9)]]]) for h in ('v2', 'v3')],
               'floor-root': [('h2u2', ['add', i2, ['d_fdiv', hi, k(2)]], ['d_fdiv', ['add', mid, hi], k(2)])]}

    def edit(t, edits, base=None):
        r = copy.deepcopy(base or S['procedures'][N[t]]); cnt = 0
        for h, old, new in edits:
            q, m = swap(r['helpers'][f'{N[t]}_{h}']['program'], old, new); assert m, (t, h)
            r['helpers'][f'{N[t]}_{h}']['program'] = q; cnt += m
        return r, cnt
    fixed_as_learned = lambda t: fixed.get(t)  # noqa: E731
    typed = lambda d: {'cases': d['visible'], 'types': {'scheme': ST.SCHEME, **d['types']}}  # noqa: E731
    exact = dict(S['names']); fixed = {}
    for t, e in repairs.items():
        rec, _ = edit(t, e); rec = {x: v for x, v in rec.items()}; fixed[t] = rec
        exact[t] = taught.store(rei, rec)

    # (b) a call with steps around it
    low = call('smaller-of-each', I)
    around = {
        'p-002': ('the largest item, 0 for an empty list', ['d_max', ['d_ifl', ['d_gt', ['length', low], k(0)], low, ['d_single', k(0)]]]),
        'p-011': ('add 1', ['add', call('floor-root', I), k(1)]),
        'p-013': ('remainder by 10', ['d_mod', call('stair-ways', I), ['add', k(5), k(5)]]),
        'p-006': ('put the start place in front of the moves; 0 for the second argument', call('walk-top', ['pair', ['d_cons', a(1, 'n'), a(0, 'l')], k(0)])),
        'p-009': ('drop repeated items', ['unique', call('evens-then-odds', I)]),
        'p-026': ('append what is left of the longer list', ['concat', low, ['concat', ['d_drop', a(0, 'l'), ['length', a(1, 'l')]], ['d_drop', a(1, 'l'), ['length', a(0, 'l')]]]]),
        'p-045': ('the bare call', call('far-from-mean', I)),
    }
    # (a) the same procedure with its body changed: [(helper suffix, old subtree, new subtree)]
    inside = {
        'p-005': ('halving-steps', 'divide by 3', [('v1', k(2), k(3))]),
        'p-015': ('alternating-gap', 'the test turned round', [('v1', ['d_gt', ['add', k(5), k(1)], far], ['d_gt', far, k(5)])]),
        'p-029': ('far-from-mean', 'stop before the last step (the count)', [('v4', ['length', a(0, 'l')], a(0, 'l'))]),
        'p-032': ('stair-ways', 'three starting values; add the last one and the third from the end',
                  [('v1', ['pair', k(1), k(1)], ['d_cons', k(1), ['pair', k(1), k(1)]]),
                   ('v1', ['sum', ['d_drop', st, i2]], ['add', ['d_nth', st, i2], ['d_last', st]])]),
        'p-034': ('clamped-walk', 'an upper bound of 10', [('h1loop', ['d_max', ['pair', k(0), ['add', ['d_a0n', ['d_a0l', I]], ['d_nth', ['d_a0l', ['d_a1l', I]], i2]]]],
                  ['d_min', ['pair', ['add', k(5), k(5)], ['d_max', ['pair', k(0), ['add', ['d_a0n', ['d_a0l', I]], ['d_nth', ['d_a0l', ['d_a1l', I]], i2]]]]]])]),
        'p-039': ('take-turns', 'two items from the first list each turn',
                  [('h2loop', ['d_take', ['d_drop', ['d_a0l', ['d_a1l', I]], i2], k(1)], ['d_take', ['d_drop', ['d_a0l', ['d_a1l', I]], ['add', i2, i2]], k(2)])]),
        'p-044': ('floor-root', 'cube instead of square (one rule, used in three places)', [(h, ['d_mul', mid, mid], ['d_mul', mid, ['d_mul', mid, mid]]) for h in ('h2loop', 'h2u1', 'h2u2')]),
        'p-046': ('weighted-places', 'add instead of multiply', [('v1', ['d_mul', x1, i2], ['add', x1, i2])]),
    }
    # the other missed compositions: the program that would answer, with every procedure exact
    E = lambda t, arg: [exact[t], arg]  # noqa: E731
    A0, A1 = a(0, 'l'), a(1, 'l'); merge = E('evens-then-odds', ['pair', A0, A1])
    comps = {
        'p-003': ('calls', E('halving-steps', ['pair', E('alternating-gap', ['pair', A0, a(1, 'n')]), a(2, 'n')])),
        'p-004': ('calls', E('alternating-gap', ['pair', merge, a(2, 'n')])),
        'p-007': ('calls', E('alternating-gap', ['pair', E('clamped-walk', A0), a(1, 'n')])),
        'p-023': ('calls', E('floor-root', E('walk-top', I))),
        'p-027': ('calls', E('weighted-places', merge)),
        'p-001': ('a step between the calls (second item of every pair)', E('clamped-walk', ['d_every2', ['d_tail', ['flatten', E('weighted-places', I)]]])),
        'p-010': ('a call on every item', E('take-turns', ['pair', I, ['h_map', E('floor-root', I), I]])),
        'p-036': ('a call on every item', E('weighted-places', ['h_map', E('halving-steps', ['pair', I, k(1)]), I])),
        'p-047': ('a call on every place', E('smaller-of-each', ['pair', I, ['e_mapi', E('stair-ways', ['d_head', I]), I]])),
        'p-048': ('a call on every item', E('far-from-mean', ['h_map', E('floor-root', I), I])),
    }
    out = {'direct and twist': {}, 'other compositions REPAIR misses': {}, 'compositions TODAY solves and REPAIR does not': {}}
    res = out['direct and twist']; full = lambda n: n == 31  # noqa: E731
    with solver.language(), solver.ab_ctx(), relevant.live(rei):
        for i, (what, p) in around.items():
            t = P[i]['titles'][0]; q = json.loads(json.dumps(p).replace(N[t], exact[t]))
            with lang_str.task_context(typed(P[i])):
                n, e = (right(lambda x: cosmos.execute(z, x, {}), P[i]) for z in (p, q))  # noqa: B023
            res[i] = {'kind': P[i]['kind'], 'title': t, 'cause': 'b' if i != 'p-045' else 'order', 'change': what, 'right_of_31': e, 'as_learned': n, 'program': p}
        for i, (t, what, edits) in inside.items():
            r, cnt = edit(t, edits, fixed_as_learned(t)); n = None
            if i == 'p-029': r['helpers'][f'{N[t]}_v4']['kind'] = 'list'
            res[i] = {'kind': P[i]['kind'], 'title': t, 'cause': 'a', 'change': what, 'places_changed': cnt, 'right_of_31': right(lambda x: taught.run(r['program'], x, r['helpers']), P[i])}  # noqa: B023
        n, e = (right(lambda x: cosmos.execute([z, ['pair', I, k(0)]], x, {}), P['p-024']) for z in (N['alternating-gap'], exact['alternating-gap']))  # noqa: B023
        res['p-024'] = {'kind': 'direct', 'title': 'alternating-gap', 'cause': 'c', 'change': 'the bare call with 0 for the second argument', 'right_of_31': e, 'as_learned': n}
        for i, r in res.items(): r['learned_wrong'] = r['title'] in repairs
        for i, (what, p) in comps.items():
            q = json.loads(json.dumps(p).replace(exact['alternating-gap'], N['alternating-gap']).replace(exact['evens-then-odds'], N['evens-then-odds']).replace(exact['floor-root'], N['floor-root']))
            with lang_str.task_context(typed(P[i])): e, n = (right(lambda x: cosmos.execute(z, x, {}), P[i]) for z in (p, q))  # noqa: B023
            out['other compositions REPAIR misses'][i] = {'titles': P[i]['titles'], 'needs': what, 'right_of_31': e, 'as_learned': n}
            print(i, P[i]['titles'], what, e, n)
        # what the composition of calls costs when it is given the whole allowance
        for i in ('p-018', 'p-037', 'p-038'):
            t = typed(P[i]); m = W.Meter()
            with lang_str.task_context(t), W.work_mode(m):
                u = m.units(); p = taught.compose(rei, t, 30.0); u = m.units() - u
            out['compositions TODAY solves and REPAIR does not'][i] = {'found': p, 'reference_s': round(u / W.SCALE, 3)}
    refs = {l['id']: l['reference_python'] for l in json.loads((HERE.parent / 'SYLLABUS.json').read_text(encoding='utf-8'))['lessons']}
    ns = {}; exec(refs['floor-root'], ns); f = taught.tables()[0][N['floor-root']][2]; g = taught.tables()[0][exact['floor-root']][2]  # noqa: S102
    out['floor-root on every n from 0 to 1000'] = {'as_learned': sum(f(n) == ns['solve'](n) for n in range(1001)), 'set_right': sum(g(n) == ns['solve'](n) for n in range(1001))}
    print(out['floor-root on every n from 0 to 1000'])
    miss = [i for i, r in res.items() if not full(r['right_of_31'])]
    out['claims without a program right on all 31 cases'] = miss
    (HERE / 'causes.json').write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8', newline='\n')
    for i, r in sorted(res.items()): print(i, r['kind'], r['title'], r['cause'], r['right_of_31'], r.get('as_learned'), r.get('places_changed', ''), r['learned_wrong'], r['change'])
    for i, r in out['compositions TODAY solves and REPAIR does not'].items(): print(i, r)
    print('unbacked', miss)


if __name__ == '__main__':
    main()
