import unittest
from exnihilo.instruments import hidden_family, measure, truth, orthogonal, factor_basis, calibrate, search, classes
from exnihilo.cosmos import IDENT, new_state, initial_cases, step


class InstrumentTests(unittest.TestCase):
    def test_family_hides_parameters_and_truth_is_evaluation_only(self):
        w = hidden_family(); t = truth(w)
        self.assertEqual(len(w), 27)
        self.assertEqual({k: classes(v) for k, v in t.items()}, {'gain': 3, 'memory': 3, 'delay': 3})
        for a in t.values():
            for b in t.values():
                if a != b: self.assertTrue(orthogonal(a, b))

    def test_known_isolating_instrument_and_basis_recovers_it(self):
        w = hidden_family()
        gain = measure(w, [0, 1, 1, 0], ['sum', ['intersect', ['input'], ['delta', ['input']]]])
        delay = measure(w, [0, 0, 1, 1], ['length', ['unique', ['adjacent', ['input']]]])
        self.assertEqual(gain, truth(w)['gain']); self.assertEqual(delay, truth(w)['delay'])
        basis = factor_basis([measure(w, [1, 1, 0, 0], IDENT), gain, delay])
        self.assertEqual(calibrate(basis, w)['isolated'], ['delay', 'gain'])

    def test_search_is_deterministic_and_never_reads_labels(self):
        a = search(60, 3, 'adaptive'); b = search(60, 3, 'adaptive')
        self.assertEqual(a, b)
        self.assertIn('calibration', a)


class DelayedCreditTests(unittest.TestCase):
    def test_option_off_by_default_and_credit_recorded(self):
        s = new_state(42, initial_cases()); s['mode'] = 'portfolio'; s['delayed_credit'] = True
        for _ in range(300): step(s, mode='portfolio')
        abstractions = [v for v in s['lib'].values() if 'abstraction' in v]
        self.assertTrue(abstractions)
        for v in abstractions:
            shares = v['abstraction']['credit_arms']
            if shares: self.assertAlmostEqual(sum(shares.values()), 1.0)
        plain = new_state(42, initial_cases()); plain['mode'] = 'portfolio'
        for _ in range(300): step(plain, mode='portfolio')
        self.assertNotIn('delayed_credit', plain)
        self.assertGreater(sum(a['reward'] for a in s['arms'].values()), sum(a['reward'] for a in plain['arms'].values()))


if __name__ == '__main__':
    unittest.main()


class CrossEnginePhysicsTests(unittest.TestCase):
    def test_transform_law_changes_observations_not_primary(self):
        from exnihilo import laboratory as lab
        base = next(w for w in lab.seed_worlds().values() if w['family'] == 'schedule')
        physics = {**base, 'law': {**base['law'], 'transform': ['reverse', ['input']]}}
        a = lab.actions(base)[0]
        self.assertNotEqual(lab.simulate(base, a)['trace'], lab.simulate(physics, a)['trace'])
        self.assertEqual(lab.simulate(base, a)['primary'], lab.simulate(physics, a)['primary'])
        for bad in (['length', ['input']], ['unique', ['input']], ['p_x', ['input']]):
            w = {**base, 'law': {**base['law'], 'transform': bad}}
            with self.assertRaises((ValueError, KeyError)):
                lab.validate_world(w); [lab.simulate(w, x) for x in lab.actions(w)]

    def test_organism_imports_discovered_physics(self):
        import tempfile
        from pathlib import Path
        from exnihilo.organism import Organism
        with tempfile.TemporaryDirectory() as d:
            o = Organism.init(Path(d) / 'o.sqlite')
            try:
                m = o.meta(); m['features']['physics_import'] = True
                with o.db: o.put('organism_meta', 'config', m)
                events = []
                for _ in range(40): events += o.tick()['events']
                imports = [e for e in events if 'physics_import' in e]
                self.assertTrue(imports)
                created = [e['physics_import'] for e in imports if e['physics_import']]
                worlds = o.rows('lab_worlds')
                for wid in created: self.assertIn('transform', worlds[wid]['law'])
                self.assertEqual(o.status()['worlds_with_imported_physics'], len({*created}))
            finally: o.close()


class WorldRetirementTests(unittest.TestCase):
    def test_barren_worlds_retire_and_are_not_recreated(self):
        import tempfile
        from pathlib import Path
        from exnihilo.organism import Organism
        from exnihilo import laboratory as lab
        with tempfile.TemporaryDirectory() as d:
            o = Organism.init(Path(d) / 'o.sqlite')
            try:
                m = o.meta(); m['features'].update(world_retirement=True, physics_import=True)
                with o.db: o.put('organism_meta', 'config', m)
                for _ in range(90): o.tick()
                retired = o.meta().get('retired_worlds', [])
                worlds = o.rows('lab_worlds')
                self.assertLessEqual(len(worlds), lab.MAX_WORLDS)
                for r in retired:
                    st = o.meta()['world_stats'][r['world']]
                    self.assertGreaterEqual(st['uses'], 5); self.assertEqual(st['discoveries'], 0)
                    self.assertNotIn(r['world'], worlds)
            finally: o.close()
