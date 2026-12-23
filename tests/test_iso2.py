"""ISO-2 integrity: generators emit only valid ISO v1 procedures (share <= 1); initial six identical across arms."""
import json
import random
import sys
import unittest
from pathlib import Path

import importlib.util

REPO = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location('iso2_run', REPO / 'experiments' / 'ISO-2' / 'run.py')   # unique name: other
R = importlib.util.module_from_spec(_spec); sys.modules['iso2_run'] = R; _spec.loader.exec_module(R)  # tests import a `run`


def fake_hist(rep=0):
    rng = random.Random(7)
    return [{'proc': p, 'fitness': rng.random(), 'n': i, 'yield': {str(j): rng.randint(0, 3) for j in range(len(p))},
             'step_cpu': [rng.random() * 10 for _ in p]} for i, p in enumerate(R.initial(rep))]


class TestIso2(unittest.TestCase):
    def test_random_procedures_valid(self):
        rng = random.Random(1)
        for _ in range(300):
            p = R.rand_proc(rng); self.assertTrue(R.ok(p)); self.assertLessEqual(R.flat_share(p), 1.0 + 1e-9)

    def test_generators_valid_and_new(self):
        h = fake_hist(); seen = {json.dumps(x['proc']) for x in h}
        for arm in R.ARMS:
            rng = random.Random(3)
            for _ in range(60):
                q, _ = R.GEN[arm](h, rng)
                self.assertTrue(R.ok(q), (arm, q)); self.assertNotIn(json.dumps(q), seen)

    def test_initial_identical_across_arms_and_starts_with_fixed(self):
        self.assertEqual(R.initial(0), R.initial(0)); self.assertNotEqual(R.initial(0), R.initial(1))
        self.assertEqual(R.initial(0)[0], R.BASELINES['V2-FIXED']); self.assertEqual(len(R.initial(1)), R.N_INIT)

    def test_reinvest_and_extend_keep_share(self):
        h = [{'proc': [['antiunify'], ['search', 16, 0.5], ['residual'], ['search', 8, 0.5]], 'fitness': 1.0, 'n': 0,
              'yield': {'1': 5, '3': 1}, 'step_cpu': [1, 1, 1, 1]}] * 3
        for s in range(40):
            q, _ = R.experience(h, random.Random(s)); self.assertTrue(R.ok(q)); self.assertLessEqual(R.flat_share(q), 1.0 + 1e-9)


if __name__ == '__main__':
    unittest.main()
