"""EH2-A0 infrastructure: decoders, information loss, rejection, dispatcher, deterministic decisions, fallback, accounting."""
import os
import random
import sys
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import eh2_envs as V  # noqa: E402
import eh2a_lib as L  # noqa: E402

L.install_null()


def by_name(lib): return {r.name: r for r in lib}


class Library(unittest.TestCase):
    def test_reproducible_ids_and_hidden_labels(self):
        a, b = L.library(17), L.library(17)
        self.assertEqual([(r.cid, r.name) for r in a], [(r.cid, r.name) for r in b])
        self.assertNotEqual([r.name for r in a], [r.name for r in L.library(18)])
        for r in a:
            self.assertEqual(set(r.public()), {'cid', 'domain', 'provenance', 'ancestry'})
            self.assertEqual(r.provenance, 'supplied'); self.assertIsNone(r.ancestry)

    def test_oracle_pairs_decode_on_their_environments(self):
        lib = by_name(L.library(17))
        for env in ('bits', 'runs', 'poly', 'perm', 'grid'):
            draws = V.inputs(env, random.Random(3), 100); v = L.validate(lib[f'oracle:{env}'], draws)
            self.assertTrue(v['valid'], (env, v)); self.assertEqual(v['round_trips_ok'], 100)
            d = L.validate(lib[f'decoy:{env}'], draws); self.assertTrue(d['valid'], (env, d))

    def test_every_candidate_is_sound_inside_its_domain(self):
        draws = sum((V.inputs(e, random.Random(5), 40) for e in V.ENVS), [])
        for r in L.library(17):
            v = L.validate(r, draws)
            self.assertEqual((v['errors'], v['losses'], v['collisions'], v['adversarial']['error'], v['adversarial']['loss']), (0, 0, 0, 0, 0), r.name)


class Rejection(unittest.TestCase):
    draws = [[3, 1, 2], [1, 3, 2], [2, 2, 1], [5]]

    def test_information_loss_is_rejected(self):
        lossy = L.Rep('lossy', sorted, lambda z: z, L.dom_ints, 'integer lists', 'toy')
        v = L.validate(lossy, self.draws, min_ok=1); self.assertFalse(v['valid']); self.assertIn('information loss', v['reason'])

    def test_wrong_declared_domain_is_rejected(self):
        liar = L.Rep('liar', V.perm_E, V.perm_D, L.dom_ints, 'integer lists', 'toy')
        v = L.validate(liar, self.draws, min_ok=1); self.assertFalse(v['valid']); self.assertIn('cannot convert', v['reason'])

    def test_empty_domain_is_rejected(self):
        r = by_name(L.library(17))['oracle:grid']; v = L.validate(r, self.draws)
        self.assertFalse(v['valid']); self.assertEqual(v['in_domain'], 0)

    def test_accounting_adds_up(self):
        r = by_name(L.library(17))['oracle:perm']; v = L.validate(r, self.draws + [[0, 2, 1]], min_ok=1)
        self.assertEqual(v['in_domain'], v['round_trips_ok'] + v['errors'] + v['losses'])
        self.assertEqual(sum(v['adversarial'].values()), len(L.ADVERSARIAL))
        self.assertGreaterEqual(v['validation_cpu_seconds'], 0); self.assertGreaterEqual(v['conversion_seconds_per_case'], 0)


    def test_thin_in_domain_evidence_is_rejected(self):
        r = by_name(L.library(17))['oracle:perm']; v = L.validate(r, self.draws + [[0, 2, 1]])
        self.assertFalse(v['valid']); self.assertIn('insufficient in-domain evidence', v['reason'])
        self.assertEqual((v['draws'], v['in_domain'], v['round_trips_ok'], v['out_of_domain']), (5, 1, 1, 4))

    def test_explicit_domains_match_the_coders(self):
        r = random.Random(2)
        for _ in range(500):
            x = [r.randint(-4, 4) for _ in range(7)]
            try: ok = V.poly_D(V.poly_E(x)) == x
            except ValueError: ok = False
            self.assertEqual(L.dom_poly(x), ok, x)
            y = [r.randrange(3) for _ in range(r.randint(0, 90))]
            try: ok = V.runs_D(V.runs_E(y)) == y
            except ValueError: ok = False
            self.assertEqual(L.dom_runs(y), ok, y)
        self.assertFalse(L.dom_poly([0, 0, 0, 0, 0, 0, 10 ** 9])); self.assertFalse(L.dom_runs([1] * 21))


class TaskSource(unittest.TestCase):
    def test_draw_is_seeded_disjoint_and_fails_closed(self):
        import eh2_pool as P
        entries = [{'program': ['d_tail', ['input']], 'level': 1, 'sig': 'a', 'part': 'dev'},
                   {'program': ['reverse', ['input']], 'level': 1, 'sig': 'b', 'part': 'dev'},
                   {'program': ['d_init', ['input']], 'level': 1, 'sig': 'c', 'part': 'dev'}]
        a, rep = P.draw('runs', entries, 2, 7, 'a'); b, _ = P.draw('runs', entries, 2, 7, 'a')
        self.assertEqual(a, b); self.assertEqual(rep['made'], 2)
        e, rep = P.draw('runs', entries, 1, 8, 'e', exclude={t['sig'] for t in a})
        self.assertFalse({t['sig'] for t in e} & {t['sig'] for t in a}); self.assertEqual(rep['excluded'], 2)
        with self.assertRaises(RuntimeError): P.draw('runs', entries, 2, 8, 'e', exclude={t['sig'] for t in a})
        with self.assertRaises(RuntimeError): P.draw('runs', entries, 4, 7, 'a')

    def test_partition_is_stable(self):
        import eh2_pool as P
        self.assertEqual(P.part('x'), P.part('x')); self.assertIn(P.part('y'), ('dev', 'registered'))


class Selection(unittest.TestCase):
    def test_pooled_rank_weights_environments_equally(self):
        s = {'c01': {'a': 1.0, 'b': 0.0}, 'c00': {'a': 0.5, 'b': 0.5}, 'c02': {'a': 0.2, 'b': 0.9}}
        self.assertEqual([c for c, _ in L.pooled_rank(s)], ['c02', 'c00', 'c01'])

    def test_decide_is_deterministic_and_respects_the_margin(self):
        tab = {'c02': {'solved': {'t0', 't1', 't2'}, 'mean_seconds': 0.2}, 'c01': {'solved': {'t0', 't1', 't2'}, 'mean_seconds': 0.2},
               'c05': {'solved': {'t0'}, 'mean_seconds': 0.1}}
        d = L.decide(tab, {'t0'}); self.assertEqual(d['adopted'], 'c01'); self.assertEqual(d, L.decide(dict(reversed(list(tab.items()))), {'t0'}))
        d = L.decide(tab, {'t0', 't1'}); self.assertIsNone(d['adopted']); self.assertIn('keep raw', d['reason'])
        self.assertIsNone(L.decide({}, set())['adopted'])

    def test_promote_keeps_at_least_two(self):
        tab = {f'c{i:02d}': {'solved': set(range(i)), 'mean_seconds': 1.0} for i in range(12)}
        self.assertEqual(L.promote(tab, set()), ['c11', 'c10', 'c09'])
        self.assertEqual(len(L.promote({k: tab[k] for k in ('c00', 'c01')}, set())), 2)

    def test_strip_removes_labels(self):
        t = {'id': 'bits3', 'env': 'bits', 'latent_reference': ['reverse', ['input']], 'g_size': 2, 'cases': [], 'hidden': []}
        self.assertEqual(set(L.strip(t, 4)), {'id', 'cases', 'hidden'}); self.assertEqual(L.strip(t, 4)['id'], 't04')

    def test_dispatcher_cannot_separate_oracle_from_decoy(self):
        lib = L.library(17); names = {r.cid: r.name for r in lib}
        for env in ('bits', 'perm', 'grid', 'poly'):
            xs = V.inputs(env, random.Random(9), 8); tasks = [{'cases': [{'input': x, 'output': x} for x in xs]}]
            d = L.dispatch(lib, tasks); tied = {names[c] for c in d['tied_at_best_specificity']}
            self.assertGreater(len(d['compatible']), 2, env)
            self.assertTrue({f'oracle:{env}', f'decoy:{env}'} <= tied, (env, tied))
            self.assertEqual(d, L.dispatch(lib, tasks))


class Deployment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from exnihilo.genesis import Genesis
        cls.dir = tempfile.TemporaryDirectory(); cls.org = os.path.join(cls.dir.name, 'g.json'); Genesis().save(cls.org)

    @classmethod
    def tearDownClass(cls): cls.dir.cleanup()

    def task(self, env, f):
        xs = V.inputs(env, random.Random(1), 12); _, E, D, _ = V.ENVS[env]
        cs = [{'input': x, 'output': D(f(E(x)))} for x in xs]; return {'cases': cs[:8], 'hidden': cs[8:]}

    def test_fallback_to_raw_when_nothing_is_admissible(self):
        t = self.task('null', lambda z: z[::-1]); grid = by_name(L.library(17))['oracle:grid']
        fn, used = L.deploy(self.org, t, [grid], 2.0); self.assertEqual(used, 'raw-fallback'); self.assertTrue(L.fits(fn, t['hidden']))
        fn, used = L.deploy(self.org, t, [], 2.0); self.assertEqual(used, 'raw-fallback')

    def test_one_outer_deadline_covers_compatibility_and_fallback(self):
        import time
        def slow(x): time.sleep(0.4); return False
        t = self.task('null', lambda z: z[::-1]); r = L.Rep('slow', lambda x: x, lambda z: z, slow, 'never', 'toy')
        t0 = time.perf_counter(); fn, used = L.deploy(self.org, t, [r], 0.3); dt = time.perf_counter() - t0
        self.assertEqual(used, 'raw-fallback'); self.assertIsNone(fn)   # the budget went to the compatibility check
        self.assertLess(dt, 0.7)                                         # and the fallback got no fresh budget on top

    def test_first_fit_order_is_respected(self):
        lib = by_name(L.library(17)); t = self.task('bits', lambda z: z[::-1])
        fn, used = L.deploy(self.org, t, [lib['oracle:bits'], lib['decoy:bits']], 4.0, raw_fraction=0.1)
        self.assertEqual(used, lib['oracle:bits'].cid)

    def test_structured_deployment_solves_in_the_encoded_space(self):
        lib = by_name(L.library(17)); t = self.task('bits', lambda z: z[::-1]); r = lib['oracle:bits']
        fn, used = L.deploy(self.org, t, [lib['decoy:bits'], r], 4.0, raw_fraction=0.1)
        self.assertEqual(used, r.cid); self.assertTrue(L.fits(fn, t['hidden']))


if __name__ == '__main__':
    unittest.main()
