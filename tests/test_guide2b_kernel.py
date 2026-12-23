"""GUIDE-2b native feature kernel (experiments/GUIDE-2b/featk.c): exact equality with the Python reference (14 property
bits, kind, 41 card relations as held / defined counts) on adversarial values and a real record, every target kind. The
kernel is built on the run machine; locally the test is skipped unless GUIDE2B_REQUIRE_KERNEL=1 (then a missing kernel
fails)."""
import json
import os
import random
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / 'experiments' / 'SMALL-GUIDE', ROOT / 'experiments' / 'GUIDE-2b'):
    sys.path.insert(0, str(p))
import featk  # noqa: E402


def values(rng, n):
    def rl():
        return [rng.choice([rng.randint(-3, 5), rng.randint(-50, 99), 0, 1, 2 ** 61, -2 ** 61]) for _ in range(rng.choice([0, 0, 1, 2, 3, 4, 6]))]

    def ro():
        return rng.choice([[rl(), rl()], [[1, 2], [1, 2]], [[]], {'__undefined__': True}, {'a': 1}, 'ab', None, ['x', 'y'], [None],
                           [rl()], [1, [2]], [1.5], 2.5, [True, 1], {'b': True}, 2 ** 63, [2 ** 63],
                           [True, False], [1, 0], [False], [True, True, 2], [0, 1, 1]])

    def one():
        return rng.choice([rl(), rl(), rng.randint(-5, 9), rng.choice([True, False]), sorted(rl()), ro()])
    return [json.dumps([one() for _ in range(5)]) for _ in range(n)] + [json.dumps([ro()] * 5) for _ in range(n // 10)]


@unittest.skipUnless(featk.load() is not None or os.environ.get('GUIDE2B_REQUIRE_KERNEL') == '1', 'kernel not built here')
class TestKernel(unittest.TestCase):
    def test_equal_to_python(self):
        self.assertIsNotNone(featk.load(), 'GUIDE2B_REQUIRE_KERNEL=1 but the kernel is not built')
        rng = random.Random(5); keys = values(rng, 3000)
        from rei import solver
        import replay as RP
        rei = solver.Rei(mode='single-shot')
        with solver.language(), solver.ab_ctx(), rei._named():
            rec = RP.record([[3, 1, 2], [5, -2, 7, 7], [0], [9, 9, 4, 1, 6], [2, 8]], max_level=3, cap=15000)
        for ks in (keys, list(rec.keys)):
            enc = featk.encode(ks); checked = 0
            for tkey in [ks[i] for i in rng.sample(range(len(ks)), 15)]:
                for want_rel in (True, False):
                    code, kind, T, D = featk.features(enc, tkey, want_rel, native=True)
                    ref = featk.python_features(ks, tkey, want_rel)
                    for i in range(len(ks)):
                        self.assertEqual((int(code[i]), int(kind[i])), ref[i][:2], (ks[i][:80], tkey[:60]))
                        if want_rel:
                            np.testing.assert_array_equal(T[i], ref[i][2]); np.testing.assert_array_equal(D[i], ref[i][3])
                        checked += 1
            self.assertGreater(checked, 10_000)


if __name__ == '__main__':
    unittest.main()
