"""CPU-only reproduction of procedure-search pilot 1's best procedure (engine docs section 49.1), from a fresh clone.
The full reproduction (three procedures, ~3-4 min) is experiments/R0-repro-pilot1/run.py; this test runs the cheapest
one, EXPERIENCE's best, and checks the deterministic quantities exactly (about 30 s)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'R0-repro-pilot1'))


class ReproPilot1(unittest.TestCase):
    def test_experience_best_matches_quiet_rejudge(self):
        import importlib.util                     # by file path: a bare `import run` may get another test's `run`
        spec = importlib.util.spec_from_file_location('r0_repro_pilot1_run', Path(__file__).resolve().parents[1] / 'experiments' / 'R0-repro-pilot1' / 'run.py')
        R0 = importlib.util.module_from_spec(spec); spec.loader.exec_module(R0)
        rows = R0.run(['EXPERIENCE'])
        self.assertTrue(rows['EXPERIENCE']['match'], rows['EXPERIENCE'])
        self.assertEqual(rows['EXPERIENCE']['reproduced']['held_out'], 1794)


if __name__ == '__main__':
    unittest.main()
