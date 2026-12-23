"""REACH-0 constructor: parity with the A1 constructor when the library is empty, macro moves, budget accounting."""
import random
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import eh2a1_build as B  # noqa: E402
import ie3_reach as R  # noqa: E402
import ie_envs as IEV  # noqa: E402


def values(seed=4, n=30):
    r = random.Random(seed); lat = IEV._latent('ints', 9); return [lat(r) for _ in range(n)], [lat(r) for _ in range(n)]


class Constructor(unittest.TestCase):
    def test_empty_library_reproduces_the_a1_constructor(self):
        a, x = values(); old, rep = B.construct(a, x, max_depth=3, cap=1500); new, rep2 = R.construct(a, x, (), cap=1500, max_depth=3)
        self.assertEqual([c['spec'] for c in old], [c['spec'] for c in new]); self.assertEqual(rep['attempted'], rep2['used'])

    def test_a_macro_is_one_move_and_costs_its_length(self):
        a, x = values(); m = [['diff', 'i', {}], ['diff', 'i', {}], ['diff', 'i', {}]]
        _, base = R.construct(a, x, (), cap=40, max_depth=1); cands, rep = R.construct(a, x, [m], cap=40, max_depth=1)
        hit = [c for c in cands if c['spec'] == m]
        self.assertEqual(len(hit), 1); self.assertEqual(hit[0]['depth'], 1)                 # a depth-3 composition reached in one move
        self.assertEqual(rep['used'], base['used'] + 3); self.assertEqual(rep['macro_attempts'], 1)

    def test_candidates_stay_flat_compositions_of_trusted_primitives(self):
        a, x = values(); m = [['diff', 'f', {}], ['diff', 'f', {}]]
        cands, _ = R.construct(a, x, R.macros([m]), cap=600, max_depth=2)
        for c in cands:
            self.assertTrue(all(s[0] in B.PRIMS and s[1] in 'fi' for s in c['spec']))
            for v in a: B.encode(c['spec'], v)                                              # every candidate accepts every acquisition value

    def test_budget_is_respected_and_a_macro_never_overruns_it(self):
        a, x = values(); _, rep = R.construct(a, x, R.macros(R.HAND), cap=333, max_depth=4)
        self.assertLessEqual(rep['used'], 333); self.assertTrue(rep['cap_hit'])

    def test_inverse_and_macros(self):
        s = [['divmod', 'f', {'k': 3}], ['fst', 'f', {'mode': 'const', 'c': 1}]]
        self.assertEqual(R.inverse(R.inverse(s)), s); self.assertEqual(len(R.macros([s, s])), 2)

    def test_target_stops_the_construction(self):
        w = R.world(0); e = [e for e in w['envs'] if e['gen'] == 1][0]; r = R.reach(w, e, (), 5000)
        self.assertTrue(r['found']); self.assertLess(r['used'], 5000); self.assertLessEqual(r['moves'], 2)

    def test_cost_decides_reach_at_every_smaller_budget(self):
        """The run constructs each pair once and reads 'reached at b' as cost <= b: a cap only stops construction earlier."""
        w = R.world(0); lib = R.macros(w['themes']); e = [e for e in w['envs'] if e['grp'] == 'g2'][0]
        for library in ([], lib):
            r = R.reach(w, e, library, 6000); self.assertTrue(r['found']); c = r['cost']
            at = R.reach(w, e, library, c); under = R.reach(w, e, library, c - 1)
            self.assertTrue(at['found']); self.assertEqual(at['cost'], c); self.assertEqual(at['spec'], r['spec'])
            self.assertFalse(under['found']); self.assertLessEqual(under['used'], c - 1)

    def test_probes_are_matched_and_never_met(self):
        w = R.world(0); th = [R.B.text(t) for t in w['themes']]
        groups = {g: [e for e in w['envs'] if e['grp'] == g] for g in ('g1', 'g2', 'g3', 'mix2', 'off2', 'off3')}
        self.assertEqual(len(groups['g1']), 3); self.assertTrue(all(groups[g] for g in groups))
        halves = lambda e, n: [R.B.text(e['coding'][2 * i:2 * i + 2]) for i in range(n)]
        for e in groups['off2']: self.assertFalse(set(halves(e, 2)) & set(th))             # no part was offered at generation 1
        for e in groups['off3']: self.assertFalse(set(halves(e, 3)) & set(th))
        for e in groups['mix2']: self.assertEqual(len(set(halves(e, 2)) & set(th)), 1)      # exactly one part met
        for e in groups['g2']: self.assertEqual(len(e['coding']), 4)
        for e in groups['off2'] + groups['mix2']: self.assertEqual(len(e['coding']), 4)     # same depth as generation 2
        self.assertEqual(R.world(0)['theme_text'], w['theme_text'])                         # deterministic

    def test_oversize_values_are_charged_and_dropped_before_they_are_built(self):
        """nz^-1 zero-fills up to the largest index; a huge index must cost one attempt and no memory (the first full
        run died of a MemoryError at 64,000 steps)."""
        vals = [[[10 ** 9, 1]], [[3 * 10 ** 8, 2]]]
        cands, rep = R.construct(vals, (), (), cap=200, max_depth=1)
        self.assertGreaterEqual(rep['oversize'], 1)
        self.assertFalse(any(s[0] == 'nz' and s[1] == 'i' for c in cands for s in c['spec']))
        long = [list(range(R.MAX_LEN + 1))] * 2; self.assertFalse(R._small(long)); self.assertTrue(R._small([list(range(R.MAX_LEN))]))
        self.assertFalse(R._small([[[0, R.MAX_ABS + 1]]])); self.assertTrue(R._small([[[0, R.MAX_ABS]], [5, -R.MAX_ABS]]))

    def test_a_shape_move_refits_its_parameters_and_charges_every_step(self):
        """REACH-1A: the adopted spec used k=3; as a shape it is tried with every k the values allow."""
        a, x = values(); adopted = [['divmod', 'f', {'k': 3}], ['swap', 'f', {}]]
        sh = [s for s in R.shape_moves([adopted]) if s[0] == ['divmod', 'f']]; self.assertEqual(sh, [[['divmod', 'f'], ['swap', 'f']]])
        _, base = R.construct(a, x, (), cap=400, max_depth=1); cands, rep = R.construct(a, x, (), cap=400, max_depth=1, shapes=sh)
        got = sorted(c['spec'][0][2]['k'] for c in cands if len(c['spec']) == 2 and c['spec'][1][0] == 'swap')
        self.assertEqual(got, list(range(2, 9)))                                             # seven fitted instances, one move each
        self.assertTrue(all(c['depth'] == 1 for c in cands)); self.assertEqual(rep['used'], base['used'] + 14)   # 7 divmod + 7 swap
        self.assertEqual(rep['shape_attempts'], 1)
        _, exact = R.construct(a, x, R.macros([adopted])[:1], cap=400, max_depth=1)          # the exact move gives k=3 only
        self.assertEqual(exact['used'], base['used'] + 2)

    def test_shapes_default_off_and_respect_the_budget(self):
        a, x = values(); sh = R.shape_moves(R.HAND)
        c0, r0 = R.construct(a, x, (), cap=900, max_depth=3); c1, r1 = R.construct(a, x, (), cap=900, max_depth=3, shapes=())
        self.assertEqual([c['spec'] for c in c0], [c['spec'] for c in c1]); self.assertEqual(r0['shape_attempts'], 0)
        _, r2 = R.construct(a, x, (), cap=333, max_depth=4, shapes=sh); self.assertLessEqual(r2['used'], 333); self.assertTrue(r2['cap_hit'])
        for c in R.construct(a, x, (), cap=600, max_depth=2, shapes=sh)[0]:
            for v in a: B.encode(c['spec'], v)                                              # still flat, valid compositions

    def test_measure_and_precheck_are_off_by_default_and_do_what_they_say(self):
        a, x = values(); m = [['nz', 'f', {'L': 5}], ['swap', 'f', {}]]                      # first step needs pairs of length 5: never fits
        c0, r0 = R.construct(a, x, (), cap=300, max_depth=2); c1, r1 = R.construct(a, x, (), cap=300, max_depth=2, measure=True)
        self.assertEqual([c['spec'] for c in c0], [c['spec'] for c in c1]); self.assertNotIn('cost', c0[0])
        self.assertTrue(all(0 < c['cost'] <= 300 and c['dl'] == R.bits([B.encode(c['spec'], v) for v in a]) for c in c1))
        self.assertEqual(R.bits([[0, -5], [[3, 1]]]), 2 + (2 + 3) + (4 + 2 + 1))
        ramp = [list(range(100, 140))]; self.assertLess(R.bits_generic(ramp), R.bits(ramp))  # delta coding is free under the generic coder
        self.assertEqual(R.bits_generic([[5, 0, 7, 1]]), R.bits([[5, 0, 7, 1]])); self.assertTrue(all('dlg' in c and c['dlg'] <= c['dl'] for c in c1))
        enum = [['enum', 'f', {}]]; lib = [m]
        _, plain = R.construct(a, x, lib, cap=4000, max_depth=2); _, pre = R.construct(a, x, lib, cap=4000, max_depth=2, precheck=True)
        self.assertGreater(pre['prechecked'], 0); self.assertEqual(plain['distinct'], pre['distinct'])       # same candidates
        self.assertEqual(plain['used'] - pre['used'], pre['prechecked'] * (len(m) - 1))      # each failed fit costs 1, not len(m)
        self.assertEqual(enum, enum)

    def test_library_key_and_random_library(self):
        w = R.world(0); by = R.rand_pool(w); like = [w['themes'][0], w['themes'][0] + w['themes'][1]]
        a = R.random_library(by, like, 7); self.assertEqual([len(x) for x in a], [2, 4]); self.assertEqual(a, R.random_library(by, like, 7))
        self.assertEqual(R.lkey([]), R.lkey([])); self.assertNotEqual(R.lkey([]), R.lkey(R.macros(w['themes'])))


if __name__ == '__main__':
    unittest.main()
