"""EH2-A1 construction engine: multi-primitive construction, irreversibility, cancellation, parameters, persistence, transfer."""
import json
import os
import random
import sys
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import eh2_envs as V  # noqa: E402
import eh2a_lib as L  # noqa: E402
import eh2a1_build as B  # noqa: E402


def build(env, seed=1, n=60):
    vals = V.inputs(env, random.Random(seed), n); extra = V.inputs(env, random.Random(seed + 50), 100)
    return B.construct(vals, extra), vals


def equal_to(cands, f, xs):
    return [c for c in cands if all(B.in_domain(c['spec'], x) and B.encode(c['spec'], x) == f(x) for x in xs)]


class Construction(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.built = {e: build(e) for e in ('bits', 'grid', 'perm', 'runs', 'poly')}

    def test_bit_vectors_need_three_primitives(self):
        (cands, rep), _ = self.built['bits']; unseen = V.inputs('bits', random.Random(99), 80)
        hit = equal_to(cands, V.bits_E, unseen)
        self.assertTrue(hit); self.assertEqual(hit[0]['depth'], 3)
        self.assertEqual([s[0] + s[1] for s in hit[0]['spec']], ['fsti', 'nzi', 'enumi'])
        self.assertFalse(equal_to([c for c in cands if c['depth'] < 3], V.bits_E, unseen))

    def test_grid_and_permutation_encoders_are_depth_four(self):
        for env, f in (('grid', V.grid_E), ('perm', V.perm_E)):
            (cands, _), _ = self.built[env]; unseen = V.inputs(env, random.Random(98), 60)
            hit = equal_to(cands, f, unseen); self.assertTrue(hit, env); self.assertEqual(hit[0]['depth'], 4, env)

    def test_run_length_is_primitive_reuse_and_poly_is_unreachable(self):
        (cands, _), _ = self.built['runs']; hit = equal_to(cands, V.runs_E, V.inputs('runs', random.Random(97), 60))
        self.assertEqual(hit[0]['depth'], 1)                      # counts as selection of a primitive, not construction
        (cands, _), _ = self.built['poly']
        self.assertFalse(equal_to(cands, V.poly_E, V.inputs('poly', random.Random(96), 40)))

    def test_no_identity_no_cancellation_no_duplicates(self):
        for env, ((cands, rep), vals) in self.built.items():
            sigs = [B._sig(c['spec'], [B.encode(c['spec'], v) for v in vals], []) for c in cands]
            self.assertEqual(len(sigs), len(set(sigs)), env)
            self.assertNotIn(B._sig([], vals, []), sigs, env)
            for c in cands:
                for a, b in zip(c['spec'], c['spec'][1:]): self.assertFalse(B._cancels(a, b), (env, c['spec']))
            self.assertEqual(rep['distinct'], len(cands)); self.assertEqual(rep['cap_hit'], rep['attempted'] >= B.CAP, env)   # the cap is declared and reported

    def test_every_candidate_round_trips_on_unseen_inputs_or_rejects_them(self):
        for env, ((cands, _), _) in self.built.items():
            unseen = V.inputs(env, random.Random(95), 60)
            for c in cands:
                for x in unseen + L.ADVERSARIAL:
                    if not V._ints(x) or not B.in_domain(c['spec'], x): continue
                    self.assertEqual(B.decode(c['spec'], B.encode(c['spec'], x)), x, (env, B.text(c['spec']), x))

    def test_irreversible_steps_are_refused(self):
        pairs = [[[0, 5], [1, 7]], [[0, 2], [1, 9]]]           # the second component is neither constant nor the position
        self.assertEqual(B.PRIMS['fst']['opts'](pairs), [])
        self.assertEqual(B.PRIMS['sortp']['opts']([[[3, 1], [2, 0]]]), [])   # no index component: sorting would lose the order
        self.assertEqual(B.PRIMS['nz']['opts']([[[0, 1]], [[0, 1], [1, 0]]]), [])   # lengths differ: zero-fill is not defined
        self.assertEqual(B.construct([[1.5, 2], ['a']])[0], [])  # nothing typed: no candidates

    def test_parameters_come_from_acquisition_values_only(self):
        vals = [[0, 3], [1, 2, 5]]; cands, _ = B.construct(vals, max_depth=3)
        bits = [c for c in cands if [s[0] + s[1] for s in c['spec']] == ['fsti', 'nzi', 'enumi']][0]
        self.assertEqual(bits['spec'][1][2], {'L': 6}); self.assertEqual(B.encode(bits['spec'], [2, 4]), [0, 0, 1, 0, 1, 0])
        self.assertFalse(B.in_domain(bits['spec'], [2, 9]))      # an index never seen: out of domain, not a silent error
        with self.assertRaises(V.Undecodable): B.encode(bits['spec'], [2, 9])

    def test_a_candidate_is_data(self):
        (cands, _), vals = self.built['grid']; c = cands[-1]; r = B.rebuild(json.loads(json.dumps(c['spec'])), 'k001')
        self.assertEqual(r.provenance, 'constructed'); self.assertEqual(r.ancestry, c['spec'])
        self.assertEqual([r.E(v) for v in vals[:10]], [B.encode(c['spec'], v) for v in vals[:10]])
        v = L.validate(r, V.inputs('grid', random.Random(94), 200)); self.assertTrue(v['valid'], v)


class Transfer(unittest.TestCase):
    def test_constructed_representation_solves_an_unseen_task(self):
        from exnihilo.genesis import Genesis
        (cands, _), _ = build('bits'); spec = equal_to(cands, V.bits_E, V.inputs('bits', random.Random(99), 80))[0]['spec']
        r = B.rebuild(spec, 'k000'); xs = [x for x in V.inputs('bits', random.Random(77), 40) if r.domain(x)][:12]
        cs = [{'input': x, 'output': V.bits_D(V.bits_E(x)[::-1])} for x in xs]; t = {'cases': cs[:8], 'hidden': cs[8:]}
        with tempfile.TemporaryDirectory() as d:
            org = os.path.join(d, 'g.json'); Genesis().save(org)
            fn, used = L.deploy(org, t, [r], 4.0, raw_fraction=0.1)
        self.assertEqual(used, 'k000'); self.assertTrue(L.fits(fn, t['hidden']))


if __name__ == '__main__':
    unittest.main()
