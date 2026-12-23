import copy
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from exnihilo import laboratory as lab
from exnihilo.organism import Organism, DEFAULT_POLICY
from exnihilo.affordances import study, removal
from exnihilo.arena import evaluate
from exnihilo.capability_io import invoke
from exnihilo.connectors import transfer, admit_wasm, propose_with_command
from exnihilo.cosmos import IDENT


def challenge(name='communication', errors=0):
    world = next(w for w in lab.seed_worlds().values() if w['family'] == 'schedule')
    return {'id': name, 'public': {'max_slots': 16, 'max_work': 16, 'min_symbols': 2, 'min_errors': errors},
            'baseline': {'world': world, 'observer': IDENT, 'errors': errors},
            'train': [{'initial': i, 'errors': errors, 'seed': 100 + j} for j, i in enumerate([0, -1])],
            'test': [{'initial': i, 'errors': errors, 'seed': 200 + j} for j, i in enumerate([1, 2])]}


class LaboratoryTests(unittest.TestCase):
    def setUp(self):
        self.world = next(w for w in lab.seed_worlds().values() if w['family'] == 'schedule')

    def test_known_exaptation_is_reproduced_not_claimed_new(self):
        r = lab.discover(self.world, IDENT, {})
        caps = {c['correctable_errors']: c for c in r['capabilities']}
        self.assertEqual(caps[0]['symbols'], 6)
        self.assertAlmostEqual(caps[0]['bits_per_use'], math.log2(6))
        self.assertEqual(caps[1]['symbols'], 2)
        self.assertEqual(caps[1]['minimum_distance'], 4)
        for cap in caps.values():
            for i, a in enumerate(cap['actions']):
                self.assertEqual(lab.primary(a), cap['primary'])
                self.assertEqual(lab.decode(cap, lab.observe_action(self.world, a, IDENT, {})), i)

    def test_all_single_substitution_positions_decode(self):
        cap = next(c for c in lab.discover(self.world, IDENT, {})['capabilities'] if c['correctable_errors'] == 1)
        for symbol, observation in enumerate(cap['observations']):
            for i in range(len(observation)):
                changed = copy.deepcopy(observation); changed[i] = 99
                self.assertEqual(lab.decode(cap, changed), symbol)

    def test_negative_measurements_are_explicit(self):
        r = lab.discover(self.world, ['length', IDENT], {})
        self.assertEqual(r['outcome'], 'no_distinguishable_control')
        self.assertFalse(r['capabilities'])
        r = lab.discover(self.world, ['unknown', IDENT], {})
        self.assertEqual(len(r['failures']), 6)

    def test_world_law_changes_the_actual_observation(self):
        a = lab.actions(self.world)[0]
        changed = copy.deepcopy(self.world); changed['law']['memory'] = 1
        self.assertNotEqual(lab.simulate(self.world, a)['trace'], lab.simulate(changed, a)['trace'])
        self.assertEqual(lab.simulate(self.world, a)['primary'], lab.simulate(changed, a)['primary'])

    def test_composition_creates_executable_new_action_space(self):
        cap = lab.discover(self.world, IDENT, {})['capabilities'][0]
        w = lab.compose_world(cap, cap)
        self.assertEqual(w['depth'], 1)
        self.assertEqual(len(lab.actions(w)), 36)
        found = lab.discover(w, IDENT, {})['capabilities'][0]
        self.assertEqual(found['symbols'], 36)
        self.assertIn(cap['id'], found['parents'])

    def test_float_initial_state_does_not_break_equal_observations(self):
        cap = lab.discover(self.world, IDENT, {})['capabilities'][0]
        for i, a in enumerate(cap['actions']):
            self.assertEqual(lab.decode(cap, lab.observe_action(self.world, a, IDENT, {}, 11.5)), i)

    def test_duplicating_observer_cannot_fake_error_correction(self):
        # pair(input, input) doubles every observation-space distance but adds
        # no physical redundancy; raw-trace noise must expose that.
        dup = ['pair', IDENT, IDENT]
        r = lab.discover(self.world, dup, {})
        for cap in r['capabilities']:
            if cap['correctable_errors']:
                self.assertTrue(lab.trace_robust(cap))
                self.assertLessEqual(cap['symbols'], 2)
        honest = next(c for c in lab.discover(self.world, IDENT, {})['capabilities'] if c['correctable_errors'] == 1)
        self.assertTrue(lab.trace_robust(honest))

    def test_illegal_world_action_and_ambiguous_symbol_rejected(self):
        with self.assertRaises(ValueError): lab.simulate(self.world, [1, 1, 1, 1])
        cap = lab.discover(self.world, IDENT, {})['capabilities'][0]
        with self.assertRaises(ValueError): lab.encode(cap, True)
        with self.assertRaises(ValueError): lab.decode(cap, [9, 9, 9, 9])
        w = copy.deepcopy(self.world); w['law']['memory'] = 2
        with self.assertRaises(ValueError): lab.validate_world(w)


class OrganismTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.p = Path(self.tmp.name); self.handles = []

    def tearDown(self):
        for o in self.handles: o.close()
        self.tmp.cleanup()

    def make(self, name='a'):
        o = Organism.init(self.p / (name + '.sqlite')); self.handles.append(o); return o

    def seed_caps(self, o):
        with o.db:
            for world in lab.seed_worlds().values():
                for c in lab.discover(world, IDENT, {})['capabilities']:
                    c.update(kind='codebook', born=0); o.add_capability(c)

    def manifest(self, cards):
        path = self.p / 'challenge.json'
        path.write_text(json.dumps({'challenges': cards}), encoding='utf-8'); return path

    def test_resume_is_exact_and_preserves_purposeless_capabilities(self):
        a = self.make(); b = self.make('b')
        for _ in range(12): a.tick()
        for _ in range(6): b.tick()
        b.close(); self.handles.remove(b); b = Organism(self.p / 'b.sqlite'); self.handles.append(b)
        for _ in range(6): b.tick()
        self.assertEqual(a.export(), b.export())
        st = a.status()
        self.assertGreater(st['composed_worlds'], 0)
        self.assertGreater(st['objectives'], 0)
        self.assertEqual(st['purpose_free'], st['capabilities'])

    def test_cycle_is_atomic_across_both_engines(self):
        o = self.make(); before = o.export()
        with patch('exnihilo.laboratory.discover', side_effect=RuntimeError('worker failed')):
            with self.assertRaises(RuntimeError): o.tick()
        self.assertEqual(o.export(), before)

    def test_proposals_are_data_and_core_cannot_be_mutated(self):
        o = self.make()
        with self.assertRaises(ValueError):
            o.submit({'kind': 'architecture', 'policy': {**DEFAULT_POLICY, 'allow_network': True}})
        o.submit({'kind': 'observer', 'program': ['length', IDENT]}); o.tick()
        self.assertEqual(o.status()['negative_experiments'], 1)

    def test_oversized_proposal_rejected(self):
        o = self.make()
        with self.assertRaisesRegex(ValueError, 'byte budget'):
            o.submit({'kind': 'observer', 'program': ['input'], 'pad': 'x' * 300000})

    def test_rollback_restores_last_accepted_architecture(self):
        o = self.make(); m = o.meta(); old = copy.deepcopy(m['policy'])
        m['policy']['selection'] = 'uniform'; m['policy_history'] = [old]
        with o.db: o.put('organism_meta', 'config', m)
        o.rollback(); self.assertEqual(o.meta()['policy'], old)
        with self.assertRaises(ValueError): o.rollback()

    def test_affordance_study_has_exact_shams_and_no_search_mutation(self):
        o = self.make(); self.seed_caps(o)
        cap = next(iter(o.rows('capability_records'))); before = o.export()
        result = study(o, cap, steps=2, replicates=1)
        # The study writes one report row; everything else must be untouched.
        after = o.export(); self.assertEqual(after, before)
        arms = result['pairs'][0]['arms']
        self.assertTrue(result['pairs'][0]['sham_equal'])
        self.assertIn('availability_only', arms); self.assertIn('lineage', arms)

    def test_lineage_removal_preserves_unrelated_worlds(self):
        world = next(iter(lab.seed_worlds().values()))
        cap = lab.discover(world, IDENT, {})['capabilities'][0]
        child_world = lab.compose_world(cap, cap)
        child = lab.discover(child_world, IDENT, {})['capabilities'][0]
        caps, worlds, gone = removal({cap['id']: cap, child['id']: child}, {'root': world, 'child': child_world}, cap['id'])
        self.assertFalse(caps); self.assertEqual(set(worlds), {'root'})

    def test_frozen_arena_does_not_train_search_and_package_runs(self):
        o = self.make(); self.seed_caps(o); before = o.export()
        result = evaluate(o, self.manifest([challenge()]), self.p / 'products')
        self.assertEqual(o.export()['capability_records'], before['capability_records'])
        self.assertEqual(o.export()['organism_meta'], before['organism_meta'])
        report = result['challenges'][0]; self.assertTrue(report['technical_gate'])
        product = Path(report['prototype']) / 'product.py'
        r = subprocess.run([sys.executable, str(product)], input=json.dumps({'operation': 'encode', 'symbol': 0}),
                           capture_output=True, text=True, check=True)
        self.assertIsInstance(json.loads(r.stdout), list)
        certificate = json.loads(product.with_name('certificate.json').read_text())
        self.assertEqual(certificate['commercial_status'], 'UNVALIDATED')

    def test_arena_holdout_cannot_be_reused_by_rename_or_seed_change(self):
        o = self.make(); self.seed_caps(o)
        evaluate(o, self.manifest([challenge()]), self.p / 'first'); o.tick()
        c = challenge('renamed')
        for case in c['test']: case['seed'] += 900
        with self.assertRaisesRegex(ValueError, 'already consumed'):
            evaluate(o, self.manifest([c]), self.p / 'second')

    def test_arena_rejects_training_overlap_and_discovery_context(self):
        o = self.make(); self.seed_caps(o)
        c = challenge(); c['test'][0] = copy.deepcopy(c['train'][0]); c['test'][0]['seed'] = 99
        with self.assertRaises(ValueError): evaluate(o, self.manifest([c]), self.p / 'out')
        c = challenge(); c['train'][0]['initial'] = -2; c['test'][0]['initial'] = 0
        with self.assertRaisesRegex(ValueError, 'discovery'): evaluate(o, self.manifest([c]), self.p / 'out')

    def test_transfer_reexecutes_on_target_worlds(self):
        a = self.make(); b = self.make('b'); self.seed_caps(a)
        result = transfer(b, a)
        self.assertTrue(result['recalibrated_capabilities'])
        for c in b.rows('capability_records').values(): self.assertIn('target_world', c['origin'])

    def test_trusted_agent_only_supplies_a_validated_proposal(self):
        o = self.make(); script = self.p / 'agent.py'
        script.write_text('import json,sys\nrequest=json.load(sys.stdin)\nassert "test" not in request\n'
                          'print(json.dumps({"kind":"observer","program":["delta",["input"]]}))\n', encoding='utf-8')
        result = propose_with_command(o, [sys.executable, str(script)])
        self.assertTrue(result['queued']); o.tick()

    @unittest.skipUnless(shutil.which('node'), 'optional Node runtime absent')
    def test_native_fixture_admission_becomes_portable_table(self):
        o = self.make()
        module = Path(__file__).resolve().parents[1] / 'results/v3/demo/native/native_01cd3bdb79065404.wasm'
        result = admit_wasm(o, module)
        cap = o.rows('capability_records')[result['capability']]
        source = [1, 3, 5, 7]
        forward = invoke(cap, {'operation': 'transform', 'input': source})
        self.assertEqual(invoke(cap, {'operation': 'inverse', 'input': forward}), source)
        self.assertTrue(any(k.startswith('bytes_') for k in o.c.state()['worlds']))

    def test_budget_rejects_nonfinite_runs(self):
        o = self.make()
        for seconds in (float('nan'), float('inf'), 0):
            with self.assertRaises(ValueError): o.run(1, seconds)


if __name__ == '__main__':
    unittest.main()
