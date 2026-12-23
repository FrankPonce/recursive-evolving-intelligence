"""Invention Engine v0: mechanism records, policy grammar, ordering (plan), learned ranker, procedural environments, signatures."""
import random
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import eh2_envs as V  # noqa: E402
import eh2a1_build as C  # noqa: E402
import ie_envs as IE  # noqa: E402
import ie_engine as G  # noqa: E402
import ie0_signal as S0  # noqa: E402


def cands(n): return [{'cid': f'k{i:04d}', 'spec': [['enum', 'f', {}]] if i % 2 else [['diff', 'f', {}], ['enum', 'f', {}]], 'depth': 1 + (i + 1) % 2} for i in range(n)]


class Mechanisms(unittest.TestCase):
    def test_grammar_is_26_distinct_bodies_without_a_stated_preference(self):
        g = G.grammar(); self.assertEqual(len(g), 26); self.assertEqual(len({G.dump(b) for b in g}), 26)
        self.assertEqual(g[0], {'order': 'enum'})

    def test_record_has_contract_provenance_and_stable_id(self):
        a = G.mechanism('search-policy', {'order': 'enum'}, 'innate', 0); b = G.mechanism('search-policy', {'order': 'enum'}, 'grammar', 1)
        self.assertEqual(a['id'], b['id']); self.assertIn('cannot validate', a['contract'])
        self.assertEqual(a['provenance']['origin'], 'innate'); self.assertEqual(a['status'], 'candidate')
        with self.assertRaises(KeyError): G.mechanism('evaluator-patch', {}, 'acquired', 1)      # unknown kinds must be registered first

    def test_bigrams_mark_start_and_end(self):
        self.assertEqual(G.bigrams([['fst', 'i', {}], ['enum', 'i', {}]]), ['^>fsti', 'fsti>enumi', 'enumi>$'])


class Plan(unittest.TestCase):
    def setUp(self):
        self.c = cands(10); self.ids = [c['cid'] for c in self.c]
        self.gain = {i: [k, 9 - k] for k, i in enumerate(self.ids)}                # inv rises with the index, sol falls
        self.feats = lambda cid, level, nt: self.gain[cid]

    def run_plan(self, body, left=lambda: 100.0, floor=0.0): return G.plan(body, self.c, [], left, floor, 3, self.feats)

    def test_every_policy_returns_a_permutation(self):
        for body in G.grammar(): self.assertEqual(sorted(self.run_plan(body)[0]), self.ids, body)

    def test_enumeration_random_and_screen_orders(self):
        self.assertEqual(self.run_plan({'order': 'enum'})[0], self.ids)
        r = self.run_plan({'order': 'random'})[0]; self.assertNotEqual(r, self.ids); self.assertEqual(r, self.run_plan({'order': 'random'})[0])
        st = lambda fam, keep=1.0: {'order': 'screen', 'stages': [{'family': fam, 'level': 1, 'tasks': 2, 'keep': keep}]}
        self.assertEqual(self.run_plan(st('inv'))[0], self.ids[::-1]); self.assertEqual(self.run_plan(st('sol'))[0], self.ids)
        self.assertEqual(self.run_plan(st('fuse'))[0][:4], ['k0009', 'k0000', 'k0008', 'k0001'])

    def test_scoring_stops_at_the_floor_and_unscored_candidates_follow(self):
        clock = iter([50, 40, 30, 20, 10] + [0] * 50)
        order, info = self.run_plan({'order': 'screen', 'stages': [{'family': 'inv', 'level': 1, 'tasks': 2, 'keep': 1.0}]}, left=lambda: next(clock), floor=15)
        self.assertEqual(info['stages'][0]['scored'], 4); self.assertEqual(order, ['k0003', 'k0002', 'k0001', 'k0000'] + self.ids[4:])

    def test_cascade_keeps_a_share_and_never_drops_the_rest(self):
        body = {'order': 'screen', 'stages': [{'family': 'inv', 'level': 1, 'tasks': 2, 'keep': 0.2}, {'family': 'sol', 'level': 1, 'tasks': 0, 'keep': 1.0}]}
        order, info = self.run_plan(body); self.assertEqual(info['stages'][0]['kept'], 2); self.assertEqual(order[:2], ['k0008', 'k0009'])
        self.assertEqual(sorted(order), self.ids)

    def test_prior_reorders_before_screening_and_logit_uses_weights(self):
        order, _ = self.run_plan({'order': 'enum', 'prior': ['^>diff' + 'f']}); self.assertEqual(order[:5], self.ids[0::2])
        w = {'w': [0.0, 1.0], 'mu': [0, 0], 'sd': [1, 1]}; self.assertEqual(self.run_plan({'order': 'logit', 'weights': w})[0], self.ids)


class Learner(unittest.TestCase):
    def test_logit_separates_a_toy_set(self):
        r = random.Random(1); rows = []
        for _ in range(200):
            a, b = r.random(), r.random(); rows.append(([a, b], int(a > 0.7)))
        w = G.fit_logit(rows); self.assertGreater(w['w'][0], 3 * abs(w['w'][1])); self.assertGreaterEqual(w['training_cpu_seconds'], 0)


class Environments(unittest.TestCase):
    def test_generation_is_seeded_and_codings_round_trip(self):
        a, b = IE.make(3, 1), IE.make(3, 1); self.assertEqual(a, b); self.assertNotEqual(a, IE.make(3, 2))
        name = IE.install(a); raw, E, D, canon = V.ENVS[name]; r = random.Random(4)
        for _ in range(40):
            x = raw(r); z = E(x); self.assertEqual(D(z), x); self.assertTrue(canon(z)); self.assertTrue(V._ints(x))

    def test_reachability_label_finds_the_coding_inverse(self):
        e = IE.make(3, 1); name = IE.install(e); draws = V.inputs(name, random.Random(2), 80)
        cs, _ = C.construct(draws[:40], draws[40:]); hit = IE.reachable(name, cs, draws)
        self.assertIsNotNone(hit); self.assertLessEqual(hit['depth'], 4)


class Signatures(unittest.TestCase):
    def test_solution_and_invariant_tests(self):
        sg = S0.signatures(1); xs = [[3, 1, 2], [5, 4], [1, 2, 3, 4]]
        task = lambda f: {'cases': [{'input': x, 'output': f(x)} for x in xs]}
        f = S0.features(sg, [task(lambda x: x[::-1])], lambda x: x); names = [S0.dump(q) for q in sg]
        k = names.index('["reverse",["input"]]'); self.assertEqual(f[2 * k + 1], 1)                       # sol: reverse solves it
        k = names.index('["sort",["input"]]'); self.assertEqual(f[2 * k], 1)                              # inv: sorting is preserved
        k = names.index('["d_head",["input"]]'); self.assertEqual(f[2 * k], 0)                            # the head is not preserved
        self.assertIsNone(S0.features(sg, [task(lambda x: x)], lambda x: (_ for _ in ()).throw(V.Undecodable())))

    def test_conclusions_are_recorded_for_failures(self):
        r = {'adopted': None, 'probed': 0, 'plan': {'stages': [{'scored': 5, 'of': 9}]}}
        v, s = G.conclude(r); self.assertIn('before any probe', v); self.assertEqual(len(s), 2)
        r = {'adopted': None, 'probed': 4, 'best_stage1': {'utility': 0}, 'plan': {}}; self.assertIn('nothing beat raw', G.conclude(r)[1][0])


if __name__ == '__main__':
    unittest.main()
