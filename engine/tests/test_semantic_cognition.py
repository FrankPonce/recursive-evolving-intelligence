"""Tests for the semantic-cognition peers (docs/SEMANTIC_COGNITION.md): probe-v1, MAC/FAC retrieval, the typed concept
graph, and their reasoning-peer wrappers. All default off."""
import contextlib
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from exnihilo import concept_graph as KG, folds, macfac, numeric, probe, pulsar, reasoning, semantic_memory as SM, strict, typed  # noqa: E402
from exnihilo.genesis import _ctx  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402


def fork(): return Lineage(str(ROOT / 'lineage' / 'rei')).fork()


def ctx(g):
    st = contextlib.ExitStack()
    for c in (folds.installed(), numeric.installed(), _ctx(g.state['substrate']), typed.installed(), strict.installed('strict-v1')): st.enter_context(c)
    return st


def task_of(f, xs): return {'cases': [{'input': x, 'output': f(x)} for x in xs]}


XS = [[14, 3, 15, 11, 1, 0], [8, 5, 16, 12, 11], [10, 9], [8, 3, 8, 16], [2, 4, 9, 10], [0, 12, 5]]
XS1 = [[4, 3, 5, 1, 1, 0], [8, 5, 6, 2, 1], [1, 9], [8, 3, 8, 6], [2, 4, 9, 0], [0, 2, 5]]   # REI's sort orders by serialization


class TestProbe(unittest.TestCase):
    @classmethod
    def setUpClass(cls): pulsar.profile('accelerated')

    def test_operators_skip_element_functions(self):
        p = ['sum', ['h_filter', ['d_gt', ['input'], ['d_k5', ['input']]], ['input']]]
        with ctx(fork()): self.assertEqual(probe.operators(p), {'sum', 'h_filter'})

    def test_costs_quantised_in_fit_order(self):
        with ctx(fork()):
            oc = probe.costs_from_fits({'sum': 0.5, 'sort': 0.25}, tiers=3)
            self.assertEqual(oc['sum'], 1); self.assertEqual(oc['sort'], 2); self.assertEqual(oc['reverse'], 3)
            self.assertTrue(set(oc.values()) <= {1, 2, 3})                 # exploration floor: nothing unreachable
            self.assertEqual(probe.costs_from_fits({}), {})

    def test_first_cheapest_selects_new_proper_subsets(self):
        tr = {'n_cases': 3, 'masks': {0b001: {'program': 'a', 'order': 5}, 0b011: {'program': 'b', 'order': 2}, 0b111: {'program': 'c', 'order': 9}}}
        self.assertEqual(probe.select_first_cheapest(tr, set()), [(0b011, 'b'), (0b001, 'a')])
        self.assertEqual(probe.select_first_cheapest(tr, {0b011}), [(0b001, 'a')])

    def test_plain_first_matches_plain_search(self):
        g = fork(); t = task_of(lambda x: x[1:] + x[:1], XS)
        with ctx(g):
            p0, gen0 = SM._plain(t, 20000, False)
            p1, info = probe.search(t, 200000, first=0.1)
        self.assertEqual(p1, p0); self.assertEqual(info['via'], 'plain-first'); self.assertEqual(info['generated'], gen0)

    def test_partial_solutions_unlock_a_task(self):
        g = fork(); t = task_of(lambda x: sum(v for v in x if v > 5), XS)
        with ctx(g):
            p0, _ = SM._plain(t, 5000, False)
            p1, info = probe.search(t, 5000)
        self.assertIsNone(p0); self.assertIsNotNone(p1); self.assertEqual(info['via'], 'probe')
        self.assertLessEqual(info['generated'], 5000)

    def test_budget_is_respected(self):
        g = fork(); t = task_of(lambda x: [v for v in x if v != x[-1]][::-1] + [len(x)], XS)
        with ctx(g):
            for mode in ('fc', 'all', 'sham'):
                _, info = probe.search(t, 6000, mode=mode, rng=random.Random(1))
                self.assertLessEqual(info['generated'], 6000)


class TestMacFac(unittest.TestCase):
    @classmethod
    def setUpClass(cls): pulsar.profile('accelerated')

    def test_features_and_cosine(self):
        f = macfac.features([([3, 1, 2], [1, 2, 3]), ([5, 4], [4, 5])])
        self.assertEqual(f['el:perm'], 1); self.assertEqual(f['ord:sorted'], 1); self.assertEqual(f['len:eq'], 1)
        self.assertAlmostEqual(macfac.cosine(f, f), 1.0)
        self.assertEqual(macfac.cosine(f, {}), 0.0)

    def test_two_stage_retrieval_is_cheap_and_finds_the_memory(self):
        g = fork()
        with ctx(g):
            SM.remember(g, ['reverse', ['sort', ['input']]], task_of(lambda x: sorted(x, reverse=True), XS1[:3])['cases'], 'taught', 'test')
            SM.remember(g, ['sum', ['input']], task_of(sum, XS1[:3])['cases'], 'taught', 'test')
            SM.remember(g, ['d_head', ['input']], task_of(lambda x: x[0], XS1[:3])['cases'], 'taught', 'test')
            spent = macfac.encode(g); self.assertGreater(spent, 0); self.assertEqual(macfac.encode(g), 0)   # cached
            t = task_of(lambda x: sorted(x, reverse=True), XS1[3:])
            act = macfac.activate(g, t, k_min=2, k_max=4)
            self.assertTrue(SM.fits(act[0]['best'], t['cases']))
            self.assertLessEqual(act[0]['executions'], 4 * len(t['cases']))
            full = SM.activate(g, t)
            self.assertLess(act[0]['executions'], full[0]['executions'])
            self.assertEqual(macfac.activate(g, t, fac=False)[0]['executions'], 0)
            p, info = SM.search(g, t, 60000, act, guard_cands=20000, plain_share=0.5)
            self.assertTrue(SM.fits(p, t['cases']))


class TestConceptGraph(unittest.TestCase):
    @classmethod
    def setUpClass(cls): pulsar.profile('accelerated')

    def test_qualifiers_are_learned_by_execution(self):
        with ctx(fork()):
            xs = KG.battery()
            s = KG.learn_concept('sort', ['sort', ['input']], 'list', xs)
            self.assertNotIn('sorted', s['ensures'])                         # lexicographic: [10, 2] stays as it is
            self.assertIn('perm', s['relations']); self.assertEqual(s['requires'], frozenset())
            u = KG.learn_concept('unique', ['unique', ['input']], 'list', xs)
            self.assertIn('unique', u['ensures']); self.assertIn('msub', u['relations']); self.assertNotIn('perm', u['relations'])
            h = KG.learn_concept('head', ['d_head', ['input']], 'list', xs)
            self.assertEqual(h['requires'], frozenset({'nonempty'})); self.assertIn('elem', h['relations'])
            r = KG.learn_concept('rev', ['reverse', ['input']], 'list', xs)
            self.assertIn('unique', r['preserves'])

    def test_reachability_finds_a_consistent_chain(self):
        g = fork()
        with ctx(g):
            gr = KG.Graph(); gr.add_base_ops()
            t = task_of(lambda x: sorted(set(x)), XS1)
            chains = KG.reach(gr, t, depth=2)
            progs = [c['program'] for c in chains]
            self.assertTrue(any(SM.fits(p, t['cases']) for p in progs))
            self.assertFalse(any(c['chain'] == ['op:reverse:list'] for c in chains))   # it guarantees a permutation; the goal drops duplicates
            p, info = KG.search(g, gr, t, 60000)
            self.assertTrue(SM.fits(p, t['cases'])); self.assertIn(info['via'], ('path', 'guard'))

    def test_statements_are_hyper_relational(self):
        with ctx(fork()):
            gr = KG.Graph(); gr.add_base_ops(); st = gr.statements()
            self.assertTrue(st); self.assertEqual(set(st[0]), {'subject', 'predicate', 'object', 'qualifiers'})
            self.assertIn('requires', st[0]['qualifiers'])


class TestSC2Controls(unittest.TestCase):
    @classmethod
    def setUpClass(cls): pulsar.profile('accelerated')

    def test_unguided_reach_keeps_opportunities_drops_filter(self):
        with ctx(fork()):
            gr = KG.Graph(); gr.add_base_ops(); t = task_of(lambda x: sorted(set(x)), XS1)
            typed_chains = {KG.dump(c['program']) for c in KG.reach(gr, t, depth=2)}
            free = {KG.dump(c['program']) for c in KG.reach(gr, t, depth=2, guided=False)}
            self.assertLess(len(typed_chains), len(free)); self.assertTrue(typed_chains <= free)
            self.assertIn(KG.dump(['reverse', ['input']]), free)                 # the filter is what removed it

    def test_shuffle_keeps_size_and_qualifier_multiset(self):
        with ctx(fork()):
            gr = KG.Graph(); gr.add_base_ops(); sh = KG.shuffled(gr, random.Random(3))
            self.assertEqual({c['id'] for c in gr.live()}, set(sh.concepts))
            for key in ('ensures', 'relations'):
                self.assertEqual(sorted(sorted(c[key]) for c in gr.live()), sorted(sorted(c[key]) for c in sh.live()))
            self.assertNotEqual([c['relations'] for c in gr.live()], [sh.concepts[c['id']]['relations'] for c in gr.live()])

    def test_beam_chains_respect_budget_and_find_compositions(self):
        g = fork()
        with ctx(g):
            gr = KG.Graph(); gr.add_base_ops(); t = task_of(lambda x: sorted(set(x)), XS1)
            chains, execs = KG.beam_chains(gr, t, max_execs=5000)
            self.assertLessEqual(execs, 5000 + len(t['cases']))
            self.assertTrue(any(SM.fits(c['program'], t['cases']) for c in chains))
            p, info = KG.search(g, gr, t, 60000, chains_by='beam')
            self.assertTrue(SM.fits(p, t['cases'])); self.assertEqual(info['chains_by'], 'beam')


class TestPeers(unittest.TestCase):
    @classmethod
    def setUpClass(cls): pulsar.profile('accelerated')

    def test_peers_registered_default_off(self):
        for p in reasoning.SEMANTIC_COGNITION: self.assertIn(p, reasoning.PEERS)
        import inspect
        self.assertEqual(inspect.signature(reasoning.solve).parameters['plan'].default, (('scheduled-v1', 1.0),))

    def test_peers_return_checked_programs(self):
        g = fork(); t = task_of(lambda x: sorted(x), XS1)
        for peer in reasoning.SEMANTIC_COGNITION:
            a = reasoning.run(peer, g, t, 2.0)
            self.assertTrue(a['fits_visible'], peer)


if __name__ == '__main__':
    unittest.main()
