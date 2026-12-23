"""EDEN-1: planet adapter, inhabit mind, lifecycle, checkpoints, EB level, concept schema (py -3.12 -m unittest)."""
import ast
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'EDEN-0'))


class TestPlanet(unittest.TestCase):
    def test_agent_view_has_no_private_state(self):
        from eden.planet.adapter import PlanetEnv
        env = PlanetEnv(seed=1); o = env.observe()
        self.assertEqual(set(o), {'stage', 'tick', 'self', 'seen', 'wires', 'touch', 'heard', 'light', 'ground'})
        for s in o['seen']:
            self.assertTrue(s['id'].startswith('o'))
            self.assertFalse({'phys', 'mass', 'movable', 'comp', 'name'} & set(s))
        self.assertNotIn('phys', json.dumps(o))

    def test_rei_side_never_imports_eden(self):
        for f in ('inhabit.py', 'lifecycle.py', 'checkpoint.py', 'worldmodel.py'):
            tree = ast.parse((ROOT / 'rei' / f).read_text(encoding='utf-8'))
            mods = {n.module or '' for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
                {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
            self.assertFalse(any(m.startswith('eden') for m in mods), f)

    def test_determinism_and_place(self):
        from eden.planet.adapter import PlanetEnv
        a, b = PlanetEnv(seed=1), PlanetEnv(seed=1)
        for e in (a, b):
            e.place('novel_torus', east=0, north=2600, near='pond')
            for v, args in (('turn', {'steps': 16}), ('move', {'fwd': 1000}), ('wait', {}), ('push', {})):
                e.act(v, **args)
        self.assertEqual(a.state_hash(), b.state_hash())
        self.assertTrue(any(x['shape'] == 'torus' for x in a.spectator()['bodies']))


class TestCheckpoint(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_save_load_lock_fork_export(self):
        from rei import checkpoint as C
        st = C.Store(self.d)
        with self.assertRaises(C.LockHeld):
            st.save('canonical', 1, {'x': 1})                       # no writer lock
        with st.writer('canonical'):
            with self.assertRaises(C.LockHeld):
                with C.Store(self.d).writer('canonical'):
                    pass
            st.save('canonical', 1, {'x': 1}); st.save('canonical', 2, {'x': 2})
        t, parts, _ = st.load('canonical'); self.assertEqual((t, parts['x']), (2, 2))
        (self.d / 'canonical' / 'ckpt' / f'{2:012d}' / 'x.json').write_text('{"x": 99}')   # corrupt the newest
        t, parts, _ = st.load('canonical'); self.assertEqual((t, parts['x']), (1, 1))      # falls back
        self.assertEqual(st.fork('canonical', 'f1'), 'forks/f1')
        st.export('canonical', self.d / 'c.zip'); self.assertEqual(st.import_(self.d / 'c.zip', 'forks/back'), 1)


class TestLifecycle(unittest.TestCase):
    def test_resume_continues_deterministically(self):
        from eden.planet.adapter import PlanetEnv
        from rei import checkpoint, inhabit, lifecycle
        d = Path(tempfile.mkdtemp())
        try:
            straight = lifecycle.Life.start(checkpoint.Store(d / 'a'), 'canonical', PlanetEnv(seed=1), inhabit.Mind(), every=10)
            straight.run(acts=24); straight.close()
            first = lifecycle.Life.start(checkpoint.Store(d / 'b'), 'canonical', PlanetEnv(seed=1), inhabit.Mind(), every=10)
            first.run(acts=12); first.close()
            second = lifecycle.Life.resume(checkpoint.Store(d / 'b'), 'canonical', PlanetEnv, inhabit.Mind, every=10)
            second.run(acts=12); second.close()
            self.assertEqual(straight.env.state_hash(), second.env.state_hash())
            self.assertEqual(straight.acts, second.acts)
        finally:
            shutil.rmtree(d, ignore_errors=True)


class TestConcept(unittest.TestCase):
    def test_eb_level(self):
        from eden import World
        w = World('EB', 41); o = w.reset(1)
        self.assertEqual(len({v for r in o['grid'] for v in r}), 6)          # bridge_up not shown before the plate
        self.assertEqual(w.replay(1, [0, 1, 2, 3])[-1][2], World('EB', 41).replay(1, [0, 1, 2, 3])[-1][2])

    def test_schema_extracted_and_instantiated(self):
        import demo
        from rei import worldmodel as WM
        r = demo.run(family=101, layout=1, transfer=2, level='E2', budget=60, mode='active', seed=101, keep_model=True)
        m = r['model']; codes = {v for t in m.experience for row in t.before['grid'] for v in row}
        with WM.learning_context():
            S = WM.extract_schema(m, codes)
        kinds = {x['relation'] for x in S['relations']}
        self.assertIn('enter_code_sets_state', kinds); self.assertIn('state_swaps_codes', kinds)
        self.assertTrue(all(set(x) <= {'relation', 'state', 'op'} for x in S['relations']))   # no concrete codes kept
        rb = demo.run(family=42, layout=1, transfer=2, level='EB', budget=60, mode='active', seed=42, schema=S, keep_model=True)
        self.assertTrue(any(x[0] == 'reused' for x in rb['model'].cell.log))
        self.assertTrue(rb['goal_A'] and rb['transfer_goal_B'])


if __name__ == '__main__':
    unittest.main()
