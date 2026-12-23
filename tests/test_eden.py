"""EDEN-0 microworld + WORLD-1 / ACTIVE-1 world model (py -3.12 -m unittest tests.test_eden)."""
import ast
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'EDEN-0'))

from eden import World  # noqa: E402


class TestWorld(unittest.TestCase):
    def test_determinism_snapshot_replay(self):
        for level in ('E0', 'E1', 'E2'):
            a, b = World(level, 5), World(level, 5)
            self.assertEqual(a.reset(3), b.reset(3))
            acts = [0, 2, 1, 3, 3, 0, 2, 2]
            obs = [a.step(x) for x in acts]
            self.assertEqual(obs, [b.step(x) for x in acts])
            snap = a.snapshot(); o1 = a.step(1); a.restore(snap)
            self.assertEqual(a.step(1), o1)
            self.assertEqual([(t[2], t[3]) for t in World(level, 5).replay(3, acts)], obs)

    def test_neutral_observation(self):
        o = World('E2', 2).reset(1)
        self.assertEqual(set(o), {'agent', 'grid', 'scalars'})
        self.assertTrue(all(isinstance(c, int) for row in o['grid'] for c in row))

    def test_rei_does_not_import_eden(self):
        src = (ROOT / 'rei' / 'worldmodel.py').read_text(encoding='utf-8')
        mods = {n.module or '' for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)}
        mods |= {a.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names}
        self.assertFalse(any(m.startswith('eden') for m in mods))


class TestWorldModel(unittest.TestCase):
    def test_e0_identify_and_plan(self):
        import demo
        r = demo.run(family=3, layout=1, transfer=2, level='E0', budget=40, mode='active', seed=0)
        self.assertEqual(r['identification_after_explore'], 1.0)
        self.assertTrue(r['goal_A']); self.assertTrue(r['transfer_goal_B'])

    def test_e2_demo_family1(self):
        import demo
        r = demo.run(family=1, layout=1, transfer=2, level='E2', budget=80, mode='active', seed=0)
        self.assertEqual(r['identification_after_explore'], 1.0)
        self.assertTrue(r['goal_A']); self.assertTrue(r['transfer_goal_B'])
        self.assertEqual(r['transfer_identification_B'], 1.0)


if __name__ == '__main__':
    unittest.main()
