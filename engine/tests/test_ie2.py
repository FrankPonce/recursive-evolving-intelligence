"""IE-2 execution table: relations between programs, parity with IE-1's two tests, views, early exit, work counting."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import witnesses as W  # noqa: E402
import eh2_envs as V  # noqa: E402
import ie0_signal as S0  # noqa: E402
import ie2_table as T  # noqa: E402
import ie2_engine as E2  # noqa: E402

XS = [[3, 1, 2], [5, 4], [1, 2, 3, 4], [2, 2, 9]]


def task(f, xs=XS): return {'cases': [{'input': x, 'output': f(x)} for x in xs]}


class Programs(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.base, cls.removed = T.enumerate_programs('L', 1); cls.pairs, _ = T.enumerate_programs('P', 1)

    def test_constants_are_removed_by_rule_and_nothing_else(self):
        self.assertEqual(len(self.base) + len(self.removed), 27)
        self.assertEqual(sorted(p['id'] for p in self.removed), sorted(f'L:["d_k{i}",["input"]]' for i in range(10)))

    def test_pair_kind_vocabulary_exists(self):
        self.assertTrue(self.pairs); self.assertTrue(all(p['id'].startswith('P:') for p in self.pairs))


class Relations(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.base, _ = T.enumerate_programs('L', 1); cls.b = cls.base + [T.IDENT]

    def rel(self, f, enc=lambda x: x, pairs=None):
        with W.substrate(): return T.counts([task(f)], enc, {'base': (self.b, self.b)}, pairs)

    def test_ie1_tests_are_the_diagonal_and_the_identity_column(self):
        sg = S0.signatures(1); names = [S0.dump(q) for q in sg]
        for f in (lambda x: x[::-1], sorted, lambda x: [sum(x)], lambda x: x[1:]):
            with W.substrate(): old = S0.features(sg, [task(f)], lambda x: x)
            new = self.rel(f)
            for k, n in enumerate(names):
                if n.startswith('["d_k'): continue
                self.assertEqual(old[2 * k], new.get(('base', 'L:' + n, 'L:' + n), 0), (n, 'inv'))
                self.assertEqual(old[2 * k + 1], new.get(('base', 'L:' + n, 'id'), 0), (n, 'sol'))

    def test_off_diagonal_relations_are_found(self):
        r = self.rel(sorted)                                                    # sort(x) == y, and reverse(sort(y))...: sum(x) == sum(y) is diagonal
        self.assertIn(('base', 'L:["sort",["input"]]', 'id'), r)
        self.assertIn(('base', 'L:["d_max",["input"]]', 'L:["d_last",["input"]]'), r)     # max of the input is the last of the sorted output
        self.assertNotIn(('base', 'L:["d_head",["input"]]', 'L:["d_head",["input"]]'), r)

    def test_constant_left_side_never_holds(self):
        r = self.rel(lambda x: x, )                                            # identity task: (id, id) holds, values differ between cases
        self.assertIn(('base', 'id', 'id'), r)
        same = {'cases': [{'input': [1, 2], 'output': [1, 2]}, {'input': [1, 2], 'output': [1, 2]}]}
        with W.substrate(): self.assertEqual(T.counts([same], lambda x: x, {'base': (self.b, self.b)}), {})

    def test_restricting_pairs_executes_only_what_they_need_and_agrees(self):
        want = {('L:["sort",["input"]]', 'id'), ('L:["sum",["input"]]', 'L:["sum",["input"]]'), ('L:["d_head",["input"]]', 'id')}
        w = T.work(); full = self.rel(sorted); wf = T.work() - w
        w = T.work(); part = self.rel(sorted, pairs={'base': want}); wp = T.work() - w
        self.assertEqual(set(part), {k for k in full if (k[1], k[2]) in want}); self.assertLess(wp, wf / 3)

    def test_early_exit_stops_executing_dead_programs(self):
        with W.substrate():
            tb = T.Table([(x, x[::-1]) for x in XS]); w = T.COUNT['exec']; tb.holds(self.b, self.b); used = T.COUNT['exec'] - w
        self.assertLess(used, 2 * len(self.base) * len(XS))                     # the naive table would execute every program on every case

    def test_rejecting_encoding_gives_none(self):
        def bad(x): raise V.Undecodable
        with W.substrate(): self.assertIsNone(T.counts([task(sorted)], bad, {'base': (self.b, self.b)}))


class Views(unittest.TestCase):
    def test_view_is_applied_before_the_program_and_undefined_outside_its_domain(self):
        base, _ = T.enumerate_programs('L', 1); v = T.view([['diff', 'f', {}]], 'f'); tv = T.through(v, base)
        self.assertEqual(len(tv), len(base) + 1); self.assertTrue(all(p['id'].endswith('@' + v['id']) for p in tv))
        with W.substrate():
            tb = T.Table([([1, 3, 6], [1, 2, 3]), ([[1, 2]], [0])])
            ident = tv[0]; self.assertIsNotNone(tb.val(ident, 0, 0)); self.assertIsNone(tb.val(ident, 0, 1))       # a list of pairs is outside diff's domain
            hand = {'id': 'hand:firsts', 'fn': lambda z: [p[0] for p in z]}
            self.assertEqual(tb.val(T.through(hand, base)[0], 0, 1), '[1]')

    def test_gains_are_differences_from_raw(self):
        self.assertEqual(T.gains({'a': 2, 'b': 1}, {'a': 2, 'b': 3, 'c': 1}), {'b': -2, 'c': -1})


class Selection(unittest.TestCase):
    def rows(self):
        out = []
        for e in range(4):
            # one useful candidate per environment; relation u marks it in environments 0-1, w in 2-3; d duplicates u; n is noise
            out.append({'env': e, 'y': 2, 'g': {'base|u|id': int(e < 2), 'base|d|id': int(e < 2), 'base|w|w': int(e >= 2), 'both/g0f|x@g0f|x@g0f': 1}})
            for k in range(12): out.append({'env': e, 'y': 0, 'g': {'base|n|n': k % 2, 'both/g0f|x@g0f|x@g0f': int(k < 6)}})
        return out

    def test_marginal_utility_takes_complements_and_rejects_duplicates(self):
        rows = self.rows(); H, tr = E2.select(rows, 17)
        self.assertIn('base|w|w', H); self.assertIn('base|u|id', H); self.assertNotIn('base|n|n', H); self.assertEqual(tr['positives'], 4)
        v = lambda ks: E2.value(rows, lambda r: sum(r['g'].get(k, 0) for k in ks))
        first = v(['base|u|id']) - v([]); dup = v(['base|u|id', 'base|d|id']) - v(['base|u|id']); comp = v(['base|u|id', 'base|w|w']) - v(['base|u|id'])
        self.assertGreater(first, dup); self.assertGreater(comp, dup); self.assertGreater(dup, 0)                # a duplicate is worth less than a complement
        self.assertLess(v(['base|n|n']), 0.5 + 1e-9)                                                             # noise is worth nothing

    def test_a_relation_through_a_view_costs_more(self):
        self.assertLess(E2.cost(['base|u|id'], 17), E2.cost(['both/g0f|x@g0f|x@g0f'], 17))
        self.assertEqual(E2.cost(['base|u|id', 'base|u|v'], 17), 2 / 34)                                       # u is executed once, id is free

    def test_value_is_half_without_information(self):
        self.assertEqual(E2.value(self.rows(), lambda r: 0), 0.5)


class Channels(unittest.TestCase):
    def test_baseline_and_exploration_slots_do_not_depend_on_the_mechanism(self):
        cands = [{'cid': f'k{i:02d}'} for i in range(60)]; b = [f'k{i:02d}' for i in range(59, -1, -1)]
        good = E2.slots(b, [f'k{i:02d}' for i in range(20, 40)], cands); bad = E2.slots(b, [], cands)
        self.assertEqual(good['B'], bad['B']); self.assertEqual(good['B'], b[:E2.KB]); self.assertEqual(len(good['A']), E2.KA)
        self.assertEqual(bad['A'], b[E2.KB:E2.KB + E2.KA])                                                    # an empty mechanism falls back to the baseline order
        self.assertEqual(good['E'], [f'k{i:02d}' for i in range(E2.KE)]); self.assertEqual(len(set(sum(good.values(), []))), E2.KB + E2.KA + E2.KE)

    def test_families_add_three_placements_per_view(self):
        base, _ = T.enumerate_programs('L', 1); v = E2.views_of([[['diff', 'f', {}]]], 'g')
        self.assertEqual([x['id'] for x in v], ['g0f', 'g0i']); f = E2.families(base, v + E2.hand_views())
        self.assertEqual(len(f), 1 + 3 * 5); self.assertIn('left/hand:firsts', f)


if __name__ == '__main__':
    unittest.main()
