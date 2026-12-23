import json
import random
import sys
import unittest
from pathlib import Path

from exnihilo import sigma2 as S
from exnihilo import sigma2_types as T
from exnihilo.sigma2_from1 import NotTranslatable, tr

ROOT = Path(__file__).resolve().parents[1]
V = lambda i: ['var', i]
P = lambda n, *a: ['prim', n] + list(a)


class CoreTest(unittest.TestCase):
    def test_lazy_if_guards_partial_operations(self):
        safe_head = ['if', P('gt', P('len', V(0)), ['lit', 0]), P('head', V(0)), ['lit', 0]]
        self.assertEqual(S.run(safe_head, [4, 5]), 4)
        self.assertEqual(S.run(safe_head, []), 0)                           # Σ1's eager d_ifn raises here
        with self.assertRaises(S.Undefined): S.run(P('head', V(0)), [])

    def test_let_closure_sees_outer_value(self):
        # prefix sums compared with the total: "let total = sum x in map (p -> p > total) (scan add 0 x)"
        prog = ['let', P('sum', V(0)), ['map', ['lam', 1, P('gt', P('mul', V(0), ['lit', 2]), V(1))],
                                        ['scan', ['lam', 2, P('add', V(0), V(1))], ['lit', 0], V(1)]]]
        self.assertEqual(S.run(prog, [1, 2, 3]), [False, False, True])

    def test_fold_with_list_state_builds_a_stack(self):
        # push nonnegative values, pop on a negative value (stack as list state)
        step = ['lam', 2, ['if', P('ge', V(1), ['lit', 0]), P('snoc', V(0), V(1)),
                           ['if', P('gt', P('len', V(0)), ['lit', 0]), P('init', V(0)), V(0)]]]
        self.assertEqual(S.run(['fold', step, ['lit', []], V(0)], [3, 4, -1, 5, -1, -1, -1, 7]), [7])

    def test_tuple_state_and_error_classes(self):
        kadane = ['tuple', ['lit', 0]]
        best = ['fold', ['lam', 2, ['tuple', P('max2', P('add', P('nth', V(0), ['lit', 0]), V(1)), V(1)),
                                    P('max2', P('nth', V(0), ['lit', 1]), P('max2', P('add', P('nth', V(0), ['lit', 0]), V(1)), V(1)))]],
                ['tuple', P('head', V(0)), P('head', V(0))], P('tail', V(0))]
        self.assertEqual(S.run(P('nth', best, ['lit', 1]), [2, -1, 4, -10, 5]), 5)
        self.assertEqual(S.run(P('nth', best, ['lit', 1]), [-3, -1, -2]), -1)
        with self.assertRaises(S.Invalid): S.run(P('add', V(0), ['lit', 1]), [1])
        with self.assertRaises(S.Undefined): S.run(P('div', ['lit', 1], ['lit', 0]), [])
        with self.assertRaises(S.Exhausted): S.run(['map', ['lam', 1, V(0)], ['range', ['lit', 5000]]], [], fuel=1000)
        with self.assertRaises(S.Exhausted): S.run(['while', ['lam', 1, ['lit', True]], ['lam', 1, V(0)], ['lit', 0], ['lit', 50]], [])
        self.assertIsNotNone(kadane)

    def test_fuel_scales_with_input(self):
        self.assertEqual(len(S.run(['map', ['lam', 1, P('add', V(0), ['lit', 1])], V(0)], list(range(1000)))), 1000)

    def test_procedures_are_content_addressed(self):
        a = S.procedure(1, P('mul', V(0), V(0)), 'taught'); b = S.procedure(1, P('mul', V(0), V(0)), 'taught')
        self.assertEqual(a, b); self.assertEqual(S.run(['call', a, ['lit', 7]], []), 49)


def sigma1_class(e):
    """Σ1 raises plain ValueErrors; classify by message into Σ2's categories."""
    m = str(e)
    if 'program size/depth' in m: return 'sigma1-representation-limit'    # Σ1 refuses the program itself (MAX_DEPTH 9)
    if any(k in m for k in ('fuel', 'bound', 'collection', 'depth', 'size')): return 'exhausted'
    return 'undefined'


class DifferentialTest(unittest.TestCase):
    """Σ1 programs from the competence-suite generators, translated to Σ2: same outputs wherever Σ1 succeeds."""

    def test_sigma1_fragment_agrees(self):
        sys.path.insert(0, str(ROOT / 'examples'))
        import competence_suite as C
        import competence_suite2 as C2
        from exnihilo import folds, numeric, positional
        from exnihilo.cosmos import dump, execute
        from exnihilo.genesis import Genesis, _ctx
        rng = random.Random(7202); progs = []
        for _ in range(150): progs.append(C.rand_program(rng, rng.randint(0, 3), rng.randint(1, 2), rng.random() < 0.5)[2])
        for _ in range(150):
            names, rei = [], ['input']
            for part in rng.choice(C2.SHAPES2):
                n, f, w = (rng.choice(C.FINALS) if part == 'final' else C2.rand_step2(rng, part)); rei = w(rei)
            progs.append(rei)
        inputs = [[rng.randint(-20, 20) for _ in range(rng.randint(0, 8))] for _ in range(30)]
        checked = agree = lazier = untranslatable = both_fail = 0; failures = {}; pairs = {}; typed = 0
        with folds.installed(), numeric.installed(), _ctx(Genesis().state['substrate']), positional.installed():
            for p in progs:
                try: q = tr(p)
                except NotTranslatable as e: untranslatable += 1; failures[str(e)] = failures.get(str(e), 0) + 1; continue
                T.check(q, inputs[1]); typed += 1                             # every translated program is well-typed
                for x in inputs:
                    try: want, why1 = dump(execute(p, list(x), {})), None
                    except Exception as e: want, why1 = None, sigma1_class(e)
                    try: got, why2 = dump(S.run(q, list(x))), None
                    except (S.Undefined, S.Exhausted) as e: got, why2 = None, type(e).__name__.lower()
                    if want is None:
                        if got is not None: lazier += 1                       # Σ2 succeeds where Σ1 failed (lazy if, fuel)
                        else: both_fail += 1; pairs[(why1, why2)] = pairs.get((why1, why2), 0) + 1
                        continue
                    checked += 1; agree += got == want
                    self.assertEqual(got, want, f'{json.dumps(p)} on {x}')
        total = len(progs) * len(inputs)
        self.assertEqual(checked + lazier + both_fail + untranslatable * len(inputs), total)    # every comparison classified
        self.assertGreater(checked, 3000); self.assertLess(untranslatable, 60)
        self.assertEqual(sum(v for (a, b), v in pairs.items() if a != b and a != 'sigma1-representation-limit'), 0, pairs)   # same reason
        print(f'\n  differential over {total}: agree {agree}/{checked}; Σ2 ok where Σ1 failed {lazier}; both failed {both_fail}; '
              f'untranslatable {untranslatable} programs x {len(inputs)} = {untranslatable * len(inputs)} {failures}; both-failed by class {pairs}; type-checked {typed}')


if __name__ == '__main__':
    unittest.main()


class ReferenceSynthesizerTest(unittest.TestCase):
    def test_smallest_programs_and_soundness(self):
        from exnihilo import sigma2_ref as R
        cases = [{'input': x, 'output': sorted(x)[::-1]} for x in ([3, 1, 2], [5], [], [2, 9, 4])]
        p, st = R.synthesize(cases, max_size=4)
        self.assertEqual(st['size'], 3); self.assertTrue(all(S.run(p, c['input']) == c['output'] for c in cases))
        self.assertEqual(R.count('N', (R.LN,), 1), 3)                  # input-free literals 0, 1, 2 (the input is a list)
        self.assertGreater(R.count('N', (R.LN,), 4), 10 * R.count('N', (R.LN,), 3))   # ~13x growth per node


class AdversarialTest(unittest.TestCase):
    """Malformed programs, mutated programs, resource attacks: only Σ2's three error classes may escape."""

    def test_random_mutations_raise_only_sigma2_errors(self):
        rng = random.Random(7206); base = [P('sum', ['map', ['lam', 1, P('mul', V(0), V(0))], V(0)]),
                                          ['fold', ['lam', 2, ['if', P('gt', V(1), V(0)), V(1), V(0)]], ['lit', 0], V(0)],
                                          ['let', P('len', V(0)), ['map', ['lam', 1, P('nth', V(2), V(0))], ['range', V(0)]]]]
        junk = [None, 3, 'x', [], ['nope'], ['var', -1], ['var', 99], ['lit', float('inf')], ['lam', 0, V(0)], ['prim', 'sum'],
                ['tuple'], ['call', 'p_missing'], ['app', ['lit', 1]], ['lit', [[1, [2, [3]]]]], ['and', ['lit', 1], ['lit', True]]]

        def mutate(t):
            if not isinstance(t, list) or rng.random() < 0.15: return rng.choice(junk) if rng.random() < 0.7 else t
            t = list(t)
            if len(t) > 1 and rng.random() < 0.3: t.pop(rng.randrange(1, len(t)))
            if rng.random() < 0.2: t.append(rng.choice(junk))
            return [mutate(c) for c in t]
        for _ in range(3000):
            prog = mutate(rng.choice(base))
            try: S.run(prog, [rng.randint(-5, 5) for _ in range(rng.randint(0, 6))])
            except (S.Invalid, S.Undefined, S.Exhausted): pass

    def test_procedures_are_immutable_and_ledgered(self):
        body = P('add', V(0), ['lit', 1]); name = S.procedure(1, body, 'taught', 'inc')
        body[1] = 'mul'                                                     # the caller mutates its own copy...
        d = S.definition(name); d['body'][1] = 'sub'                        # ...and a returned copy
        self.assertEqual(S.run(['call', name, ['lit', 4]], []), 5)          # the stored definition is unchanged
        S.procedure(1, P('add', V(0), ['lit', 1]), 'acquired', 'rediscovered')
        ev = [e for e in S.ledger() if e['procedure'] == name]
        self.assertEqual([e['provenance'] for e in ev][-2:], ['taught', 'acquired'])   # one identity, two events

    def test_bounds_depth_and_short_circuit(self):
        with self.assertRaises(S.Exhausted): S.run(['lit', [1e13]], [])                   # nested literal bound
        deep = V(0)
        for _ in range(500): deep = ['app', ['lam', 1, V(0)], deep]
        with self.assertRaises(S.Exhausted): S.run(deep, [1])                              # depth counts through calls
        self.assertEqual(S.run(['and', ['lit', False], P('head', ['lit', []])], []), False)  # guard short-circuits
        self.assertEqual(S.run(['or', ['lit', True], P('head', ['lit', []])], []), True)
        with self.assertRaises(S.Invalid): S.run(V(0), [object()])                          # input validated

    def test_primitive_costs_are_charged(self):
        m1, m2 = S.Meter(10**6), S.Meter(10**6)
        S.ev(P('sum', V(0)), [list(range(2000))], m1); S.ev(P('len', V(0)), [list(range(2000))], m2)
        self.assertGreater(m1.used - m2.used, 1900)                         # sum pays for its 2,000 additions
        m3 = S.Meter(10**6); S.ev(P('member', ['lit', -1], V(0)), [list(range(1000))], m3)
        self.assertGreater(m3.used, 1000)


class HardeningV2Test(unittest.TestCase):
    """72.7: logical sizes of intermediates, bidirectional procedure typing, typed storage, persistence, lazy reference."""

    def test_intermediate_logical_size_is_bounded(self):
        prog = P('len', ['map', ['lam', 1, V(1)], V(0)])            # Astra's example: 1,000 references to a 1,000-list
        with self.assertRaises(S.Exhausted): S.run(prog, list(range(1000)))
        self.assertEqual(S.run(prog, list(range(50))), 50)

    def test_procedure_typing_is_bidirectional_and_required(self):
        first = S.procedure(1, P('nth', V(0), ['lit', 0]), 'taught', 'first component')
        self.assertEqual(T.check(['call', first, ['tuple', ['lit', 1], ['lit', True]]], [1]), 'N')   # tuple argument
        with self.assertRaises(S.Invalid): S.procedure(1, P('add', V(0), ['lit', [1]]), 'taught')     # ill-typed: refused

    def test_library_roundtrip_and_tamper_detection(self):
        import os, tempfile
        name = S.procedure(1, P('add', V(0), ['lit', 2]), 'taught', 'add two')
        path = os.path.join(tempfile.mkdtemp(), 'lib.json'); S.save_library(path)
        self.assertGreaterEqual(S.load_library(path), 1)
        lib = json.load(open(path)); lib['procedures'][name] = lib['procedures'][name].replace('2', '3')
        json.dump(lib, open(path, 'w'))
        with self.assertRaises(S.Invalid): S.load_library(path)

    def test_reference_synthesizer_respects_its_deadline(self):
        import time
        from exnihilo import sigma2_ref as R
        cases = [{'input': x, 'output': sum(v * v * v for v in x) + len(x)} for x in ([1, 2], [3], [], [2, 2, 5], [-1, 4])]
        t0 = time.perf_counter(); p, st = R.synthesize(cases, max_size=9, seconds=1.0)
        self.assertLess(time.perf_counter() - t0, 3.0); self.assertTrue(st.get('exhausted'))
        self.assertEqual(R.case_type([[], [True, False]]), R.LB)


class PersistentMapTest(unittest.TestCase):
    def test_map_semantics_and_persistence(self):
        build = ['fold', ['lam', 2, P('mput', V(0), P('mod', V(1), ['lit', 3]), P('add', P('mget', V(0), P('mod', V(1), ['lit', 3]), ['lit', 0]), ['lit', 1]))],
                 P('mempty'), V(0)]                                   # histogram of x mod 3
        self.assertEqual(S.run(P('mvalues', build), [1, 2, 3, 4, 5, 6, 7]), [2, 3, 2])
        self.assertEqual(S.run(P('mkeys', build), [1, 2, 3, 4, 5, 6, 7]), [0, 1, 2])
        keep = ['let', P('mput', P('mempty'), ['lit', 1], ['lit', 10]),
                ['let', P('mput', V(0), ['lit', 1], ['lit', 99]), ['list', P('mget', V(1), ['lit', 1], ['lit', 0]), P('mget', V(0), ['lit', 1], ['lit', 0])]]]
        self.assertEqual(S.run(keep, []), [10, 99])                     # the older version is unchanged
        with self.assertRaises(S.Invalid): S.run(P('mempty'), [])       # maps never leave a program
        self.assertEqual(T.check(P('mkeys', build), [1]), ('L', 'N'))

    def test_updates_are_logarithmic(self):
        prog = P('msize', ['fold', ['lam', 2, P('mput', V(0), V(1), V(1))], P('mempty'), ['range', V(0)]])
        costs = []
        for n in (500, 2000):
            m = S.Meter(S.CEILING); S.ev(prog, [n], m); costs.append(m.used / n)
        self.assertLess(costs[1] / costs[0], 1.6)                     # per-insert cost grows like log n, not n
