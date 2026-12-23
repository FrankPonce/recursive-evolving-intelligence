"""Search-mode regressions: novelty inflation, world explosion, and benchmark validity."""
import json
import tempfile
import unittest
from pathlib import Path
from exnihilo.cosmos import Cosmos, OPS, execute, kind, digest, dump
from exnihilo.evaluation import deep_panels, panels, suites


def programs(root_kind, max_ops):
    """Every well-typed program with at most max_ops operators (exhaustive)."""
    by_size = {0: [(['input'], root_kind)]}
    for n in range(1, max_ops + 1):
        out = []
        for op, (ins, outk, _) in OPS.items():
            if len(ins) == 1:
                for p, k in by_size[n - 1]:
                    if ins[0] in ('*', k): out.append(([op, p], outk))
            else:
                for a in range(n):
                    for pa, ka in by_size[a]:
                        if ins[0] not in ('*', ka): continue
                        for pb, kb in by_size[n - 1 - a]:
                            if ins[1] in ('*', kb): out.append(([op, pa, pb], outk))
        by_size[n] = out
    return [p for n in range(max_ops + 1) for p, _ in by_size[n]]


def solves(p, task):
    try:
        return all(dump(execute(p, e['input'], {})) == dump(e['output']) for e in task['cases'])
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError):
        return False


class DeepPanelValidity(unittest.TestCase):
    def test_reference_solves_and_no_short_program_does(self):
        kinds = {'text': 'text', 'list': 'list', 'records': 'list'}
        cache = {}
        for task in deep_panels():
            self.assertTrue(solves(task['reference'], task), task['id'])
            self.assertGreaterEqual(len({dump(e['output']) for e in task['cases']}), 3, task['id'])
            short = cache.setdefault(task['root'], programs(kinds[task['root']], 3))
            hits = [p for p in short if solves(p, task)]
            self.assertEqual(hits, [], task['id'])

    def test_deep_inputs_disjoint_from_exploration_and_probes(self):
        seen = {digest(x) for cases in suites().values() for v in cases.values() for x in v['train'] + v['probe']}
        for task in deep_panels():
            self.assertFalse(any(digest(e['input']) in seen for e in task['cases']), task['id'])


class GroundedMode(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.p = Path(self.tmp.name)

    def tearDown(self): self.tmp.cleanup()

    def run_mode(self, mode, steps=120, name='a'):
        c = Cosmos.init(self.p / f'{name}-{mode}.sqlite', None, 42)
        try:
            for _ in range(steps): c.step(mode)
            return c.state()
        finally: c.close()

    def test_novelty_is_global_per_root(self):
        s = self.run_mode('grounded')
        seen = {}
        for t in s['trials']:
            if t.get('novel'):
                key = (s['worlds'][t['world']]['root'], t['signature'])
                self.assertNotIn(key, seen, 'same root-level behavior rewarded twice')
                seen[key] = t['trial']

    def test_world_creation_earns_nothing_and_is_bounded(self):
        s = self.run_mode('grounded')
        derived = [w for w in s['worlds'].values() if w['depth'] > 0]
        self.assertLessEqual(len(derived), 2 + int(120 ** .5))
        for w in derived: self.assertEqual(len({dump(x) for x in w['train']}), len(w['train']))
        econ = self.run_mode('economy')
        self.assertGreater(sum(w['depth'] > 0 for w in econ['worlds'].values()), len(derived))

    def test_grounded_replay_is_deterministic(self):
        self.assertEqual(self.run_mode('grounded', 40, 'x'), self.run_mode('grounded', 40, 'y'))

    def test_random6_reaches_longer_chains_than_random(self):
        a = self.run_mode('random', 200); b = self.run_mode('random6', 200)
        depth = lambda s: max(json.dumps(t['program']).count('[') for t in s['trials'])
        self.assertGreater(depth(b), depth(a))


class PortfolioMode(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.p = Path(self.tmp.name)

    def tearDown(self): self.tmp.cleanup()

    def campaign(self, steps=150, name='a', probes=None):
        c = Cosmos.init(self.p / f'{name}.sqlite', None, 42)
        try:
            if probes:
                with c.db: c.db.execute('UPDATE probes SET payload=?', (json.dumps(probes(c.probes())),))
            for _ in range(steps): c.step('portfolio')
            return c.state()
        finally: c.close()

    def test_partition_ignores_reencoding(self):
        from exnihilo.cosmos import partition
        xs = ['Ab', 'ab', 'cd']
        self.assertEqual(partition(xs), partition([json.dumps(x) for x in xs]))
        self.assertNotEqual(partition(xs), partition([x.lower() for x in xs]))

    def test_redundant_detects_self_pairing(self):
        from exnihilo.cosmos import redundant
        self.assertTrue(redundant(['zip', ['words', ['input']], ['words', ['input']]]))
        self.assertFalse(redundant(['zip', ['words', ['input']], ['input']]))
        self.assertTrue(redundant(['length', ['render', ['input']]]), 'reading serialized text measures encoding')
        self.assertFalse(redundant(['render', ['lower', ['input']]]), 'render as the final output is allowed')

    def test_conditions_are_bounded_typed_and_built_from_training_only(self):
        from exnihilo.cosmos import new_state, initial_cases, conditions
        s = new_state(42, initial_cases())
        for root, w in s['worlds'].items():
            c = conditions(s, root)
            self.assertLessEqual(len(c), 32)
            self.assertTrue(all(kind(x) == w['kind'] for x in c))
            self.assertTrue({dump(x) for x in w['train']} <= {dump(x) for x in c})
            self.assertEqual(c, conditions(s, root))
        deep = {dump(e['input']) for t in deep_panels() for e in t['cases']}
        for root in s['worlds']:
            made = {dump(x) for x in conditions(s, root)}
            self.assertFalse(made & deep, 'generated conditions coincide with benchmark inputs')

    def test_abstractions_open_new_distinctions_and_are_not_redundant(self):
        from exnihilo.cosmos import redundant
        s = self.campaign()
        events = [e for e in s['events'] if 'abstraction' in e]
        for e in events:
            self.assertGreaterEqual(e['adjacent_possible'], 1)
            self.assertFalse(redundant(e['program']))
            self.assertIn(e['abstraction'], s['lib'])
        promoted = {k for k, v in s['lib'].items()}
        self.assertEqual(promoted, {e['abstraction'] for e in events}, 'library grows only through sleep')
        self.assertEqual(set(s['arms']), {'blind', 'grounded', 'learned'})
        self.assertEqual(sum(a['uses'] for a in s['arms'].values()), 150)

    def test_learned_model_is_fitted_from_discoveries_and_used(self):
        from exnihilo.cosmos import fit_model, sample_chain, infer, redundant, IDENT
        import random
        model = fit_model([('text', ['length', ['unique', ['words', ['lower', ['input']]]]])] * 3, {'text': 'text'})
        self.assertEqual(model['lower|text'], {'words': 3})
        self.assertEqual(model['input|text'], {'lower': 3})
        self.assertEqual(fit_model([('text', ['pair', ['input'], ['input']])], {'text': 'text'}), {}, 'redundant programs do not train')
        # Sampling follows the weights but every operator stays reachable (uniform floor).
        r = random.Random(0); firsts = [sample_chain(r, 'text', model, 1)[0] for _ in range(400)]
        self.assertGreater(firsts.count('lower'), 150)
        self.assertGreater(len(set(firsts)), 3)
        for _ in range(50): infer(sample_chain(r, 'list', {}, 6), 'list', {})
        s = self.campaign(200)
        self.assertTrue(s['model'], 'model fitted during sleep')
        learned = [t for t in s['trials'] if t.get('arm') == 'learned']
        self.assertTrue(learned)
        self.assertTrue(all(s['worlds'][t['world']]['depth'] == 0 for t in learned))

    def test_deterministic_and_probes_cannot_steer(self):
        def change(pr):
            pr['text']['probe'][0] = 'different diagnostic text'; return pr
        self.assertEqual(self.campaign(60, 'x'), self.campaign(60, 'y', change))

    def test_speed_caches_do_not_change_any_decision(self):
        # Speed must not trade off quality: a run whose memo caches are wiped before
        # every sleep must produce exactly the same campaign as the cached run.
        from exnihilo import cosmos
        from exnihilo.cosmos import new_state, initial_cases, step
        def clear():
            for cache in (cosmos._PARTITIONS, cosmos._OUTPUTS, cosmos._EXPANDED, cosmos._CHILDREN): cache.clear()
        clear(); cached = new_state(42, initial_cases())
        for _ in range(300): step(cached, mode='portfolio')
        original = cosmos.sleep
        def cold(*a, **k):
            clear(); return original(*a, **k)
        cosmos.sleep = cold
        try:
            fresh = new_state(42, initial_cases())
            for _ in range(300): step(fresh, mode='portfolio')
        finally: cosmos.sleep = original
        self.assertEqual(cached, fresh)
        self.assertTrue(any('abstraction' in e for e in cached['events']))


if __name__ == '__main__':
    unittest.main()
